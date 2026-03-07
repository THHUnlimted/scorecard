"""Outcome tracking endpoints — report and view product application outcomes.

All endpoints use get_authed_db() (product_outcomes has RLS).
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.dependencies import get_authed_db
from app.middleware.auth import get_current_user_id
from app.models.base import generate_uuid
from app.models.diagnostic import DiagnosticResult
from app.models.outcome import OutcomeStatus, ProductOutcome
from app.models.product import Product
from app.schemas.outcomes import (
    OutcomeCreateRequest,
    OutcomeListResponse,
    OutcomeResponse,
    OutcomeUpdateRequest,
)

router = APIRouter(prefix="/api/v1/outcomes", tags=["outcomes"])


def _outcome_to_response(o: ProductOutcome) -> OutcomeResponse:
    return OutcomeResponse(
        id=o.id,
        user_id=o.user_id,
        product_id=o.product_id,
        outcome=o.outcome,
        reported_at=o.reported_at,
        credit_line_amount=o.credit_line_amount,
        denial_reason=o.denial_reason,
        diagnostic_snapshot_id=o.diagnostic_snapshot_id,
        created_at=o.created_at,
        updated_at=o.updated_at,
    )


@router.post("", response_model=OutcomeResponse, status_code=201)
def create_outcome(
    payload: OutcomeCreateRequest,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
):
    """Report a product application outcome."""
    # Validate product exists (products table has no RLS)
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "PRODUCT_NOT_FOUND",
                "message": f"Product {payload.product_id} not found",
            },
        )

    # Validate outcome value
    valid_outcomes = {s.value for s in OutcomeStatus}
    if payload.outcome not in valid_outcomes:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_OUTCOME",
                "message": f"outcome must be one of: {', '.join(sorted(valid_outcomes))}",
            },
        )

    # Auto-capture latest diagnostic snapshot
    latest_diag = (
        db.query(DiagnosticResult)
        .filter(DiagnosticResult.user_id == user_id)
        .order_by(desc(DiagnosticResult.generated_at))
        .first()
    )

    now = datetime.now(timezone.utc)
    outcome = ProductOutcome(
        id=generate_uuid(),
        user_id=user_id,
        product_id=payload.product_id,
        outcome=payload.outcome,
        reported_at=now,
        credit_line_amount=payload.credit_line_amount,
        denial_reason=payload.denial_reason,
        diagnostic_snapshot_id=latest_diag.id if latest_diag else None,
    )
    db.add(outcome)
    db.commit()
    db.refresh(outcome)

    return _outcome_to_response(outcome)


@router.get("", response_model=OutcomeListResponse)
def list_outcomes(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
):
    """List outcomes for the authenticated user."""
    query = db.query(ProductOutcome).filter(ProductOutcome.user_id == user_id)
    total = query.count()
    outcomes = (
        query.order_by(desc(ProductOutcome.created_at))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return OutcomeListResponse(
        items=[_outcome_to_response(o) for o in outcomes],
        total=total,
    )


@router.get("/{outcome_id}", response_model=OutcomeResponse)
def get_outcome(
    outcome_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
):
    """Get a single outcome by ID."""
    outcome = (
        db.query(ProductOutcome)
        .filter(
            ProductOutcome.id == outcome_id,
            ProductOutcome.user_id == user_id,
        )
        .first()
    )
    if not outcome:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "OUTCOME_NOT_FOUND",
                "message": "Outcome not found",
            },
        )
    return _outcome_to_response(outcome)


@router.patch("/{outcome_id}", response_model=OutcomeResponse)
def update_outcome(
    outcome_id: str,
    payload: OutcomeUpdateRequest,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
):
    """Update an outcome (only if current status is pending)."""
    outcome = (
        db.query(ProductOutcome)
        .filter(
            ProductOutcome.id == outcome_id,
            ProductOutcome.user_id == user_id,
        )
        .first()
    )
    if not outcome:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "OUTCOME_NOT_FOUND",
                "message": "Outcome not found",
            },
        )

    if outcome.outcome != OutcomeStatus.PENDING.value:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "OUTCOME_NOT_PENDING",
                "message": f"Cannot update outcome with status '{outcome.outcome}'; only 'pending' outcomes can be updated",
            },
        )

    # Validate outcome value if provided
    if payload.outcome is not None:
        valid_outcomes = {s.value for s in OutcomeStatus}
        if payload.outcome not in valid_outcomes:
            raise HTTPException(
                status_code=422,
                detail={
                    "error_code": "INVALID_OUTCOME",
                    "message": f"outcome must be one of: {', '.join(sorted(valid_outcomes))}",
                },
            )

    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(outcome, key, value)

    db.commit()
    db.refresh(outcome)

    return _outcome_to_response(outcome)
