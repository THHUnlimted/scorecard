"""Gap recommendation model for cross-bureau detection results.

When a dispute resolves successfully at one bureau, gap detection
compares tradeline data across bureaus and creates GapRecommendation
records for discrepancies.  These are RLS-protected and auditable.
"""

import enum
import uuid
from typing import Optional

from sqlalchemy import Enum, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UserOwnedMixin


class GapType(str, enum.Enum):
    """Type of gap detected across bureaus."""

    MISSING_AT_BUREAU = "missing_at_bureau"
    BALANCE_MISMATCH = "balance_mismatch"
    STATUS_MISMATCH = "status_mismatch"


class GapStatus(str, enum.Enum):
    """Lifecycle status of a gap recommendation."""

    PENDING = "pending"
    ACCEPTED = "accepted"
    DISMISSED = "dismissed"
    PREFILLED = "prefilled"


class GapRecommendation(Base, TimestampMixin, UserOwnedMixin):
    """Cross-bureau gap recommendation.

    Created by gap detection when a dispute resolves successfully at
    one bureau and discrepancies are found at other bureaus.

    RLS enforced via UserOwnedMixin (user_id).
    """

    __tablename__ = "gap_recommendations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # Source: the instance that resolved successfully
    source_instance_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("dispute_instances.id"),
        nullable=False,
        index=True,
    )
    source_bureau: Mapped[str] = mapped_column(String(50), nullable=False)

    # Target: the bureau where the gap exists
    target_bureau: Mapped[str] = mapped_column(String(50), nullable=False)

    # Tradeline identification
    creditor_name: Mapped[str] = mapped_column(String(255), nullable=False)
    account_number_suffix: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )

    # Detection details
    gap_type: Mapped[str] = mapped_column(
        Enum(GapType, name="gap_type_enum", create_constraint=False),
        nullable=False,
    )
    match_score: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0
    )
    priority_score: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0
    )

    # Status
    status: Mapped[str] = mapped_column(
        Enum(GapStatus, name="gap_status_enum", create_constraint=False),
        nullable=False,
        default=GapStatus.PENDING,
    )

    # Pre-filled instance (if user accepts the recommendation)
    prefilled_instance_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("dispute_instances.id"),
        nullable=True,
    )

    # Extra context: GE validation results, balance deltas, etc.
    metadata_: Mapped[Optional[dict]] = mapped_column(
        "metadata", JSONB, nullable=True
    )

    # Relationships (string refs to avoid circular imports)
    source_instance: Mapped["DisputeInstance"] = relationship(
        "DisputeInstance", foreign_keys=[source_instance_id]
    )
    prefilled_instance: Mapped[Optional["DisputeInstance"]] = relationship(
        "DisputeInstance", foreign_keys=[prefilled_instance_id]
    )
