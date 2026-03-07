"""ProductOutcome model — user-reported approval/denial outcomes.

Mutable: outcome transitions from pending → approved/denied.
RLS enforced via user_id (UserOwnedMixin).
"""

import enum

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UserOwnedMixin, generate_uuid


class OutcomeStatus(str, enum.Enum):
    APPROVED = "approved"
    DENIED = "denied"
    PENDING = "pending"


class ProductOutcome(Base, TimestampMixin, UserOwnedMixin):
    """User-reported product application outcome.

    Mutable — outcome, credit_line_amount, denial_reason updated after
    creation (pending → approved/denied).
    RLS enforced via user_id (UserOwnedMixin).
    """

    __tablename__ = "product_outcomes"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    product_id: Mapped[str] = mapped_column(
        String(36), nullable=False
    )
    outcome: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="pending"
    )
    reported_at: Mapped[str] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    credit_line_amount: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    denial_reason: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )
    diagnostic_snapshot_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True
    )
