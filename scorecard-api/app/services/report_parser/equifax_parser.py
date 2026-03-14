"""Equifax credit report parser.

Equifax reports use a structured Key: Value format with account sections
separated by creditor headers. Each account block has standardized fields
and a 24-month payment history table.

Expected format (per account):
  CREDITOR NAME
  address | phone        Date Reported: MM/DD/YYYY | Balance: $X,XXX
  Account Number: *XXXX | Owner: ...    Credit Limit: $X,XXX | High Credit: $X,XXX
  Loan/Account Type: ... | Status: ...
  Date Opened: ... Date of 1st Delinquency: ... Terms Frequency: ...
  ... (more key-value rows)
  Payment History grid
  24 Month History table
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

from app.services.report_parser.base_parser import BaseBureauParser
from app.services.report_parser.models import (
    ParsedAccount,
    ParsedInquiry,
    ParsedReport,
    ParsedScore,
)
from app.services.report_parser.account_type_mapping import (
    count_late_payments,
    extract_payment_symbols,
    map_account_type,
    map_payment_status,
    map_scoring_model,
)


class EquifaxParser(BaseBureauParser):
    bureau = "equifax"

    # ─── Account Section Splitting ────────────────────────────────────

    # Equifax separates accounts by all-caps creditor name lines followed
    # by an address line containing a pipe separator.
    _ACCOUNT_HEADER_RE = re.compile(
        r"^([A-Z][A-Z &/\'\.\,\-]+)\n"   # ALL-CAPS creditor name
        r"(?:[^\n]*\|[^\n]*\n)"           # address | phone line (bounded to single line)
        r"[^\n]*Date Reported:",          # start of data (bounded to single line)
        re.MULTILINE,
    )

    # More reliable: split on the creditor header pattern
    _SECTION_SPLIT_RE = re.compile(
        r"\n(?=[A-Z][A-Z &/\'\.\,\-]{3,}\n"
        r"(?:[^\n]*\|[^\n]*\n))"  # followed by a line containing |
    )

    def _split_account_sections(self, text: str) -> list[str]:
        """Split the text into individual account blocks."""
        # Find the "Credit Accounts" section
        credit_start = text.find("Credit Accounts")
        if credit_start == -1:
            credit_start = 0
        text = text[credit_start:]

        # Stop at inquiries or other sections
        for stop_marker in ["Inquiries", "Credit Inquiries", "Public Records", "Collections"]:
            idx = text.find(stop_marker)
            if idx > 0:
                text = text[:idx]

        sections = self._SECTION_SPLIT_RE.split(text)
        # Filter to only sections that look like account data
        result = []
        for section in sections:
            if "Date Reported:" in section or "Account Number:" in section:
                result.append(section.strip())
        return result

    def parse_accounts(self, text: str) -> list[ParsedAccount]:
        sections = self._split_account_sections(text)
        accounts: list[ParsedAccount] = []

        for section in sections:
            try:
                account = self._parse_one_account(section)
                if account and account.creditor_name:
                    accounts.append(account)
            except Exception:
                logger.warning("Skipping unparseable account section", exc_info=True)
                continue

        return accounts

    def _parse_one_account(self, section: str) -> ParsedAccount | None:
        """Parse a single Equifax account section."""
        lines = section.strip().split("\n")
        if not lines:
            return None

        # Creditor name: first non-empty all-caps line
        creditor_name = ""
        for line in lines:
            stripped = line.strip()
            if stripped and re.match(r"^[A-Z][A-Z &/\'\.\,\-]+$", stripped):
                creditor_name = stripped.title()
                break

        if not creditor_name:
            return None

        # Helper: extract value after a key
        def extract(pattern: str, flags: int = re.IGNORECASE) -> str:
            m = re.search(pattern, section, flags)
            return m.group(1).strip() if m else ""

        # Account number
        acct_num = extract(r"Account\s+Number:\s*\*?(\S+)")
        last4 = self.extract_last4(acct_num) if acct_num else None

        # Owner / responsibility
        owner = extract(r"Owner:\s*(.+?)(?:\s{2,}|Credit|$)")
        is_auth = "authorized" in owner.lower() if owner else False

        # Financial fields
        balance_str = extract(r"Balance:\s*\$?([\d,\.]+)")
        limit_str = extract(r"Credit\s+Limit:\s*\$?([\d,\.]+)")
        high_credit_str = extract(r"High\s+Credit:\s*\$?([\d,\.]+)")
        payment_str = extract(r"Scheduled\s+Payment\s+Amount:\s*\$?([\d,\.]+)")

        # Type and status
        loan_type = extract(r"Loan/Account\s+Type:\s*(.+?)(?:\s*\||\s{2,}|$)")
        status = extract(r"Status:\s*(.+?)(?:\n|$)")

        # Dates
        date_opened = extract(r"Date\s+Opened:\s*(\d{1,2}/\d{1,2}/\d{4})")
        if not date_opened:
            date_opened = extract(r"Date\s+Opened:\s*(\d{1,2}/\d{4})")
        date_closed_str = extract(r"Date\s+Closed:\s*(\d{1,2}/\d{1,2}/\d{4})")
        last_payment_str = extract(r"Date\s+of\s+Last\s+Payment:\s*(\d{1,2}/\d{1,2}/\d{4})")

        # Payment history: look for 30/60/90/CO symbols in the history grid
        payment_symbols = self._extract_payment_history(section)
        late_30, late_60, late_90 = count_late_payments(payment_symbols)

        return ParsedAccount(
            creditor_name=creditor_name,
            account_type=map_account_type(loan_type) if loan_type else "other",
            bureau="equifax",
            account_number_last4=last4,
            current_balance=self.parse_dollar(balance_str),
            credit_limit=self.parse_dollar(limit_str),
            highest_balance=self.parse_dollar(high_credit_str),
            monthly_payment=self.parse_dollar(payment_str),
            payment_status=map_payment_status(status) if status else "current",
            date_opened=self.parse_date(date_opened) if date_opened else None,
            date_closed=self.parse_date(date_closed_str) if date_closed_str else None,
            last_payment_date=self.parse_date(last_payment_str) if last_payment_str else None,
            late_payments_30=late_30,
            late_payments_60=late_60,
            late_payments_90=late_90,
            is_authorized_user=is_auth,
            raw_section=section[:500],
        )

    def _extract_payment_history(self, section: str) -> list[str]:
        """Extract payment symbols from the Equifax payment history grid.

        Equifax shows a grid like:
        Year Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec
        2026                (blank = no data, or symbols like 30, 60, 90, CO)
        2025  30  60  90

        Stops before the "24 Month History" table or other sections
        that follow the grid, which would otherwise cause double-counting.
        """
        symbols: list[str] = []

        # Look for the payment history section
        hist_start = section.find("Payment History")
        if hist_start == -1:
            return symbols

        hist_section = section[hist_start:]

        # Stop before the detailed history table / other sections
        # that follow the grid to avoid double-counting late payments.
        hist_lower = hist_section.lower()
        for stop in [
            "paid on time",
            "24 month",
            "month history",
            "balance histor",
            "payment status",
            "contact info",
            "additional info",
            "comment",
        ]:
            idx = hist_lower.find(stop)
            if idx > 0:
                hist_section = hist_section[:idx]
                hist_lower = hist_lower[:idx]

        # Find year rows with payment symbols.
        # Use [ \t]+ (not \s+) so the regex stays on the same line as the
        # year — \s+ would cross the newline and capture the legend text
        # ("Paid on Time 30 30 Days Past Due …") as payment data.
        year_lines = re.findall(
            r"20\d{2}[ \t]+(.*?)(?:\n|$)", hist_section
        )
        for line in year_lines:
            # Use extract_payment_symbols to avoid false positives
            # from dates and dollar amounts in the grid text
            found = extract_payment_symbols(line)
            symbols.extend(found)


        return symbols

    # ─── Scores ───────────────────────────────────────────────────────

    def parse_scores(self, text: str) -> list[ParsedScore]:
        scores: list[ParsedScore] = []

        # Equifax score patterns
        patterns = [
            re.compile(r"(?:Equifax\s+)?(?:FICO|Credit)\s+Score[:\s]*(\d{3})", re.IGNORECASE),
            re.compile(r"Score[:\s]+(\d{3})", re.IGNORECASE),
        ]

        for pattern in patterns:
            for m in pattern.finditer(text):
                score_val = int(m.group(1))
                if 300 <= score_val <= 850:
                    scores.append(ParsedScore(
                        bureau="equifax",
                        scoring_model=map_scoring_model("fico 8", "equifax"),
                        score_value=score_val,
                        score_date=datetime.now(timezone.utc),
                    ))
                    return scores  # Only take the first valid score

        return scores

    # ─── Inquiries ────────────────────────────────────────────────────

    def parse_inquiries(self, text: str) -> list[ParsedInquiry]:
        inquiries: list[ParsedInquiry] = []

        # Find the inquiries section
        inq_start = text.find("Inquiries")
        if inq_start == -1:
            return inquiries

        inq_text = text[inq_start:]

        # Equifax inquiry format: Creditor Name\nDate: MM/DD/YYYY
        inq_pattern = re.compile(
            r"([A-Z][A-Z &/\'\.\,\-]+)\n"
            r"[^\n]*?"
            r"Date[:\s]+(\d{1,2}/\d{1,2}/\d{4})",
            re.MULTILINE,
        )

        for m in inq_pattern.finditer(inq_text):
            inquiries.append(ParsedInquiry(
                creditor_name=m.group(1).strip().title(),
                inquiry_date=self.parse_date(m.group(2)),
                inquiry_type="hard",
            ))

        return inquiries
