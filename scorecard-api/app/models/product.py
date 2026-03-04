"""Product catalog ORM model with related enums.

Products are shared data (no user_id, no RLS). The catalog stores
credit cards and loans with underwriting criteria for the
CreditDiagnosticService and Card Recommendations page.
"""

import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Enum, Float, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, generate_uuid
from app.models.score import ScoringModel
from app.services.encryption import EncryptedString


class ProductType(str, enum.Enum):
    CREDIT_CARD = "credit_card"
    PERSONAL_LOAN = "personal_loan"
    AUTO_LOAN = "auto_loan"
    SECURED_CARD = "secured_card"


class ProductCategory(str, enum.Enum):
    TRAVEL = "travel"
    CASH_BACK = "cash_back"
    BALANCE_TRANSFER = "balance_transfer"
    STUDENT = "student"
    BUSINESS = "business"
    SECURED = "secured"
    REWARDS = "rewards"


class DataConfidence(str, enum.Enum):
    VERIFIED = "verified"
    COMMUNITY = "community"
    ESTIMATED = "estimated"


class Product(Base, TimestampMixin):
    """Credit card/loan product with underwriting criteria.

    Shared data — no UserOwnedMixin, no RLS, no __versioned__.
    Admin endpoints gated by ADMIN_USER_IDS env-var guard.
    """

    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("issuer", "product_name", name="uq_products_issuer_name"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    issuer: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True
    )
    product_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    product_type: Mapped[str] = mapped_column(
        Enum(ProductType, name="product_type_enum", create_constraint=False),
        nullable=False,
    )
    category: Mapped[str] = mapped_column(
        Enum(ProductCategory, name="product_category_enum", create_constraint=False),
        nullable=False,
    )
    data_confidence: Mapped[str] = mapped_column(
        Enum(DataConfidence, name="data_confidence_enum", create_constraint=False),
        nullable=False,
    )
    preferred_scoring_model: Mapped[Optional[str]] = mapped_column(
        Enum(ScoringModel, name="scoring_model_enum", create_constraint=False),
        nullable=True,
    )
    preferred_bureau: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )

    # Underwriting criteria (all nullable — not all products publish these)
    min_fico_score: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    min_income: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    max_utilization: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    max_dti: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    min_account_age_months: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    max_inquiries_12mo: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    special_requirements: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )

    # Product details
    annual_fee: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )
    signup_bonus_description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )

    # Affiliate data (FTC compliance — never exposed in public responses)
    affiliate_url: Mapped[Optional[str]] = mapped_column(
        EncryptedString(length=1000), nullable=True
    )
    affiliate_commission_cents: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )

    # Status
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )
    last_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
