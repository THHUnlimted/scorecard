"""Report import orchestration service.

Ties together PDF text extraction, bureau detection, parsing,
account deduplication, and database writes into a single pipeline.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone

import pdfplumber
from sqlalchemy.orm import Session

from app.models.account import Account, AccountType, PaymentStatus
from app.models.report_import import CreditReportImport, ImportStatus
from app.models.score import Score, ScoreSource
from app.services.normalization import TradelineNormalizer
from app.services.report_parser import parse_credit_report
from app.services.report_parser.models import ParsedAccount, ParsedReport

logger = logging.getLogger(__name__)

# Suppress pdfminer's extremely verbose DEBUG logging which dumps
# every single PDF token and makes parsing take orders of magnitude
# longer on real credit reports.
for _noisy in ("pdfminer", "pdfminer.psparser", "pdfminer.pdfinterp",
               "pdfminer.cmapdb", "pdfminer.pdfpage"):
    logging.getLogger(_noisy).setLevel(logging.WARNING)


# Valid enum values for direct comparison
_VALID_ACCOUNT_TYPES = {e.value for e in AccountType}
_VALID_PAYMENT_STATUSES = {e.value for e in PaymentStatus}


class ReportImportService:
    """Orchestrates the full credit report import pipeline."""

    def __init__(self, normalizer: TradelineNormalizer | None = None):
        self.normalizer = normalizer or TradelineNormalizer()

    def import_report(
        self,
        user_id: str,
        file_bytes: bytes,
        file_name: str,
        db: Session,
    ) -> CreditReportImport:
        """Full import pipeline.

        1. Compute file hash
        2. Check for duplicate import
        3. Extract text via pdfplumber
        4. Detect bureau and parse
        5. Deduplicate accounts
        6. Create/update Account + Score records
        7. Create CreditReportImport tracking record
        """
        file_hash = hashlib.sha256(file_bytes).hexdigest()
        file_size = len(file_bytes)

        # ── Check for duplicate ──────────────────────────────────────
        # Only treat a previous *completed* import as a true duplicate.
        # Failed or stuck-processing records should not block re-upload.
        existing = (
            db.query(CreditReportImport)
            .filter(
                CreditReportImport.user_id == user_id,
                CreditReportImport.file_hash == file_hash,
                CreditReportImport.status == ImportStatus.COMPLETED.value,
            )
            .first()
        )
        if existing:
            return existing

        # Clean up any stuck/failed prior attempts for this file
        db.query(CreditReportImport).filter(
            CreditReportImport.user_id == user_id,
            CreditReportImport.file_hash == file_hash,
            CreditReportImport.status.in_([
                ImportStatus.PROCESSING.value,
                ImportStatus.FAILED.value,
                ImportStatus.DUPLICATE.value,
            ]),
        ).delete(synchronize_session=False)

        # ── Create tracking record (processing) ─────────────────────
        import_record = CreditReportImport(
            user_id=user_id,
            file_hash=file_hash,
            file_name=file_name,
            file_size_bytes=file_size,
            status=ImportStatus.PROCESSING.value,
        )
        db.add(import_record)
        db.commit()
        db.refresh(import_record)

        try:
            # ── Extract text ─────────────────────────────────────────
            text = self._extract_text(file_bytes)
            if not text or len(text.strip()) < 100:
                import_record.status = ImportStatus.FAILED.value
                import_record.error_message = (
                    "Could not extract text from the PDF. The file may be "
                    "a scanned image without a text layer, or it may be "
                    "encrypted/password-protected."
                )
                db.commit()
                return import_record

            # ── Parse ────────────────────────────────────────────────
            parsed = parse_credit_report(text)

            import_record.bureau = parsed.bureau
            import_record.parse_warnings = parsed.parse_warnings

            # ── Import accounts ──────────────────────────────────────
            accounts_created, accounts_updated = self._import_accounts(
                user_id, parsed, db
            )

            # ── Import scores ────────────────────────────────────────
            scores_created = self._import_scores(user_id, parsed, db)

            # ── Finalize ─────────────────────────────────────────────
            import_record.status = ImportStatus.COMPLETED.value
            import_record.accounts_found = len(parsed.accounts)
            import_record.accounts_created = accounts_created
            import_record.accounts_updated = accounts_updated
            import_record.scores_found = len(parsed.scores)
            import_record.scores_created = scores_created
            import_record.import_summary = {
                "bureau": parsed.bureau,
                "accounts_found": len(parsed.accounts),
                "scores_found": len(parsed.scores),
            }

            db.commit()
            db.refresh(import_record)
            return import_record

        except ValueError as e:
            db.rollback()
            import_record.status = ImportStatus.FAILED.value
            import_record.error_message = str(e)
            db.commit()
            return import_record
        except Exception as e:
            logger.exception("Unexpected error during report import")
            db.rollback()
            import_record.status = ImportStatus.FAILED.value
            import_record.error_message = "An internal error occurred while processing your report."
            db.commit()
            return import_record

    MAX_PAGES = 200

    def _extract_text(self, file_bytes: bytes) -> str:
        """Extract text from PDF bytes using pdfplumber."""
        import io

        pages_text: list[str] = []
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            if len(pdf.pages) > self.MAX_PAGES:
                raise ValueError(
                    f"PDF has {len(pdf.pages)} pages (limit is {self.MAX_PAGES}). "
                    "This does not appear to be a single credit report."
                )
            for page in pdf.pages[:self.MAX_PAGES]:
                text = page.extract_text()
                if text:
                    pages_text.append(text)

        return "\n\n".join(pages_text)

    def _import_accounts(
        self, user_id: str, parsed: ParsedReport, db: Session
    ) -> tuple[int, int]:
        """Create or update Account records from parsed data.

        Uses TradelineNormalizer for deduplication against existing accounts.
        Returns (created_count, updated_count).
        """
        existing_accounts = (
            db.query(Account)
            .filter(Account.user_id == user_id)
            .all()
        )

        created = 0
        updated = 0

        for parsed_acct in parsed.accounts:
            if not parsed_acct.creditor_name:
                continue

            # Validate account_type
            acct_type = parsed_acct.account_type
            if acct_type not in _VALID_ACCOUNT_TYPES:
                acct_type = "other"

            # Validate payment_status
            pay_status = parsed_acct.payment_status
            if pay_status and pay_status not in _VALID_PAYMENT_STATUSES:
                pay_status = "current"

            # Check for existing match
            match = self._find_existing_account(parsed_acct, existing_accounts)

            if match:
                # Update existing account with newer data
                self._update_account(match, parsed_acct, acct_type, pay_status)
                updated += 1
            else:
                # Create new account
                new_acct = Account(
                    user_id=user_id,
                    creditor_name=parsed_acct.creditor_name,
                    account_type=acct_type,
                    account_number_last4=parsed_acct.account_number_last4,
                    current_balance=parsed_acct.current_balance,
                    credit_limit=parsed_acct.credit_limit,
                    monthly_payment=parsed_acct.monthly_payment,
                    payment_status=pay_status,
                    date_opened=parsed_acct.date_opened,
                    date_closed=parsed_acct.date_closed,
                    last_payment_date=parsed_acct.last_payment_date,
                    late_payments_30=parsed_acct.late_payments_30,
                    late_payments_60=parsed_acct.late_payments_60,
                    late_payments_90=parsed_acct.late_payments_90,
                    is_authorized_user=parsed_acct.is_authorized_user,
                    bureau=parsed_acct.bureau,
                )
                db.add(new_acct)
                existing_accounts.append(new_acct)
                created += 1

        db.flush()  # Flush to get IDs assigned
        return created, updated

    def _find_existing_account(
        self, parsed: ParsedAccount, existing: list[Account]
    ) -> Account | None:
        """Find an existing account that matches the parsed one."""
        for acct in existing:
            is_match, _score = self.normalizer.are_same_tradeline(
                name_a=parsed.creditor_name,
                suffix_a=parsed.account_number_last4,
                name_b=acct.creditor_name,
                suffix_b=acct.account_number_last4,
                balance_a=parsed.current_balance,
                balance_b=acct.current_balance,
            )
            if is_match:
                return acct
        return None

    def _update_account(
        self,
        existing: Account,
        parsed: ParsedAccount,
        acct_type: str,
        pay_status: str | None,
    ) -> None:
        """Update existing account fields with newer parsed data."""
        # Update balance and limit (always take the newest)
        if parsed.current_balance is not None:
            existing.current_balance = parsed.current_balance
        if parsed.credit_limit is not None:
            existing.credit_limit = parsed.credit_limit
        if parsed.monthly_payment is not None:
            existing.monthly_payment = parsed.monthly_payment

        # Update status if it has changed
        if pay_status:
            existing.payment_status = pay_status

        # Update late payment counts.
        # Same bureau: replace with the newly parsed data so that parser
        # fixes can correct previously overcounted values.
        # Different bureau: keep the higher count (cross-bureau merge).
        if existing.bureau == parsed.bureau:
            existing.late_payments_30 = parsed.late_payments_30
            existing.late_payments_60 = parsed.late_payments_60
            existing.late_payments_90 = parsed.late_payments_90
        else:
            existing.late_payments_30 = max(
                existing.late_payments_30 or 0, parsed.late_payments_30
            )
            existing.late_payments_60 = max(
                existing.late_payments_60 or 0, parsed.late_payments_60
            )
            existing.late_payments_90 = max(
                existing.late_payments_90 or 0, parsed.late_payments_90
            )

        # Update dates if parsed has them
        if parsed.date_opened and not existing.date_opened:
            existing.date_opened = parsed.date_opened
        if parsed.date_closed:
            existing.date_closed = parsed.date_closed
        if parsed.last_payment_date:
            existing.last_payment_date = parsed.last_payment_date

    def _import_scores(
        self, user_id: str, parsed: ParsedReport, db: Session
    ) -> int:
        """Create Score records from parsed data.

        Deduplicates: skips if an identical score already exists for
        the same user + bureau + value.
        """
        created = 0

        for parsed_score in parsed.scores:
            # Check for existing identical score
            existing = (
                db.query(Score)
                .filter(
                    Score.user_id == user_id,
                    Score.bureau == parsed_score.bureau,
                    Score.score_value == parsed_score.score_value,
                )
                .first()
            )
            if existing:
                continue

            score = Score(
                user_id=user_id,
                bureau=parsed_score.bureau,
                scoring_model=parsed_score.scoring_model,
                score_value=parsed_score.score_value,
                source=ScoreSource.CREDIT_REPORT_IMPORT.value,
                score_date=parsed_score.score_date or datetime.now(timezone.utc),
            )
            db.add(score)
            created += 1

        db.flush()
        return created
