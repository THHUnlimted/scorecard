"""Dispute and DisputeInstance ORM models.

A Dispute represents a parent issue with a tradeline.  Each bureau gets
its own DisputeInstance which carries independent state-machine state.
"""

import enum
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Enum, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UserOwnedMixin
from app.services.encryption import EncryptedString


class Bureau(str, enum.Enum):
    EXPERIAN = "experian"
    EQUIFAX = "equifax"
    TRANSUNION = "transunion"


class DisputeStatus(str, enum.Enum):
    """Canonical dispute states from DISPUTE_ENGINE.md."""

    IDENTIFIED = "identified"
    EVIDENCE_GATHERING = "evidence_gathering"
    LETTER_DRAFTED = "letter_drafted"
    LETTER_SENT = "letter_sent"
    AWAITING_RESPONSE = "awaiting_response"
    RESPONSE_RECEIVED = "response_received"
    ESCALATED = "escalated"
    RESOLVED_SUCCESS = "resolved_success"
    RESOLVED_DENIED = "resolved_denied"
    UNDER_REVIEW = "under_review"
    CROSS_BUREAU_CHECK = "cross_bureau_check"
    FULLY_RESOLVED = "fully_resolved"
    DISMISSED = "dismissed"
    ABANDONED = "abandoned"
    REVISION_REQUESTED = "revision_requested"
    CFPB_COMPLAINT_FILED = "cfpb_complaint_filed"
    LEGAL_REFERRAL = "legal_referral"


class Dispute(Base, TimestampMixin, UserOwnedMixin):
    """Parent dispute record for a tradeline issue.

    RLS policy enforces that only the owning user can read/write rows.
    sqlalchemy-continuum tracks field-level data mutations (what changed in
    a record, who changed it, and when) via automatic version tables.
    """

    __tablename__ = "disputes"
    # continuum tracks field-level data mutations — see dispute_state_transitions
    # for workflow event audit (state A → state B, who triggered it, when)
    __versioned__ = {}

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    # Tradeline reference (will link to tradelines table when Phase 1 Step 4 adds it)
    tradeline_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    bureau: Mapped[Optional[str]] = mapped_column(
        Enum(Bureau, name="bureau_enum", create_constraint=False),
        nullable=True,
    )
    error_type: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    instances: Mapped[list["DisputeInstance"]] = relationship(
        back_populates="dispute", cascade="all, delete-orphan"
    )


class DisputeInstance(Base, TimestampMixin, UserOwnedMixin):
    """Per-bureau state machine instance linked to a parent Dispute.

    Each bureau dispute progresses independently through the state machine.
    RLS policy enforces ownership.
    continuum tracks field-level data mutations — see dispute_state_transitions
    for workflow event audit (state A → state B, who triggered it, when).
    """

    __tablename__ = "dispute_instances"
    # continuum tracks field-level data mutations on this model
    __versioned__ = {}

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dispute_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("disputes.id"), nullable=False
    )
    bureau: Mapped[str] = mapped_column(
        Enum(Bureau, name="bureau_enum", create_constraint=False),
        nullable=False,
    )
    current_state: Mapped[str] = mapped_column(
        Enum(DisputeStatus, name="dispute_status_enum", create_constraint=False),
        nullable=False,
        default=DisputeStatus.IDENTIFIED,
    )
    # PII: encrypted at rest via EncryptedString (AES-256-GCM)
    account_number_last4: Mapped[Optional[str]] = mapped_column(
        EncryptedString(length=500), nullable=True
    )
    # Tradeline fields for cross-bureau normalization and matching (Step 2e)
    creditor_name: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True
    )
    reported_balance: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    # 30-day FCRA response window — set when letter is sent
    response_due_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    dispute: Mapped["Dispute"] = relationship(back_populates="instances")
    letters: Mapped[list["DisputeLetter"]] = relationship(
        "DisputeLetter", back_populates="instance", cascade="all, delete-orphan"
    )
    transitions: Mapped[list["DisputeStateTransition"]] = relationship(
        "DisputeStateTransition", back_populates="instance", cascade="all, delete-orphan"
    )
