"""Credit account ORM model and related enums."""

import enum
import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Date, DateTime, Enum, Float, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UserOwnedMixin, generate_uuid
from app.services.encryption import EncryptedString


class AccountType(str, enum.Enum):
    CREDIT_CARD = "credit_card"
    AUTO_LOAN = "auto_loan"
    MORTGAGE = "mortgage"
    STUDENT_LOAN = "student_loan"
    PERSONAL_LOAN = "personal_loan"
    HOME_EQUITY = "home_equity"
    COLLECTION = "collection"
    OTHER = "other"


class PaymentStatus(str, enum.Enum):
    CURRENT = "current"
    LATE_30 = "late_30"
    LATE_60 = "late_60"
    LATE_90 = "late_90"
    LATE_120 = "late_120"
    LATE_150 = "late_150"
    LATE_180 = "late_180"
    COLLECTION = "collection"
    CHARGE_OFF = "charge_off"
    CLOSED = "closed"


class Account(Base, TimestampMixin, UserOwnedMixin):
    """Credit account record.

    Stores tradeline information from credit reports.  UUID PK matches
    the Dispute pattern.  RLS via UserOwnedMixin.
    """

    __tablename__ = "accounts"
    __versioned__ = {}

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    creditor_name: Mapped[str] = mapped_column(String(255), nullable=False)
    account_type: Mapped[str] = mapped_column(
        Enum(AccountType, name="account_type_enum", create_constraint=False),
        nullable=False,
    )
    # PII: encrypted at rest
    account_number_last4: Mapped[Optional[str]] = mapped_column(
        EncryptedString(length=500), nullable=True
    )
    current_balance: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    credit_limit: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    monthly_payment: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    payment_status: Mapped[Optional[str]] = mapped_column(
        Enum(PaymentStatus, name="payment_status_enum", create_constraint=False),
        nullable=True,
    )
    date_opened: Mapped[Optional[date]] = mapped_column(
        Date, nullable=True
    )
    date_closed: Mapped[Optional[date]] = mapped_column(
        Date, nullable=True
    )
    last_payment_date: Mapped[Optional[date]] = mapped_column(
        Date, nullable=True
    )
    late_payments_30: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    late_payments_60: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    late_payments_90: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    is_authorized_user: Mapped[bool] = mapped_column(
        nullable=False, default=False, server_default="false"
    )
    bureau: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )
