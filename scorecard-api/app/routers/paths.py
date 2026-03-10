"""Credit improvement path API endpoints — /api/v1/paths.

POST /generate — generate 3 paths from profile + goal + constraints
GET / — list user's paths
GET /recalculations — list recalculation records
GET /recalculations/{id} — get recalculation detail
POST /recalculate — trigger manual recalculation
GET /{path_id} — get path with all steps
GET /{path_id}/steps — list steps for a path
PATCH /{path_id}/steps/{step_id} — update step status (legacy)
POST /{path_id}/steps/{step_id}/start — start a step
POST /{path_id}/steps/{step_id}/complete — complete a step
POST /{path_id}/steps/{step_id}/fail — fail a step
GET /{path_id}/progress — get path progress
POST /{path_id}/steps/{step_id}/contingency — apply contingency
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.dependencies import get_authed_db
from app.middleware.auth import get_current_user_id
from app.middleware.rate_limit import AI_LIMIT, limiter
from app.models.path import (
    CreditPath,
    GoalType,
    PathRecalculation,
    PathStatus,
    PathStep,
    RecalculationStatus,
    StepStatus,
    TriggerType,
)
from app.models.base import generate_uuid
from app.models.audit import ActorType
from app.schemas.paths import (
    ContingencyOption,
    ContingencyRequest,
    PathGenerateRequest,
    PathGenerateResponse,
    PathListResponse,
    PathProgressResponse,
    PathResponse,
    StepCompleteRequest,
    StepFailRequest,
    StepFailResponse,
    StepListResponse,
    StepResponse,
    StepStatusUpdate,
)
from app.schemas.recalculations import (
    ManualRecalculateResponse,
    RecalculationListResponse,
    RecalculationResponse,
)
from app.services.path_generation import (
    PathGenerationError,
    generate_paths_for_user,
)
from app.services.recalculation import check_recalculation_cap, get_user_active_path
from app.services.step_workflow import StepWorkflowError, StepWorkflowService
from app.utils import enum_val

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/paths", tags=["paths"])

_VALID_GOAL_TYPES = {e.value for e in GoalType}

# Valid status transitions for steps (legacy PATCH endpoint)
_VALID_TRANSITIONS = {
    "pending": {"in_progress"},
    "available": {"in_progress"},
    "in_progress": {"completed", "skipped", "failed"},
}


def _get_step_workflow_service() -> StepWorkflowService:
    return StepWorkflowService()


def _get_step_or_404(
    path_id: str, step_id: str, user_id: str, db: Session
) -> PathStep:
    """Helper: fetch step or raise 404."""
    step = (
        db.query(PathStep)
        .filter(
            PathStep.id == step_id,
            PathStep.path_id == path_id,
            PathStep.user_id == user_id,
        )
        .first()
    )
    if not step:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "STEP_NOT_FOUND",
                "message": f"Step {step_id} not found in path {path_id}",
            },
        )
    return step


def _step_to_response(s: PathStep) -> StepResponse:
    return StepResponse(
        id=s.id,
        path_id=s.path_id,
        step_order=s.step_order,
        title=s.title,
        description=s.description,
        action_type=enum_val(s.action_type),
        action_params=s.action_params,
        estimated_duration_days=s.estimated_duration_days,
        estimated_score_impact_low=s.estimated_score_impact_low,
        estimated_score_impact_high=s.estimated_score_impact_high,
        depends_on=s.depends_on,
        status=enum_val(s.status),
        verification_type=enum_val(s.verification_type) if s.verification_type else None,
        verification_notes=s.verification_notes,
        completed_at=s.completed_at,
        compliance_status=enum_val(s.compliance_status),
        created_at=s.created_at,
    )


def _path_to_response(p: CreditPath) -> PathResponse:
    return PathResponse(
        id=p.id,
        user_id=p.user_id,
        goal_type=enum_val(p.goal_type),
        strategy=enum_val(p.strategy),
        title=p.title,
        description=p.description,
        estimated_timeline_days=p.estimated_timeline_days,
        estimated_score_impact_low=p.estimated_score_impact_low,
        estimated_score_impact_high=p.estimated_score_impact_high,
        tradeoffs=p.tradeoffs,
        status=enum_val(p.status),
        financial_constraints=p.financial_constraints,
        compliance_status=enum_val(p.compliance_status),
        ai_model_used=p.ai_model_used,
        ai_cost_estimate=p.ai_cost_estimate,
        generation_group_id=p.generation_group_id,
        steps=[_step_to_response(s) for s in p.steps],
        created_at=p.created_at,
    )


@router.post("/generate", response_model=PathGenerateResponse, status_code=201)
@limiter.limit(AI_LIMIT)
def generate_paths(
    body: PathGenerateRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> PathGenerateResponse:
    """Generate 3 credit improvement paths from the user's profile."""

    # Validate goal_type
    if body.goal_type not in _VALID_GOAL_TYPES:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_GOAL_TYPE",
                "message": f"Invalid goal_type. Must be one of: {sorted(_VALID_GOAL_TYPES)}",
            },
        )

    financial_constraints = body.financial_constraints.model_dump()

    try:
        result = generate_paths_for_user(
            user_id=user_id,
            goal_type=body.goal_type,
            financial_constraints=financial_constraints,
            db=db,
        )
    except PathGenerationError as exc:
        status_map = {
            "NO_SCORES": 422,
            "AI_UNAVAILABLE": 503,
        }
        raise HTTPException(
            status_code=status_map.get(exc.error_code, 500),
            detail={
                "error_code": exc.error_code,
                "message": exc.message,
            },
        )

    return PathGenerateResponse(
        paths=[_path_to_response(p) for p in result.paths],
        generation_group_id=result.generation_group_id,
        total=len(result.paths),
    )


@router.get("", response_model=PathListResponse)
def list_paths(
    request: Request,
    status: str | None = None,
    goal_type: str | None = None,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> PathListResponse:
    """List credit paths for the authenticated user."""

    query = db.query(CreditPath).filter(CreditPath.user_id == user_id)

    if status:
        query = query.filter(CreditPath.status == status)
    if goal_type:
        query = query.filter(CreditPath.goal_type == goal_type)

    paths = query.order_by(CreditPath.created_at.desc()).all()

    return PathListResponse(
        paths=[_path_to_response(p) for p in paths],
        total=len(paths),
    )


# ------------------------------------------------------------------
# Recalculation endpoints — MUST be before /{path_id} to avoid
# "recalculations" matching as a path_id
# ------------------------------------------------------------------


def _recalculation_to_response(r: PathRecalculation) -> RecalculationResponse:
    return RecalculationResponse(
        id=r.id,
        user_id=r.user_id,
        trigger_type=enum_val(r.trigger_type),
        trigger_data=r.trigger_data,
        old_path_id=r.old_path_id,
        new_path_id=r.new_path_id,
        diff_summary=r.diff_summary,
        status=enum_val(r.status),
        error_message=r.error_message,
        created_at=r.created_at,
    )


@router.get("/recalculations", response_model=RecalculationListResponse)
def list_recalculations(
    request: Request,
    trigger_type: str | None = None,
    status: str | None = None,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> RecalculationListResponse:
    """List recalculation records for the authenticated user."""
    query = db.query(PathRecalculation).filter(
        PathRecalculation.user_id == user_id
    )

    if trigger_type:
        query = query.filter(PathRecalculation.trigger_type == trigger_type)
    if status:
        query = query.filter(PathRecalculation.status == status)

    recalculations = query.order_by(PathRecalculation.created_at.desc()).all()

    return RecalculationListResponse(
        recalculations=[_recalculation_to_response(r) for r in recalculations],
        total=len(recalculations),
    )


@router.get("/recalculations/{recalculation_id}", response_model=RecalculationResponse)
def get_recalculation(
    recalculation_id: str,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> RecalculationResponse:
    """Get a recalculation record by ID."""
    recalc = (
        db.query(PathRecalculation)
        .filter(
            PathRecalculation.id == recalculation_id,
            PathRecalculation.user_id == user_id,
        )
        .first()
    )
    if not recalc:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "RECALCULATION_NOT_FOUND",
                "message": f"Recalculation {recalculation_id} not found",
            },
        )
    return _recalculation_to_response(recalc)


@router.post("/recalculate", response_model=ManualRecalculateResponse, status_code=202)
def manual_recalculate(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> ManualRecalculateResponse:
    """Manually trigger a path recalculation."""
    from app.tasks.path_recalculation import recalculate_path_task

    # Validate active path exists
    active_path = get_user_active_path(user_id, db)
    if not active_path:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "NO_ACTIVE_PATH",
                "message": "No active path found. Generate a path first.",
            },
        )

    # Check 24hr cap
    if check_recalculation_cap(user_id, db):
        raise HTTPException(
            status_code=429,
            detail={
                "error_code": "RECALCULATION_CAP_EXCEEDED",
                "message": "Recalculation is limited to once per 24 hours.",
            },
        )

    # Create the record synchronously
    recalc = PathRecalculation(
        id=generate_uuid(),
        user_id=user_id,
        trigger_type=TriggerType.MANUAL.value,
        status=RecalculationStatus.PENDING.value,
    )
    db.add(recalc)
    db.commit()

    # Dispatch Celery task
    recalculate_path_task.delay(
        user_id=user_id,
        trigger_type="manual",
        recalculation_id=recalc.id,
    )

    return ManualRecalculateResponse(
        recalculation_id=recalc.id,
        status="pending",
        message="Recalculation has been queued.",
    )


@router.get("/{path_id}", response_model=PathResponse)
def get_path(
    path_id: str,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> PathResponse:
    """Get a credit path with all steps."""

    path = (
        db.query(CreditPath)
        .filter(CreditPath.id == path_id, CreditPath.user_id == user_id)
        .first()
    )
    if not path:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "PATH_NOT_FOUND",
                "message": f"Path {path_id} not found",
            },
        )

    return _path_to_response(path)


@router.get("/{path_id}/steps", response_model=StepListResponse)
def list_steps(
    path_id: str,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> StepListResponse:
    """List steps for a path."""

    # Verify path exists and belongs to user
    path = (
        db.query(CreditPath)
        .filter(CreditPath.id == path_id, CreditPath.user_id == user_id)
        .first()
    )
    if not path:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "PATH_NOT_FOUND",
                "message": f"Path {path_id} not found",
            },
        )

    steps = (
        db.query(PathStep)
        .filter(PathStep.path_id == path_id, PathStep.user_id == user_id)
        .order_by(PathStep.step_order)
        .all()
    )

    return StepListResponse(
        steps=[_step_to_response(s) for s in steps],
        total=len(steps),
    )


@router.patch("/{path_id}/steps/{step_id}", response_model=StepResponse)
def update_step_status(
    path_id: str,
    step_id: str,
    body: StepStatusUpdate,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> StepResponse:
    """Update a step's status."""

    step = (
        db.query(PathStep)
        .filter(
            PathStep.id == step_id,
            PathStep.path_id == path_id,
            PathStep.user_id == user_id,
        )
        .first()
    )
    if not step:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "STEP_NOT_FOUND",
                "message": f"Step {step_id} not found in path {path_id}",
            },
        )

    current_status = enum_val(step.status)
    new_status = body.status

    # Validate status transition
    allowed = _VALID_TRANSITIONS.get(current_status, set())
    if new_status not in allowed:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_STATUS_TRANSITION",
                "message": f"Cannot transition from '{current_status}' to '{new_status}'. Allowed: {sorted(allowed)}",
            },
        )

    # Check dependency completion before allowing in_progress
    if new_status == "in_progress" and step.depends_on:
        deps = (
            db.query(PathStep)
            .filter(PathStep.id.in_(step.depends_on), PathStep.user_id == user_id)
            .all()
        )
        incomplete = [
            d.id for d in deps
            if enum_val(d.status) not in ("completed", "skipped")
        ]
        if incomplete:
            raise HTTPException(
                status_code=422,
                detail={
                    "error_code": "DEPENDENCIES_INCOMPLETE",
                    "message": "Cannot start step — dependent steps are not yet completed.",
                    "incomplete_dependencies": incomplete,
                },
            )

    step.status = new_status
    if body.verification_notes is not None:
        step.verification_notes = body.verification_notes
    if new_status == "completed":
        step.completed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(step)

    return _step_to_response(step)


# ------------------------------------------------------------------
# POST /{path_id}/steps/{step_id}/start — Start a step
# ------------------------------------------------------------------


@router.post("/{path_id}/steps/{step_id}/start", response_model=StepResponse)
def start_step(
    path_id: str,
    step_id: str,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
    service: StepWorkflowService = Depends(_get_step_workflow_service),
) -> StepResponse:
    """Start a step (available -> in_progress)."""
    step = _get_step_or_404(path_id, step_id, user_id, db)

    try:
        service.apply_transition(
            step=step,
            trigger="start",
            actor_type=ActorType.USER,
            actor_id=user_id,
            db=db,
        )
    except StepWorkflowError as exc:
        raise HTTPException(
            status_code=422,
            detail={"error_code": exc.error_code, "message": exc.message},
        )

    db.commit()
    db.refresh(step)
    return _step_to_response(step)


# ------------------------------------------------------------------
# POST /{path_id}/steps/{step_id}/complete — Complete a step
# ------------------------------------------------------------------


@router.post("/{path_id}/steps/{step_id}/complete", response_model=StepResponse)
def complete_step(
    path_id: str,
    step_id: str,
    request: Request,
    body: StepCompleteRequest | None = None,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
    service: StepWorkflowService = Depends(_get_step_workflow_service),
) -> StepResponse:
    """Complete a step (in_progress -> completed)."""
    step = _get_step_or_404(path_id, step_id, user_id, db)

    metadata = {}
    if body and body.verification_notes:
        step.verification_notes = body.verification_notes
        metadata["verification_notes"] = body.verification_notes

    try:
        service.apply_transition(
            step=step,
            trigger="complete",
            actor_type=ActorType.USER,
            actor_id=user_id,
            db=db,
            metadata=metadata,
        )
    except StepWorkflowError as exc:
        raise HTTPException(
            status_code=422,
            detail={"error_code": exc.error_code, "message": exc.message},
        )

    db.commit()
    db.refresh(step)
    return _step_to_response(step)


# ------------------------------------------------------------------
# POST /{path_id}/steps/{step_id}/fail — Fail a step
# ------------------------------------------------------------------


@router.post("/{path_id}/steps/{step_id}/fail", response_model=StepFailResponse)
def fail_step(
    path_id: str,
    step_id: str,
    request: Request,
    body: StepFailRequest | None = None,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
    service: StepWorkflowService = Depends(_get_step_workflow_service),
) -> StepFailResponse:
    """Fail a step (in_progress -> failed). Returns contingency options if available."""
    step = _get_step_or_404(path_id, step_id, user_id, db)

    metadata = {}
    if body and body.reason:
        metadata["reason"] = body.reason

    try:
        service.apply_transition(
            step=step,
            trigger="fail",
            actor_type=ActorType.USER,
            actor_id=user_id,
            db=db,
            metadata=metadata,
        )
    except StepWorkflowError as exc:
        raise HTTPException(
            status_code=422,
            detail={"error_code": exc.error_code, "message": exc.message},
        )

    db.commit()
    db.refresh(step)

    # Extract contingency options
    raw_contingencies = service.get_contingency_options(step)
    contingencies = None
    if raw_contingencies:
        contingencies = [
            ContingencyOption(
                id=c.get("id", ""),
                title=c.get("title", ""),
                description=c.get("description"),
            )
            for c in raw_contingencies
        ]

    return StepFailResponse(
        step=_step_to_response(step),
        contingencies=contingencies,
    )


# ------------------------------------------------------------------
# GET /{path_id}/progress — Path progress
# ------------------------------------------------------------------


@router.get("/{path_id}/progress", response_model=PathProgressResponse)
def get_path_progress(
    path_id: str,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
    service: StepWorkflowService = Depends(_get_step_workflow_service),
) -> PathProgressResponse:
    """Get progress statistics for a path."""
    # Verify path exists and belongs to user
    path = (
        db.query(CreditPath)
        .filter(CreditPath.id == path_id, CreditPath.user_id == user_id)
        .first()
    )
    if not path:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "PATH_NOT_FOUND",
                "message": f"Path {path_id} not found",
            },
        )

    progress = service.get_path_progress(path_id, user_id, db)
    return PathProgressResponse(**progress)


# ------------------------------------------------------------------
# POST /{path_id}/steps/{step_id}/contingency — Apply contingency
# ------------------------------------------------------------------


@router.post("/{path_id}/steps/{step_id}/contingency", response_model=StepListResponse)
def apply_contingency(
    path_id: str,
    step_id: str,
    body: ContingencyRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
    service: StepWorkflowService = Depends(_get_step_workflow_service),
) -> StepListResponse:
    """Apply a contingency option to a failed step."""
    step = _get_step_or_404(path_id, step_id, user_id, db)

    if enum_val(step.status) != StepStatus.FAILED.value:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "STEP_NOT_FAILED",
                "message": "Contingency can only be applied to failed steps",
            },
        )

    try:
        updated_steps = service.apply_contingency(
            step=step,
            contingency_id=body.contingency_id,
            user_id=user_id,
            db=db,
        )
    except StepWorkflowError as exc:
        raise HTTPException(
            status_code=422,
            detail={"error_code": exc.error_code, "message": exc.message},
        )

    db.commit()
    for s in updated_steps:
        db.refresh(s)

    return StepListResponse(
        steps=[_step_to_response(s) for s in updated_steps],
        total=len(updated_steps),
    )
