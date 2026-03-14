"""Experian credit report parser.

Experian reports come from usa.experian.com as web-print PDFs.
Account data is in semi-structured blocks with labeled fields:

  CREDITOR NAME
  Account Info
  Account Name      CREDITOR NAME
  Account Number    XXXXXXXXXX1234
  Account Type      Credit card
  Responsibility    Individual / Authorized user
  Date Opened       MM/DD/YYYY
  Status            Open/Never late.
  Balance           $X,XXX
  Credit Limit      $XX,XXX
  Highest Balance   $X,XXX
  Monthly Payment   $XX
  Payment History
  (calendar grid with checkmarks, ND, or empty cells)
  Balance Histories
  (table: Date, Balance, Scheduled Payment, Paid)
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
    ParsedScore,
)
from app.services.report_parser.account_type_mapping import (
    count_late_payments,
    extract_payment_symbols,
    map_account_type,
    map_payment_status,
    map_scoring_model,
)


class ExperianParser(BaseBureauParser):
    bureau = "experian"

    def _split_account_sections(self, text: str) -> list[str]:
        """Split Experian text into individual account blocks.

        Experian uses the pattern:
          CREDITOR NAME
          (icon) Account Info
        to start each account, or sometimes Account Name as the key.
        """
        # Find the accounts section — look for standalone "Accounts" header
        # (not the inline "8 Accounts 0 Public Records" summary)
        accounts_start = 0
        standalone_match = re.search(
            r"\n(Accounts)\n",
            text,
        )
        if standalone_match:
            accounts_start = standalone_match.start()
        else:
            # Fallback: find first "Account Info" occurrence (inside real data)
            idx = text.find("Account Info")
            if idx > 0:
                line_start = text.rfind("\n", 0, idx)
                accounts_start = max(0, line_start)

        # Stop at non-account section headers — require standalone lines
        # to avoid matching inline text like "0 Public Records" in the summary
        accounts_text = text[accounts_start:]
        for stop_pattern in [
            r"\nInquiries\n",
            r"\nHard Inquiries\n",
            r"\nPublic Records\n",
            r"\nConsumer Statement",
        ]:
            m = re.search(stop_pattern, accounts_text)
            if m and m.start() > 0:
                accounts_text = accounts_text[:m.start()]

        # Split on creditor name headers — all-caps lines before "Account Info"
        sections: list[str] = []
        # Pattern: all-caps name followed by Account Info
        # Accept any Unicode character before "Account Info" (Experian uses
        # private-use-area icons like \ue9ef from their web icon font)
        block_starts: list[int] = []

        for m in re.finditer(
            r"^([A-Z][A-Z &/\'\.\,\-]{2,})\n\s*\S?\s*Account\s+Info",
            accounts_text,
            re.MULTILINE,
        ):
            block_starts.append(m.start())

        # Alternative pattern: "Account Name" field
        if not block_starts:
            for m in re.finditer(
                r"Account\s+Name\s+([A-Z][A-Z &/\'\.\,\-]+)",
                accounts_text,
            ):
                # Find the line start before this match
                line_start = accounts_text.rfind("\n", 0, m.start())
                start = max(0, line_start)
                if start not in block_starts:
                    block_starts.append(start)

        block_starts.sort()

        for i, start in enumerate(block_starts):
            end = block_starts[i + 1] if i + 1 < len(block_starts) else len(accounts_text)
            section = accounts_text[start:end].strip()
            if section and ("Account" in section or "Balance" in section):
                sections.append(section)

        return sections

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
        """Parse a single Experian account block."""

        def extract(pattern: str) -> str:
            m = re.search(pattern, section, re.IGNORECASE)
            return m.group(1).strip() if m else ""

        # Creditor name — from "Account Name" field or first all-caps line
        creditor_name = extract(r"Account\s+Name\s+(.+?)(?:\n|$)")
        if not creditor_name:
            lines = section.strip().split("\n")
            for line in lines:
                stripped = line.strip()
                if stripped and re.match(r"^[A-Z][A-Z &/\'\.\,\-]+$", stripped):
                    creditor_name = stripped
                    break

        if not creditor_name:
            return None

        creditor_name = creditor_name.title()

        # Account number
        acct_num = extract(r"Account\s+Number\s+(\S+)")
        last4 = self.extract_last4(acct_num)

        # Type
        acct_type = extract(r"Account\s+Type\s+(.+?)(?:\n|$)")
        responsibility = extract(r"Responsibility\s+(.+?)(?:\n|$)")
        is_auth = "authorized" in responsibility.lower() if responsibility else False

        # Status — Experian uses "Open/Never late." or "Closed"
        status = extract(r"Status\s+(.+?)(?:\n|$)")

        # Financial fields
        balance_str = extract(r"(?:^|\n)\s*Balance\s+\$?([\d,\.]+)")
        limit_str = extract(r"Credit\s+Limit\s+\$?([\d,\.]+)")
        highest_str = extract(r"Highest\s+Balance\s+\$?([\d,\.]+)")
        payment_str = extract(r"Monthly\s+Payment\s+\$?([\d,\.]+)")

        # Dates
        date_opened = extract(r"Date\s+Opened\s+(\d{1,2}/\d{1,2}/\d{4})")
        date_closed_str = extract(r"Date\s+Closed\s+(\d{1,2}/\d{1,2}/\d{4})")

        # Payment history: Experian uses calendar grids
        # Checkmarks (✓, ✔, \uf0fc) = on-time, ND = no data
        # Look for symbols indicating late payments
        payment_symbols = self._extract_payment_history(section)
        late_30, late_60, late_90 = count_late_payments(payment_symbols)

        # Map Experian status to our enum
        mapped_status = "current"
        if status:
            status_lower = status.lower()
            if "never late" in status_lower or "open" in status_lower:
                mapped_status = "current"
            elif "closed" in status_lower:
                mapped_status = "closed"
            elif "deferred" in status_lower:
                mapped_status = "current"
            else:
                mapped_status = map_payment_status(status)

        return ParsedAccount(
            creditor_name=creditor_name,
            account_type=map_account_type(acct_type) if acct_type else "other",
            bureau="experian",
            account_number_last4=last4,
            current_balance=self.parse_dollar(balance_str),
            credit_limit=self.parse_dollar(limit_str),
            highest_balance=self.parse_dollar(highest_str),
            monthly_payment=self.parse_dollar(payment_str),
            payment_status=mapped_status,
            date_opened=self.parse_date(date_opened) if date_opened else None,
            date_closed=self.parse_date(date_closed_str) if date_closed_str else None,
            late_payments_30=late_30,
            late_payments_60=late_60,
            late_payments_90=late_90,
            is_authorized_user=is_auth,
            raw_section=section[:500],
        )

    def _extract_payment_history(self, section: str) -> list[str]:
        """Extract payment status from Experian's calendar grid.

        Experian uses checkmarks for on-time, "ND" for no data,
        and numbers (30, 60, 90) for late payments.

        Uses extract_payment_symbols() to avoid false positives from
        dates (Jan 30, 01/30/2025) and dollar amounts ($30) that
        pdfplumber may include in the payment history section.
        """
        symbols: list[str] = []

        hist_start = section.find("Payment History")
        if hist_start == -1:
            return symbols

        hist_section = section[hist_start:]

        # Stop at balance/contact sections (case-insensitive to handle
        # variation in pdfplumber text extraction)
        hist_lower = hist_section.lower()
        for stop in ["balance histor", "contact info", "additional info", "comment"]:
            idx = hist_lower.find(stop)
            if idx > 0:
                hist_section = hist_section[:idx]
                hist_lower = hist_lower[:idx]

        # Extract symbols, filtering out dates and dollar amounts
        symbols.extend(extract_payment_symbols(hist_section))

        return symbols

    def parse_scores(self, text: str) -> list[ParsedScore]:
        scores: list[ParsedScore] = []

        patterns = [
            re.compile(r"(?:Experian\s+)?(?:FICO|Credit)\s+Score[:\s]*(\d{3})", re.IGNORECASE),
            re.compile(r"Score[:\s]+(\d{3})", re.IGNORECASE),
        ]

        for pattern in patterns:
            for m in pattern.finditer(text):
                score_val = int(m.group(1))
                if 300 <= score_val <= 850:
                    scores.append(ParsedScore(
                        bureau="experian",
                        scoring_model=map_scoring_model("fico 8", "experian"),
                        score_value=score_val,
                        score_date=datetime.now(timezone.utc),
                    ))
                    return scores

        return scores

    def parse_inquiries(self, text: str) -> list[ParsedInquiry]:
        inquiries: list[ParsedInquiry] = []

        # Find the inquiries section
        inq_start = text.find("Inquiries")
        if inq_start == -1:
            inq_start = text.find("Hard Inquiries")
        if inq_start == -1:
            return inquiries

        inq_text = text[inq_start:]

        # Experian inquiry format varies — look for date + creditor patterns
        inq_pattern = re.compile(
            r"([A-Z][A-Z &/\'\.\,\-]+)\n"
            r"[^\n]*?"
            r"(\d{1,2}/\d{1,2}/\d{4}|\w+\s+\d{1,2},?\s+\d{4})",
            re.MULTILINE,
        )

        for m in inq_pattern.finditer(inq_text):
            inquiries.append(ParsedInquiry(
                creditor_name=m.group(1).strip().title(),
                inquiry_date=self.parse_date(m.group(2)),
                inquiry_type="hard",
            ))

        return inquiries
