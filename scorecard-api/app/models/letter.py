"""DisputeLetter ORM model.

Each letter version is immutable — edits create new versions, never overwrite.
RLS enforced via user_id.

PII fields (sender_name, sender_address, recipient_address) are encrypted
at rest using EncryptedString (AES-256-GCM) per COMPLIANCE.md requirements.
"""

import enum
import uuid
from typing import Optional

from sqlalchemy import Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UserOwnedMixin
from app.services.encryption import EncryptedString


class LetterType(str, enum.Enum):
    """Five letter types from DISPUTE_ENGINE.md."""

    GOODWILL_ADJUSTMENT = "goodwill_adjustment"
    CFPB_COMPLAINT = "cfpb_complaint"
    ADVERSE_ACTION_RESPONSE = "adverse_action_response"
    PAY_FOR_DELETE = "pay_for_delete"
    BUREAU_DISPUTE = "bureau_dispute"


class LetterStatus(str, enum.Enum):
    DRAFT = "draft"
    COMPLIANCE_PASSED = "compliance_passed"
    COMPLIANCE_FAILED = "compliance_failed"
    EXPORTED = "exported"
    SENT = "sent"


class DisputeLetter(Base, TimestampMixin, UserOwnedMixin):
    """Immutable letter version record.

    Every generated version is stored — never overwrite a prior artifact.
    RLS policy restricts access to the owning user.
    continuum tracks field-level data mutations — see dispute_state_transitions
    for workflow event audit (state A → state B, who triggered it, when).

    PII fields encrypted at rest:
      - sender_name      (user's full name)
      - sender_address   (user's mailing address)
      - recipient_address (letter recipient's address)
    """

    __tablename__ = "dispute_letters"
    # continuum tracks field-level data mutations on this model
    __versioned__ = {}

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    instance_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("dispute_instances.id"),
        nullable=False,
    )
    letter_type: Mapped[str] = mapped_column(
        Enum(LetterType, name="letter_type_enum", create_constraint=False),
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    # Structured letter content (sections as JSON)
    content: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    # File paths for generated artifacts
    docx_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    pdf_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(
        Enum(LetterStatus, name="letter_status_enum", create_constraint=False),
        nullable=False,
        default=LetterStatus.DRAFT,
    )

    # --- PII fields: encrypted at rest via AES-256-GCM ---
    sender_name: Mapped[Optional[str]] = mapped_column(
        EncryptedString(length=500), nullable=True
    )
    sender_address: Mapped[Optional[str]] = mapped_column(
        EncryptedString(length=1000), nullable=True
    )
    recipient_address: Mapped[Optional[str]] = mapped_column(
        EncryptedString(length=1000), nullable=True
    )

    # Relationship
    instance: Mapped["DisputeInstance"] = relationship(
        "DisputeInstance", back_populates="letters"
    )
