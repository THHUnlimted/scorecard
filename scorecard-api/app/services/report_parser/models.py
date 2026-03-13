"""Dataclasses for parsed credit report data.

These are intermediate representations between raw PDF text and
SQLAlchemy models. They carry no DB dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass
class ParsedAccount:
    """A single account/tradeline extracted from a credit report."""

    creditor_name: str
    account_type: str  # Mapped to AccountType enum values
    bureau: str
    account_number_last4: str | None = None
    current_balance: float | None = None
    credit_limit: float | None = None
    monthly_payment: float | None = None
    payment_status: str | None = None  # Mapped to PaymentStatus enum values
    date_opened: date | None = None
    date_closed: date | None = None
    last_payment_date: date | None = None
    late_payments_30: int = 0
    late_payments_60: int = 0
    late_payments_90: int = 0
    is_authorized_user: bool = False
    highest_balance: float | None = None
    raw_section: str = ""  # Original text for debugging


@dataclass
class ParsedScore:
    """A credit score extracted from a report."""

    bureau: str
    scoring_model: str  # Mapped to ScoringModel enum values
    score_value: int
    score_date: datetime | None = None


@dataclass
class ParsedInquiry:
    """A credit inquiry extracted from a report."""

    creditor_name: str
    inquiry_date: date | None = None
    inquiry_type: str = "hard"  # hard or soft


@dataclass
class ParsedReport:
    """Full parsed result from a credit report PDF."""

    bureau: str
    accounts: list[ParsedAccount] = field(default_factory=list)
    scores: list[ParsedScore] = field(default_factory=list)
    inquiries: list[ParsedInquiry] = field(default_factory=list)
    personal_info: dict = field(default_factory=dict)
    parse_warnings: list[str] = field(default_factory=list)
    raw_text: str = ""
