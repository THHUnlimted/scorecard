"""Dispute workflow API endpoints — /api/v1/disputes.

Exposes dispute workflow state, allowed transitions, transition history,
and the ability to advance disputes through the state machine.

All error paths use ``raise HTTPException(...)`` with structured dict
details — consistent with the global error handler pattern.
Every endpoint uses verified JWT user_id for ownership and RLS.
"""

import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.dependencies import get_authed_db
from app.middleware.auth import get_current_user_id
from app.models.audit import ActorType
from app.models.dispute import Dispute, DisputeInstance
from app.schemas.workflow import (
    DisputeInstanceResponse,
    DisputeListItem,
    DisputeListResponse,
    TransitionHistoryResponse,
    TransitionRequest,
    TransitionResponse,
)
from app.services.workflow import DisputeWorkflowService, WorkflowError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["workflow"])


def _get_workflow_service() -> DisputeWorkflowService:
    return DisputeWorkflowService()


def _correlation_id(request: Request) -> str:
    return getattr(request.state, "correlation_id", "unknown")


# ------------------------------------------------------------------
# GET /disputes — List all dispute instances for a user
# ------------------------------------------------------------------


@router.get(
    "/disputes",
    response_model=DisputeListResponse,
)
def list_disputes(
    request: Request,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> DisputeListResponse:
    """List all dispute instances for a user (paginated).

    Returns summary information for each instance including current state,
    creditor name, and response due dates.  RLS enforced via set_rls_user().
    """
    cid = _correlation_id(request)

    base_query = (
        db.query(DisputeInstance)
        .join(Dispute, DisputeInstance.dispute_id == Dispute.id)
        .filter(DisputeInstance.user_id == user_id)
    )

    total = base_query.with_entities(func.count(DisputeInstance.id)).scalar()

    offset = (page - 1) * per_page
    instances = (
        base_query
        .order_by(DisputeInstance.created_at.desc())
        .offset(offset)
        .limit(per_page)
        .all()
    )

    items = []
    for inst in instances:
        items.append(
            DisputeListItem(
                instance_id=inst.id,
                dispute_id=inst.dispute_id,
                bureau=inst.bureau.value
                if hasattr(inst.bureau, "value")
                else inst.bureau,
                current_state=inst.current_state.value
                if hasattr(inst.current_state, "value")
                else inst.current_state,
                creditor_name=inst.creditor_name,
                error_type=inst.dispute.error_type,
                response_due_at=inst.response_due_at,
                created_at=inst.created_at,
            )
        )

    return DisputeListResponse(
        disputes=items,
        total=total,
        page=page,
        per_page=per_page,
        correlation_id=cid,
    )


# ------------------------------------------------------------------
# GET /disputes/{instance_id}/state — Current workflow state
# ------------------------------------------------------------------


@router.get(
    "/disputes/{instance_id}/state",
    response_model=DisputeInstanceResponse,
)
def get_dispute_state(
    instance_id: uuid.UUID,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
    service: DisputeWorkflowService = Depends(_get_workflow_service),
) -> DisputeInstanceResponse:
    """Get the current workflow state and allowed transitions for a dispute instance."""
    cid = _correlation_id(request)


    instance = service.get_instance(instance_id, db)
    if instance is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "INSTANCE_NOT_FOUND",
                "message": f"Dispute instance {instance_id} not found",
            },
        )

    current_state = (
        instance.current_state.value
        if hasattr(instance.current_state, "value")
        else instance.current_state
    )

    allowed_triggers = service.get_allowed_triggers(current_state)

    return DisputeInstanceResponse(
        instance_id=instance.id,
        dispute_id=instance.dispute_id,
        bureau=instance.bureau.value
        if hasattr(instance.bureau, "value")
        else instance.bureau,
        current_state=current_state,
        allowed_triggers=allowed_triggers,
        response_due_at=instance.response_due_at,
        correlation_id=cid,
    )


# ------------------------------------------------------------------
# POST /disputes/{instance_id}/transition — Apply a transition
# ------------------------------------------------------------------


@router.post(
    "/disputes/{instance_id}/transition",
    response_model=TransitionResponse,
    status_code=200,
)
def apply_transition(
    instance_id: uuid.UUID,
    body: TransitionRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
    service: DisputeWorkflowService = Depends(_get_workflow_service),
) -> TransitionResponse:
    """Apply a state transition to a dispute instance.

    The requesting user must own the dispute. Invalid transitions are
    rejected with a structured error. actor_id comes from verified JWT.
    """
    cid = body.correlation_id or _correlation_id(request)


    instance = service.get_instance(instance_id, db)
    if instance is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "INSTANCE_NOT_FOUND",
                "message": f"Dispute instance {instance_id} not found",
            },
        )

    # Verify the requesting user owns this dispute (user_id from JWT)
    if instance.user_id != user_id:
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "FORBIDDEN",
                "message": "You do not own this dispute instance",
            },
        )

    try:
        transition = service.apply_transition(
            instance=instance,
            trigger=body.trigger,
            actor_type=ActorType(body.actor_type),
            actor_id=user_id,  # actor_id from verified JWT, not request body
            db=db,
            metadata=body.metadata,
        )
    except WorkflowError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": exc.error_code,
                "message": exc.message,
            },
        )

    current_state = (
        instance.current_state.value
        if hasattr(instance.current_state, "value")
        else instance.current_state
    )

    return TransitionResponse(
        instance_id=instance.id,
        from_state=transition.from_state,
        to_state=transition.to_state,
        trigger=transition.trigger,
        current_state=current_state,
        allowed_triggers=service.get_allowed_triggers(current_state),
        response_due_at=instance.response_due_at,
        transition_id=transition.id,
        correlation_id=cid,
    )


# ------------------------------------------------------------------
# GET /disputes/{instance_id}/history — Transition history
# ------------------------------------------------------------------


@router.get(
    "/disputes/{instance_id}/history",
    response_model=TransitionHistoryResponse,
)
def get_transition_history(
    instance_id: uuid.UUID,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
    service: DisputeWorkflowService = Depends(_get_workflow_service),
) -> TransitionHistoryResponse:
    """Get the full append-only transition history for a dispute instance."""
    cid = _correlation_id(request)


    instance = service.get_instance(instance_id, db)
    if instance is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "INSTANCE_NOT_FOUND",
                "message": f"Dispute instance {instance_id} not found",
            },
        )

    transitions = service.get_transition_history(instance_id, db)

    return TransitionHistoryResponse(
        instance_id=instance_id,
        transitions=[
            {
                "id": str(t.id),
                "from_state": t.from_state,
                "to_state": t.to_state,
                "trigger": t.trigger,
                "actor_type": t.actor_type.value
                if hasattr(t.actor_type, "value")
                else t.actor_type,
                "actor_id": t.actor_id,
                "metadata": t.metadata_,
                "created_at": t.created_at.isoformat()
                if t.created_at
                else None,
            }
            for t in transitions
        ],
        correlation_id=cid,
    )
