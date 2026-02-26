"""Gap recommendation API endpoints — /api/v1/gaps.

Exposes gap recommendations and pre-fill actions for cross-bureau
dispute follow-up.  All endpoints enforce RLS via verified JWT user_id.
"""

import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.database import get_db, set_rls_user
from app.middleware.auth import get_current_user_id
from app.models.gap import GapRecommendation, GapStatus
from app.schemas.gaps import (
    GapRecommendationListResponse,
    GapRecommendationResponse,
    PreFillRequest,
    PreFillResponse,
)
from app.services.gap_detection import GapDetectionService
from app.services.prefill import PreFillService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["gaps"])


def _correlation_id(request: Request) -> str:
    return getattr(request.state, "correlation_id", "unknown")


# ------------------------------------------------------------------
# GET /gaps — List gap recommendations for a user
# ------------------------------------------------------------------


@router.get(
    "/gaps",
    response_model=GapRecommendationListResponse,
)
def list_gaps(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    status: Optional[str] = Query(
        None, description="Filter by status (pending, accepted, dismissed, prefilled)"
    ),
    db: Session = Depends(get_db),
) -> GapRecommendationListResponse:
    """List gap recommendations for a user.

    Results are ordered by priority_score descending.
    RLS ensures only the user's own recommendations are returned.
    """
    cid = _correlation_id(request)

    set_rls_user(db, user_id)

    service = GapDetectionService()
    gaps = service.get_user_gaps(user_id=user_id, db=db, status=status)

    return GapRecommendationListResponse(
        recommendations=[
            _gap_to_response(gap, cid) for gap in gaps
        ],
        total=len(gaps),
        correlation_id=cid,
    )


# ------------------------------------------------------------------
# GET /gaps/{gap_id} — Get a single gap recommendation
# ------------------------------------------------------------------


@router.get(
    "/gaps/{gap_id}",
    response_model=GapRecommendationResponse,
)
def get_gap(
    gap_id: uuid.UUID,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> GapRecommendationResponse:
    """Get a single gap recommendation by ID."""
    cid = _correlation_id(request)

    set_rls_user(db, user_id)

    service = GapDetectionService()
    gap = service.get_gap_by_id(gap_id, db)
    if gap is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "GAP_NOT_FOUND",
                "message": f"Gap recommendation {gap_id} not found",
            },
        )

    return _gap_to_response(gap, cid)


# ------------------------------------------------------------------
# POST /gaps/prefill — Create a pre-filled follow-up dispute
# ------------------------------------------------------------------


@router.post(
    "/gaps/prefill",
    response_model=PreFillResponse,
    status_code=201,
)
def create_prefilled_dispute(
    body: PreFillRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> PreFillResponse:
    """Create a pre-filled follow-up dispute from a gap recommendation.

    Clones evidence metadata and creates a new dispute instance
    at the target bureau.  The gap recommendation status is updated
    to PREFILLED.
    """
    cid = body.correlation_id or _correlation_id(request)

    set_rls_user(db, user_id)

    detection_service = GapDetectionService()
    gap = detection_service.get_gap_by_id(body.gap_recommendation_id, db)

    if gap is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "GAP_NOT_FOUND",
                "message": f"Gap recommendation {body.gap_recommendation_id} not found",
            },
        )

    # Verify the requesting user owns this gap
    if gap.user_id != user_id:
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "FORBIDDEN",
                "message": "You do not own this gap recommendation",
            },
        )

    # Check gap is in a valid state for pre-fill
    gap_status = (
        gap.status.value if hasattr(gap.status, "value") else gap.status
    )
    if gap_status != GapStatus.PENDING.value:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_GAP_STATUS",
                "message": (
                    f"Gap is in status '{gap_status}', "
                    f"only '{GapStatus.PENDING.value}' gaps can be pre-filled"
                ),
            },
        )

    prefill_service = PreFillService()
    result = prefill_service.create_prefilled_dispute(gap=gap, db=db)
    db.commit()

    return PreFillResponse(
        dispute_id=result.dispute_id,
        instance_id=result.instance_id,
        bureau=result.bureau,
        creditor_name=result.creditor_name,
        cloned_evidence_count=result.cloned_evidence_count,
        source_gap_id=gap.id,
        correlation_id=cid,
    )


# ------------------------------------------------------------------
# PATCH /gaps/{gap_id}/dismiss — Dismiss a gap recommendation
# ------------------------------------------------------------------


@router.patch(
    "/gaps/{gap_id}/dismiss",
    response_model=GapRecommendationResponse,
)
def dismiss_gap(
    gap_id: uuid.UUID,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> GapRecommendationResponse:
    """Dismiss a gap recommendation (user decides not to act on it)."""
    cid = _correlation_id(request)

    set_rls_user(db, user_id)

    service = GapDetectionService()
    gap = service.get_gap_by_id(gap_id, db)

    if gap is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "GAP_NOT_FOUND",
                "message": f"Gap recommendation {gap_id} not found",
            },
        )

    if gap.user_id != user_id:
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "FORBIDDEN",
                "message": "You do not own this gap recommendation",
            },
        )

    gap.status = GapStatus.DISMISSED
    db.commit()
    db.refresh(gap)

    return _gap_to_response(gap, cid)


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


def _gap_to_response(
    gap: GapRecommendation, correlation_id: str
) -> GapRecommendationResponse:
    """Convert a GapRecommendation model to an API response."""
    return GapRecommendationResponse(
        id=gap.id,
        source_instance_id=gap.source_instance_id,
        source_bureau=gap.source_bureau,
        target_bureau=gap.target_bureau,
        creditor_name=gap.creditor_name,
        account_number_suffix=gap.account_number_suffix,
        gap_type=gap.gap_type.value
        if hasattr(gap.gap_type, "value")
        else gap.gap_type,
        match_score=gap.match_score,
        priority_score=gap.priority_score,
        status=gap.status.value
        if hasattr(gap.status, "value")
        else gap.status,
        prefilled_instance_id=gap.prefilled_instance_id,
        metadata=gap.metadata_,
        created_at=gap.created_at,
        correlation_id=correlation_id,
    )
