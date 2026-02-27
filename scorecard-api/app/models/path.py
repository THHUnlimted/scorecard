"""CreditPath and PathStep ORM models with related enums."""

import enum
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UserOwnedMixin, generate_uuid


class GoalType(str, enum.Enum):
    MORTGAGE_READINESS = "mortgage_readiness"
    GENERAL_IMPROVEMENT = "general_improvement"
    CARD_APPROVAL = "card_approval"


class PathStrategy(str, enum.Enum):
    RECOMMENDED = "recommended"
    FASTER = "faster"
    RISKY = "risky"


class PathStatus(str, enum.Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    ABANDONED = "abandoned"
    SUPERSEDED = "superseded"


class TriggerType(str, enum.Enum):
    SCORE_CHANGE = "score_change"
    UTILIZATION_CHANGE = "utilization_change"
    NEW_ACCOUNT = "new_account"
    DISPUTE_RESOLVED = "dispute_resolved"
    MANUAL = "manual"


class RecalculationStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    FAILED = "failed"


class StepStatus(str, enum.Enum):
    LOCKED = "locked"
    AVAILABLE = "available"
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    FAILED = "failed"


class VerificationType(str, enum.Enum):
    SELF_REPORTED = "self_reported"
    SCORE_CHECK = "score_check"
    ACCOUNT_UPDATE = "account_update"
    DOCUMENT_UPLOAD = "document_upload"


class CreditPath(Base, TimestampMixin, UserOwnedMixin):
    """AI-generated credit improvement path.

    Each path represents a strategy (recommended, faster, risky) with
    ordered steps and estimated score impact.  RLS via UserOwnedMixin.
    """

    __tablename__ = "credit_paths"
    __versioned__ = {}

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    goal_type: Mapped[str] = mapped_column(
        Enum(GoalType, name="goal_type_enum", create_constraint=False),
        nullable=False,
    )
    strategy: Mapped[str] = mapped_column(
        Enum(PathStrategy, name="path_strategy_enum", create_constraint=False),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_timeline_days: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    estimated_score_impact_low: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    estimated_score_impact_high: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    tradeoffs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum(PathStatus, name="path_status_enum", create_constraint=False),
        nullable=False,
        default=PathStatus.ACTIVE,
    )
    financial_constraints: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )
    compliance_status: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    ai_model_used: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )
    ai_cost_estimate: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    generation_group_id: Mapped[str] = mapped_column(
        String(36), nullable=False
    )

    steps: Mapped[list["PathStep"]] = relationship(
        "PathStep",
        back_populates="path",
        order_by="PathStep.step_order",
        cascade="all, delete-orphan",
    )


class PathStep(Base, TimestampMixin, UserOwnedMixin):
    """A single step within a credit improvement path.

    Steps are ordered and may have dependency chains (DAG).
    RLS via UserOwnedMixin.
    """

    __tablename__ = "path_steps"
    __versioned__ = {}

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    path_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("credit_paths.id"), nullable=False
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    action_type: Mapped[str] = mapped_column(String(100), nullable=False)
    action_params: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )
    estimated_duration_days: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    estimated_score_impact_low: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    estimated_score_impact_high: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    depends_on: Mapped[Optional[list]] = mapped_column(
        JSONB, nullable=True
    )
    status: Mapped[str] = mapped_column(
        Enum(StepStatus, name="step_status_enum", create_constraint=False),
        nullable=False,
        default=StepStatus.PENDING,
    )
    verification_type: Mapped[Optional[str]] = mapped_column(
        Enum(VerificationType, name="verification_type_enum", create_constraint=False),
        nullable=True,
    )
    verification_notes: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    compliance_status: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    path: Mapped["CreditPath"] = relationship(
        "CreditPath", back_populates="steps"
    )


class PathStepTransition(Base, TimestampMixin):
    """Append-only step transition log — tracks step workflow events.

    INSERT-only: no UPDATE or DELETE operations are permitted.
    No __versioned__ — this IS the audit trail.
    """

    __tablename__ = "path_step_transitions"
    __table_args__ = (
        Index("ix_path_step_transitions_step_created", "step_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    step_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("path_steps.id"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    from_status: Mapped[str] = mapped_column(String(50), nullable=False)
    to_status: Mapped[str] = mapped_column(String(50), nullable=False)
    trigger: Mapped[str] = mapped_column(String(100), nullable=False)
    actor_type: Mapped[str] = mapped_column(
        Enum(
            "user", "system",
            name="step_actor_type_enum",
            create_constraint=False,
        ),
        nullable=False,
    )
    actor_id: Mapped[str] = mapped_column(String(255), nullable=False)
    metadata_: Mapped[Optional[dict]] = mapped_column(
        "metadata", JSONB, nullable=True, default=dict
    )


class PathRecalculation(Base, TimestampMixin, UserOwnedMixin):
    """Tracks path recalculation events triggered by credit profile changes.

    Each record captures the trigger, old/new paths, diff summary, and status.
    RLS via UserOwnedMixin.
    """

    __tablename__ = "path_recalculations"
    __table_args__ = (
        Index("ix_path_recalculations_user_created", "user_id", "created_at"),
        Index("ix_path_recalculations_user_status", "user_id", "status"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    trigger_type: Mapped[str] = mapped_column(
        Enum(TriggerType, name="trigger_type_enum", create_constraint=False),
        nullable=False,
    )
    trigger_data: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )
    old_path_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("credit_paths.id"), nullable=True
    )
    new_path_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("credit_paths.id"), nullable=True
    )
    diff_summary: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )
    status: Mapped[str] = mapped_column(
        Enum(RecalculationStatus, name="recalculation_status_enum", create_constraint=False),
        nullable=False,
        default=RecalculationStatus.PENDING,
    )
    error_message: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )
