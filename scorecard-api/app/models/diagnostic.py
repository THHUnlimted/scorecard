"""DiagnosticResult model — stores 5-factor FICO breakdown reports.

Append-only: diagnostics are generated and stored, never mutated.
Each record contains a full JSONB report_data payload plus summary fields
for efficient querying (primary_drag_factor, overall_score_potential).
"""

import enum

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UserOwnedMixin, generate_uuid


class DiagnosticFactor(str, enum.Enum):
    """The five FICO score factors."""

    PAYMENT_HISTORY = "payment_history"
    UTILIZATION = "utilization"
    CREDIT_AGE = "credit_age"
    CREDIT_MIX = "credit_mix"
    INQUIRIES = "inquiries"


class StalenessTrigger(str, enum.Enum):
    """Why a cached diagnostic was invalidated."""

    SCORE_CHANGE = "score_change"
    UTILIZATION_CHANGE = "utilization_change"
    NEW_ACCOUNT = "new_account"
    DISPUTE_RESOLVED = "dispute_resolved"
    MANUAL = "manual"
    INITIAL = "initial"


class FactorStatus(str, enum.Enum):
    """Traffic-light status for a single factor."""

    GOOD = "good"
    NEEDS_ATTENTION = "needs_attention"
    CRITICAL = "critical"


class DiagnosticResult(Base, TimestampMixin, UserOwnedMixin):
    """Persisted 5-factor diagnostic report.

    Append-only — no __versioned__, no UPDATE grants.
    RLS enforced via user_id (UserOwnedMixin).
    """

    __tablename__ = "diagnostic_results"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    report_data: Mapped[dict] = mapped_column(JSONB, nullable=False)
    overall_score_potential: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    primary_drag_factor: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    staleness_trigger: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    generated_at: Mapped[str] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    expires_at: Mapped[str | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
