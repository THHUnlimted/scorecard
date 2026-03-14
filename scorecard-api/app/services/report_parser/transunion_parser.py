"""TransUnion credit report parser.

TransUnion reports use a card-based layout with quadrupled characters
in headers (e.g., "MMMMIIIICCCCHHHHAAAAEEEELLLL"). Account data is in
grouped blocks with fields like:

  CREDITOR NAME
  account_number
  Account Information
  Monthly Payment  $$XX
  Date Opened      MM/DD/YYYY
  Account Type     Revolving Account
  Balance          $X,XXX
  Pay Status       Current Account
  ...
  Payment History
  Month Year
  Balance  $X,XXX
  Rating   OK / 30 / 60 / 90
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
    map_account_type,
    map_payment_status,
    map_scoring_model,
)


class TransUnionParser(BaseBureauParser):
    bureau = "transunion"

    @staticmethod
    def _deduplicate_chars(text: str) -> str:
        """TransUnion PDFs sometimes quadruple characters in headers.

        "MMMMIIIICCCCHHHHAAAAEEEELLLL" → "MICHAEL"
        Only applies to patterns where every character is repeated 4x.
        """
        result = []
        i = 0
        while i < len(text):
            char = text[i]
            # Count consecutive repetitions
            count = 1
            while i + count < len(text) and text[i + count] == char:
                count += 1
            if count >= 4 and count % 4 == 0:
                # Quadrupled: keep one copy
                result.append(char)
                i += count
            else:
                result.append(char)
                i += 1
        return "".join(result)

    def parse(self, text: str) -> ParsedReport:
        """Override to deduplicate quadrupled chars once before parsing."""
        return super().parse(self._deduplicate_chars(text))

    def _split_account_sections(self, text: str) -> list[str]:
        """Split TransUnion text into account blocks.

        Accounts typically start with a creditor name in CAPS followed
        by an account number line and 'Account Information'.
        """

        # Find accounts section — starts after personal info
        accounts_start = 0
        for marker in ["Account Information", "Monthly Payment", "Date Opened"]:
            idx = text.find(marker)
            if idx > 0:
                # Go back to find the creditor name
                accounts_start = max(0, text.rfind("\n", 0, idx - 200))
                break

        text = text[accounts_start:]

        # Split on known creditor name patterns followed by account number
        # TransUnion shows: CREDITOR NAME\naccount_number\nAccount Information
        sections: list[str] = []
        # Find all positions where account blocks start
        block_starts: list[int] = []
        for m in re.finditer(
            r"^([A-Z][A-Z &/\'\.\,\-]{2,})\n"
            r"([0-9A-Za-z*]+\*+[0-9A-Za-z*]*)\n",
            text, re.MULTILINE,
        ):
            block_starts.append(m.start())

        # Also try alternate pattern: creditor name + Account Information
        # Limit gap to 2 lines so field values like "CREDIT CARD" or
        # "STUDENT LOAN" inside an account block don't start phantom sections.
        for m in re.finditer(
            r"^([A-Z][A-Z &/\'\.\,\-]{2,})\n"
            r"(?:[^\n]*\n){0,2}Account\s+Information",
            text, re.MULTILINE,
        ):
            if m.start() not in block_starts:
                block_starts.append(m.start())

        block_starts.sort()

        for i, start in enumerate(block_starts):
            end = block_starts[i + 1] if i + 1 < len(block_starts) else len(text)
            section = text[start:end].strip()
            if section and ("Monthly Payment" in section or "Balance" in section or "Account Type" in section):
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
        lines = section.strip().split("\n")
        if not lines:
            return None

        # Creditor name: first all-caps line
        creditor_name = ""
        for line in lines:
            stripped = line.strip()
            if stripped and re.match(r"^[A-Z][A-Z &/\'\.\,\-]+$", stripped):
                creditor_name = stripped.title()
                break

        if not creditor_name:
            return None

        def extract(pattern: str) -> str:
            m = re.search(pattern, section, re.IGNORECASE)
            return m.group(1).strip() if m else ""

        # Account number — usually on line 2
        # Accept alphanumeric chars (Mohela uses letters in account numbers)
        acct_num = ""
        if len(lines) > 1:
            m = re.match(r"^([0-9A-Za-z*]+\*+[0-9A-Za-z*]*)", lines[1].strip())
            if m:
                acct_num = m.group(1)
        last4 = self.extract_last4(acct_num)

        # Financial fields — TransUnion uses $$ prefix sometimes
        balance_str = extract(r"Balance\s*\$?\$?([\d,\.]+)")
        limit_str = extract(r"Credit\s+Limit\s*\$?\$?([\d,\.]+)")
        if not limit_str:
            # Try credit limit history
            limit_match = re.search(
                r"Credit\s+[Ll]imit.*?(?:of\s+)?\$?([\d,\.]+)", section
            )
            if limit_match:
                limit_str = limit_match.group(1)

        payment_str = extract(r"Monthly\s+Payment\s*\$?\$?([\d,\.]+)")
        high_balance_str = extract(r"High\s+Balance.*?\$?([\d,\.]+)")

        # Type and status
        acct_type = extract(r"Account\s+Type\s+(.+?)(?:\n|$)")
        loan_type = extract(r"Loan\s+Type\s+(.+?)(?:\n|$)")
        type_str = loan_type or acct_type

        status = extract(r"Pay\s+Status\s+(.+?)(?:\n|$)")
        responsibility = extract(r"Responsibility\s+(.+?)(?:\n|$)")
        is_auth = "authorized" in responsibility.lower() if responsibility else False

        # Dates
        date_opened = extract(r"Date\s+Opened\s+(\d{1,2}/\d{1,2}/\d{4})")
        date_closed_str = extract(r"Date\s+Closed\s+(\d{1,2}/\d{1,2}/\d{4})")

        # Payment history: look for Rating lines with OK/30/60/90
        payment_symbols = self._extract_payment_ratings(section)
        late_30, late_60, late_90 = count_late_payments(payment_symbols)

        return ParsedAccount(
            creditor_name=creditor_name,
            account_type=map_account_type(type_str) if type_str else "other",
            bureau="transunion",
            account_number_last4=last4,
            current_balance=self.parse_dollar(balance_str),
            credit_limit=self.parse_dollar(limit_str),
            highest_balance=self.parse_dollar(high_balance_str),
            monthly_payment=self.parse_dollar(payment_str),
            payment_status=map_payment_status(status) if status else "current",
            date_opened=self.parse_date(date_opened) if date_opened else None,
            date_closed=self.parse_date(date_closed_str) if date_closed_str else None,
            late_payments_30=late_30,
            late_payments_60=late_60,
            late_payments_90=late_90,
            is_authorized_user=is_auth,
            raw_section=section[:500],
        )

    def _extract_payment_ratings(self, section: str) -> list[str]:
        """Extract Rating values from TransUnion's payment history.

        TransUnion format:
          Rating    Rating    Rating
          OK        OK        30
        """
        symbols: list[str] = []

        # Find lines after "Rating" labels
        rating_pattern = re.compile(
            r"Rating\s+Rating\s+Rating\s*\n"
            r"(.*?)(?:\n|$)",
            re.IGNORECASE,
        )
        for m in rating_pattern.finditer(section):
            values = m.group(1).strip().split()
            for v in values:
                v = v.strip()
                if v.upper() in ("OK", "30", "60", "90", "120", "150", "180", "CO"):
                    symbols.append(v.upper())

        # Also check single Rating lines
        single_rating = re.compile(r"Rating\s*\n\s*(OK|30|60|90|120|150|180|CO)\b", re.IGNORECASE)
        for m in single_rating.finditer(section):
            symbols.append(m.group(1).upper())

        return symbols

    def parse_scores(self, text: str) -> list[ParsedScore]:
        scores: list[ParsedScore] = []

        patterns = [
            re.compile(r"(?:TransUnion\s+)?(?:VantageScore|Credit\s+Score|Score)[:\s]*(\d{3})", re.IGNORECASE),
            re.compile(r"Score[:\s]+(\d{3})", re.IGNORECASE),
        ]

        for pattern in patterns:
            for m in pattern.finditer(text):
                score_val = int(m.group(1))
                if 300 <= score_val <= 850:
                    scores.append(ParsedScore(
                        bureau="transunion",
                        scoring_model=map_scoring_model("vantage 3", "transunion"),
                        score_value=score_val,
                        score_date=datetime.now(timezone.utc),
                    ))
                    return scores

        return scores

    def parse_inquiries(self, text: str) -> list[ParsedInquiry]:
        inquiries: list[ParsedInquiry] = []

        inq_start = text.find("Inquiries")
        if inq_start == -1:
            inq_start = text.find("Regular Inquiries")
        if inq_start == -1:
            return inquiries

        inq_text = text[inq_start:]

        # TransUnion inquiry format
        inq_pattern = re.compile(
            r"([A-Z][A-Z &/\'\.\,\-]+)\n"
            r"[^\n]*?"
            r"(\d{1,2}/\d{1,2}/\d{4})",
            re.MULTILINE,
        )

        for m in inq_pattern.finditer(inq_text):
            inquiries.append(ParsedInquiry(
                creditor_name=m.group(1).strip().title(),
                inquiry_date=self.parse_date(m.group(2)),
                inquiry_type="hard",
            ))

        return inquiries
