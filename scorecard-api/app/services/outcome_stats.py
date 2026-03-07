"""OutcomeStatsService — aggregate outcome statistics for feedback loop.

Pure-function pattern (like approval_matching.py). Aggregates cross-user
data using a non-RLS session since these methods need to see all users'
outcomes for statistical calculations.
"""

from __future__ import annotations

import logging

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.diagnostic import DiagnosticResult
from app.models.outcome import OutcomeStatus, ProductOutcome
from app.schemas.outcomes import ApprovalStatsResponse, SimilarProfileStatsResponse

logger = logging.getLogger(__name__)

MIN_SAMPLE_SIZE = 10
MIN_CONFIDENCE_UPGRADE_SIZE = 20


class OutcomeStatsService:

    @staticmethod
    def get_product_approval_rate(
        product_id: str, db: Session
    ) -> ApprovalStatsResponse:
        """Compute approval rate for a product across all users.

        Args:
            product_id: The product to query.
            db: A non-RLS session (aggregates cross-user data).
        """
        rows = (
            db.query(
                ProductOutcome.outcome,
                func.count(ProductOutcome.id).label("cnt"),
            )
            .filter(
                ProductOutcome.product_id == product_id,
                ProductOutcome.outcome != OutcomeStatus.PENDING.value,
            )
            .group_by(ProductOutcome.outcome)
            .all()
        )

        approved = 0
        denied = 0
        for outcome_val, cnt in rows:
            if outcome_val == OutcomeStatus.APPROVED.value:
                approved = cnt
            elif outcome_val == OutcomeStatus.DENIED.value:
                denied = cnt

        total = approved + denied
        rate = approved / total if total > 0 else 0.0

        return ApprovalStatsResponse(
            product_id=product_id,
            total_outcomes=total,
            approved_count=approved,
            denied_count=denied,
            approval_rate=round(rate, 4),
            sample_sufficient=total >= MIN_SAMPLE_SIZE,
        )

    @staticmethod
    def get_similar_profile_outcomes(
        primary_drag_factor: str,
        overall_score_potential: int,
        product_id: str,
        db: Session,
    ) -> SimilarProfileStatsResponse:
        """Find outcomes from users with similar diagnostic profiles.

        Matches on same primary_drag_factor and overall_score_potential
        within +/- 50 points.

        Args:
            primary_drag_factor: The user's primary drag factor.
            overall_score_potential: The user's overall score potential.
            product_id: The product to query.
            db: A non-RLS session (aggregates cross-user data).
        """
        query = (
            db.query(ProductOutcome, DiagnosticResult)
            .join(
                DiagnosticResult,
                ProductOutcome.diagnostic_snapshot_id == DiagnosticResult.id,
            )
            .filter(
                ProductOutcome.product_id == product_id,
                ProductOutcome.outcome != OutcomeStatus.PENDING.value,
                DiagnosticResult.primary_drag_factor == primary_drag_factor,
                DiagnosticResult.overall_score_potential.isnot(None),
                DiagnosticResult.overall_score_potential >= overall_score_potential - 50,
                DiagnosticResult.overall_score_potential <= overall_score_potential + 50,
            )
        )

        results = query.all()

        if len(results) < MIN_SAMPLE_SIZE:
            return SimilarProfileStatsResponse(
                product_id=product_id,
                matching_profiles=len(results),
                approved_count=0,
                approval_rate=0.0,
                avg_score_at_application=None,
            )

        approved = sum(
            1 for o, _ in results if o.outcome == OutcomeStatus.APPROVED.value
        )
        total = len(results)
        rate = approved / total if total > 0 else 0.0

        # Average score potential at application
        potentials = [
            d.overall_score_potential for _, d in results
            if d.overall_score_potential is not None
        ]
        avg_score = sum(potentials) / len(potentials) if potentials else None

        return SimilarProfileStatsResponse(
            product_id=product_id,
            matching_profiles=total,
            approved_count=approved,
            approval_rate=round(rate, 4),
            avg_score_at_application=round(avg_score, 1) if avg_score else None,
        )

    @staticmethod
    def should_update_data_confidence(
        product_id: str, db: Session
    ) -> bool:
        """Check if a product has enough outcomes to upgrade data confidence.

        Returns True when total resolved outcomes >= 20.
        """
        total = (
            db.query(func.count(ProductOutcome.id))
            .filter(
                ProductOutcome.product_id == product_id,
                ProductOutcome.outcome != OutcomeStatus.PENDING.value,
            )
            .scalar()
        )
        return (total or 0) >= MIN_CONFIDENCE_UPGRADE_SIZE
