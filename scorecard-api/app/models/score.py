"""Score and ScoreSimulation ORM models with related enums."""

import enum
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Enum, Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UserOwnedMixin, generate_uuid


class ScoringModel(str, enum.Enum):
    FICO_8 = "fico_8"
    FICO_AUTO_8 = "fico_auto_8"
    FICO_BANKCARD_8 = "fico_bankcard_8"
    FICO_2 = "fico_2"
    FICO_4 = "fico_4"
    FICO_5 = "fico_5"
    VANTAGE_3 = "vantage_3"
    VANTAGE_4 = "vantage_4"


class ScoreSource(str, enum.Enum):
    MANUAL_ENTRY = "manual_entry"
    CREDIT_REPORT_IMPORT = "credit_report_import"
    MONITORING_SERVICE = "monitoring_service"


class SimulationActionType(str, enum.Enum):
    PAY_DOWN_BALANCE = "pay_down_balance"
    OPEN_ACCOUNT = "open_account"
    CLOSE_ACCOUNT = "close_account"
    DISPUTE_ITEM = "dispute_item"
    BECOME_AUTHORIZED_USER = "become_authorized_user"
    REQUEST_CREDIT_LIMIT_INCREASE = "request_credit_limit_increase"


class ComplianceStatus(str, enum.Enum):
    COMPLIANCE_PASSED = "compliance_passed"
    COMPLIANCE_FAILED = "compliance_failed"
    PENDING_REVIEW = "pending_review"


class ConfidenceLevel(str, enum.Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Score(Base, TimestampMixin, UserOwnedMixin):
    """Append-only credit score record.

    NO ``__versioned__`` — scores are immutable once inserted.
    RLS enforced via UserOwnedMixin.  DB-level GRANT restricts to
    SELECT + INSERT only (no UPDATE or DELETE).
    """

    __tablename__ = "scores"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    bureau: Mapped[str] = mapped_column(String(50), nullable=False)
    scoring_model: Mapped[str] = mapped_column(
        Enum(ScoringModel, name="scoring_model_enum", create_constraint=False),
        nullable=False,
    )
    score_value: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str] = mapped_column(
        Enum(ScoreSource, name="score_source_enum", create_constraint=False),
        nullable=False,
    )
    score_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ScoreSimulation(Base, TimestampMixin, UserOwnedMixin):
    """Score simulation result record.

    Stores the action, computed results, and compliance gating outcome.
    JSONB fields hold per-model score ranges and action parameters.
    """

    __tablename__ = "score_simulations"
    __versioned__ = {}

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    action_type: Mapped[str] = mapped_column(
        Enum(SimulationActionType, name="simulation_action_type_enum", create_constraint=False),
        nullable=False,
    )
    action_params: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )
    results: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )
    explanation_text: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )
    disclaimer_text: Mapped[str] = mapped_column(
        Text, nullable=False
    )
    compliance_status: Mapped[str] = mapped_column(
        Enum(ComplianceStatus, name="compliance_status_enum", create_constraint=False),
        nullable=False,
    )
    confidence_level: Mapped[Optional[str]] = mapped_column(
        Enum(ConfidenceLevel, name="confidence_level_enum", create_constraint=False),
        nullable=True,
    )
    factors: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )
    ai_cost_estimate: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
