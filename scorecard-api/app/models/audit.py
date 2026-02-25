"""Audit models: append-only state transitions and evidence metadata.

DisputeStateTransition is the immutable audit trail for every workflow
state change.  Rows are INSERT-only — never updated or deleted.

DisputeEvidence stores metadata about uploaded evidence documents.
The AI never receives raw files, only this metadata.
"""

import enum
import uuid
from typing import Optional

from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UserOwnedMixin


class ActorType(str, enum.Enum):
    USER = "user"
    SYSTEM = "system"


class DisputeStateTransition(Base, TimestampMixin):
    """Append-only transition log — tracks workflow events.

    dispute_state_transitions tracks workflow audit: state A → state B,
    who triggered the transition, and when.  This is distinct from
    sqlalchemy-continuum which tracks field-level data mutations (what
    changed in a record).  Both are required; neither duplicates the other.

    INSERT-only: no UPDATE or DELETE operations are permitted.
    """

    __tablename__ = "dispute_state_transitions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    instance_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("dispute_instances.id"),
        nullable=False,
        index=True,
    )
    from_state: Mapped[str] = mapped_column(String(50), nullable=False)
    to_state: Mapped[str] = mapped_column(String(50), nullable=False)
    trigger: Mapped[str] = mapped_column(String(100), nullable=False)
    actor_type: Mapped[str] = mapped_column(
        Enum(ActorType, name="actor_type_enum", create_constraint=False),
        nullable=False,
    )
    actor_id: Mapped[str] = mapped_column(String(255), nullable=False)
    # Arbitrary context: reason, evidence refs, system notes
    metadata_: Mapped[Optional[dict]] = mapped_column(
        "metadata", JSONB, nullable=True
    )

    # Relationship
    instance: Mapped["DisputeInstance"] = relationship(
        "DisputeInstance", back_populates="transitions"
    )


class DisputeEvidence(Base, TimestampMixin, UserOwnedMixin):
    """Evidence metadata attached to a dispute.

    Stores type, description, and a file reference — never the raw file
    content.  The AI receives only this metadata for letter generation.
    RLS enforced via user_id.
    continuum tracks field-level data mutations — see dispute_state_transitions
    for workflow event audit (state A → state B, who triggered it, when).
    """

    __tablename__ = "dispute_evidence"
    # continuum tracks field-level data mutations on this model
    __versioned__ = {}

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dispute_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("disputes.id"), nullable=False
    )
    evidence_type: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    file_reference: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True
    )
