"""Abstract base class for bureau-specific credit report parsers.

Provides shared utilities for date parsing, dollar amount parsing,
and the template method pattern for the full parse pipeline.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Optional

from app.services.report_parser.models import (
    ParsedAccount,
    ParsedInquiry,
    ParsedReport,
    ParsedScore,
)


class BaseBureauParser(ABC):
    """Abstract base for bureau-specific parsers.

    Subclasses implement the extraction methods; the ``parse()``
    template method orchestrates the pipeline and collects warnings.
    """

    bureau: str = ""  # Overridden by subclasses

    @abstractmethod
    def parse_accounts(self, text: str) -> list[ParsedAccount]:
        """Extract accounts/tradelines from the report text."""
        ...

    @abstractmethod
    def parse_scores(self, text: str) -> list[ParsedScore]:
        """Extract credit scores from the report text."""
        ...

    @abstractmethod
    def parse_inquiries(self, text: str) -> list[ParsedInquiry]:
        """Extract credit inquiries from the report text."""
        ...

    def parse_personal_info(self, text: str) -> dict:
        """Extract personal information (name, address) — optional override."""
        return {}

    def parse(self, text: str) -> ParsedReport:
        """Template method: parse all sections and collect warnings."""
        warnings: list[str] = []
        accounts: list[ParsedAccount] = []
        scores: list[ParsedScore] = []
        inquiries: list[ParsedInquiry] = []
        personal_info: dict = {}

        try:
            accounts = self.parse_accounts(text)
        except Exception as e:
            warnings.append(f"Account parsing error: {e}")

        try:
            scores = self.parse_scores(text)
        except Exception as e:
            warnings.append(f"Score parsing error: {e}")

        try:
            inquiries = self.parse_inquiries(text)
        except Exception as e:
            warnings.append(f"Inquiry parsing error: {e}")

        try:
            personal_info = self.parse_personal_info(text)
        except Exception as e:
            warnings.append(f"Personal info parsing error: {e}")

        if not accounts:
            warnings.append("No accounts were found in the report")
        if not scores:
            warnings.append("No credit scores were found in the report")

        return ParsedReport(
            bureau=self.bureau,
            accounts=accounts,
            scores=scores,
            inquiries=inquiries,
            personal_info=personal_info,
            parse_warnings=warnings,
            raw_text=text,
        )

    # ─── Shared Utility Methods ───────────────────────────────────────

    @staticmethod
    def parse_date(text: str) -> Optional[date]:
        """Parse a date string from various bureau formats.

        Handles: MM/DD/YYYY, MM/YYYY, Month YYYY, YYYY-MM-DD, MM-DD-YYYY
        """
        text = text.strip()
        if not text or text == "-" or text.lower() in ("n/a", "na", "none", ""):
            return None

        # MM/DD/YYYY or MM-DD-YYYY
        m = re.match(r"(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})", text)
        if m:
            try:
                return date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
            except ValueError:
                pass

        # YYYY-MM-DD (ISO)
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", text)
        if m:
            try:
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                pass

        # MM/YYYY
        m = re.match(r"(\d{1,2})[/\-](\d{4})", text)
        if m:
            try:
                return date(int(m.group(2)), int(m.group(1)), 1)
            except ValueError:
                pass

        # Month YYYY (e.g., "January 2024", "Jan 2024")
        months = {
            "jan": 1, "january": 1, "feb": 2, "february": 2,
            "mar": 3, "march": 3, "apr": 4, "april": 4,
            "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
            "aug": 8, "august": 8, "sep": 9, "september": 9,
            "oct": 10, "october": 10, "nov": 11, "november": 11,
            "dec": 12, "december": 12,
        }
        m = re.match(r"(\w+)\s+(\d{4})", text)
        if m:
            month_str = m.group(1).lower()
            if month_str in months:
                try:
                    return date(int(m.group(2)), months[month_str], 1)
                except ValueError:
                    pass

        return None

    @staticmethod
    def parse_dollar(text: str) -> Optional[float]:
        """Parse a dollar amount from various formats.

        Handles: $1,234.56, 1234.56, $0, ($123), -$123, negative amounts.
        """
        if not text:
            return None

        text = text.strip()
        if text in ("-", "N/A", "n/a", "NA", "", "--"):
            return None

        # Detect negative: parentheses or leading minus
        negative = False
        if text.startswith("(") and text.endswith(")"):
            negative = True
            text = text[1:-1]
        elif text.startswith("-"):
            negative = True
            text = text[1:]

        # Remove $ and commas
        text = text.replace("$", "").replace(",", "").strip()

        if not text:
            return None

        try:
            value = float(text)
            return -value if negative else value
        except ValueError:
            return None

    @staticmethod
    def extract_last4(account_number: str) -> Optional[str]:
        """Extract the last 4 digits from a masked account number.

        Handles: XXXX1234, ****1234, ...1234, partial masking.
        """
        if not account_number:
            return None

        # Find the last 4 consecutive digits
        digits = re.findall(r"\d+", account_number)
        if digits:
            last_group = digits[-1]
            return last_group[-4:] if len(last_group) >= 4 else last_group

        return None

    @staticmethod
    def detect_authorized_user(text: str) -> bool:
        """Check if an account section indicates authorized user status."""
        patterns = [
            re.compile(r"authorized\s*user", re.IGNORECASE),
            re.compile(r"individual\s*account.*authorized", re.IGNORECASE),
            re.compile(r"ownership.*authorized", re.IGNORECASE),
        ]
        return any(p.search(text) for p in patterns)
