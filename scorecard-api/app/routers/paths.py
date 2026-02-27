"""Credit improvement path API endpoints — /api/v1/paths.

POST /generate — generate 3 paths from profile + goal + constraints
GET / — list user's paths
GET /{path_id} — get path with all steps
GET /{path_id}/steps — list steps for a path
PATCH /{path_id}/steps/{step_id} — update step status
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db, set_rls_user
from app.middleware.auth import get_current_user_id
from app.models.account import Account
from app.models.base import generate_uuid
from app.models.path import (
    CreditPath,
    GoalType,
    PathStatus,
    PathStep,
    StepStatus,
)
from app.models.score import ComplianceStatus, Score
from app.models.user import User
from app.schemas.paths import (
    PathGenerateRequest,
    PathGenerateResponse,
    PathListResponse,
    PathResponse,
    StepListResponse,
    StepResponse,
    StepStatusUpdate,
)
from app.services.ai.claude_credit import ClaudeCreditService
from app.services.compliance.base import ContentType
from app.services.compliance.validator import CROAComplianceValidator
from app.services.path_service import (
    validate_financial_constraints,
    validate_step_dependencies,
    validate_step_order,
)
from app.utils import enum_val

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/paths", tags=["paths"])

_VALID_GOAL_TYPES = {e.value for e in GoalType}

# Valid status transitions for steps
_VALID_TRANSITIONS = {
    "pending": {"in_progress"},
    "in_progress": {"completed", "skipped", "failed"},
}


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
def generate_paths(
    body: PathGenerateRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> PathGenerateResponse:
    """Generate 3 credit improvement paths from the user's profile."""
    set_rls_user(db, user_id)

    # Validate goal_type
    if body.goal_type not in _VALID_GOAL_TYPES:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_GOAL_TYPE",
                "message": f"Invalid goal_type. Must be one of: {sorted(_VALID_GOAL_TYPES)}",
            },
        )

    # Fetch user profile, accounts, scores
    user = db.query(User).filter(User.user_id == user_id).first()
    accounts = db.query(Account).filter(Account.user_id == user_id).all()
    scores = (
        db.query(Score)
        .filter(Score.user_id == user_id)
        .order_by(Score.created_at.desc())
        .all()
    )

    if not scores:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "NO_SCORES",
                "message": "At least one score is required to generate paths. Record scores first via POST /api/v1/scores.",
            },
        )

    # Build credit profile for AI
    credit_profile = {
        "scores": [
            {
                "bureau": s.bureau,
                "scoring_model": enum_val(s.scoring_model),
                "score_value": s.score_value,
            }
            for s in scores
        ],
        "accounts": [
            {
                "id": a.id,
                "creditor_name": a.creditor_name,
                "account_type": enum_val(a.account_type),
                "current_balance": a.current_balance or 0.0,
                "credit_limit": a.credit_limit or 0.0,
                "monthly_payment": a.monthly_payment or 0.0,
                "payment_status": enum_val(a.payment_status) if a.payment_status else "current",
            }
            for a in accounts
        ],
        "available_cash": user.available_cash or 0.0 if user else 0.0,
        "monthly_income": user.monthly_income or 0.0 if user else 0.0,
    }

    financial_constraints = body.financial_constraints.model_dump()

    # Call Claude
    try:
        claude_service = ClaudeCreditService()
        raw_paths = claude_service.calculate_paths(
            credit_profile=credit_profile,
            goal_type=body.goal_type,
            financial_constraints=financial_constraints,
        )
    except Exception as e:
        logger.warning("Claude path generation failed (graceful degradation): %s", e)
        raw_paths = None

    if raw_paths is None:
        raise HTTPException(
            status_code=503,
            detail={
                "error_code": "AI_UNAVAILABLE",
                "message": "AI path generation is temporarily unavailable. Please try again later.",
            },
        )

    generation_group_id = generate_uuid()
    validator = CROAComplianceValidator()
    created_paths = []

    for raw_path in raw_paths:
        # Validate compliance on path text fields
        path_text = f"{raw_path['title']} {raw_path['description']} {raw_path.get('tradeoffs', '')}"
        path_compliance = validator.validate_text(path_text, ContentType.PATH_RECOMMENDATION)
        path_compliance_status = (
            ComplianceStatus.COMPLIANCE_PASSED.value
            if path_compliance.passed
            else ComplianceStatus.COMPLIANCE_FAILED.value
        )

        if not path_compliance.passed:
            logger.warning("Path compliance failed: %s", path_compliance.violations)

        # Validate steps
        raw_steps = raw_path.get("steps", [])

        # Validate step order
        step_order_valid, step_order_err = validate_step_order(raw_steps)
        if not step_order_valid:
            logger.warning("Step order validation failed: %s", step_order_err)

        # Validate DAG
        dag_valid, dag_err = validate_step_dependencies(raw_steps)
        if not dag_valid:
            logger.warning("Step dependency validation failed: %s", dag_err)

        # Validate financial constraints
        fin_valid, fin_err = validate_financial_constraints(raw_steps, financial_constraints)
        if not fin_valid:
            logger.warning("Financial constraint validation failed: %s", fin_err)

        # Persist path
        credit_path = CreditPath(
            user_id=user_id,
            goal_type=body.goal_type,
            strategy=raw_path["strategy"],
            title=raw_path["title"],
            description=raw_path["description"],
            estimated_timeline_days=raw_path["estimated_timeline_days"],
            estimated_score_impact_low=raw_path["estimated_score_impact_low"],
            estimated_score_impact_high=raw_path["estimated_score_impact_high"],
            tradeoffs=raw_path.get("tradeoffs"),
            status=PathStatus.ACTIVE.value,
            financial_constraints=financial_constraints,
            compliance_status=path_compliance_status,
            ai_model_used=claude_service._model,
            ai_cost_estimate=None,
            generation_group_id=generation_group_id,
        )
        db.add(credit_path)
        db.flush()  # Get the path ID for step FK

        # Create step ID mapping (step_order -> step_id) for depends_on translation
        step_id_map: dict[int, str] = {}

        for raw_step in raw_steps:
            step_id = generate_uuid()
            step_id_map[raw_step["step_order"]] = step_id

        for raw_step in raw_steps:
            # Translate depends_on_step_orders to step IDs
            depends_on_orders = raw_step.get("depends_on_step_orders") or []
            depends_on_ids = [step_id_map[o] for o in depends_on_orders if o in step_id_map]

            # Validate step text compliance
            step_text = f"{raw_step['title']} {raw_step['description']}"
            step_compliance = validator.validate_text(step_text, ContentType.PATH_RECOMMENDATION)
            step_compliance_status = (
                ComplianceStatus.COMPLIANCE_PASSED.value
                if step_compliance.passed
                else ComplianceStatus.COMPLIANCE_FAILED.value
            )

            step = PathStep(
                id=step_id_map[raw_step["step_order"]],
                user_id=user_id,
                path_id=credit_path.id,
                step_order=raw_step["step_order"],
                title=raw_step["title"],
                description=raw_step["description"],
                action_type=raw_step["action_type"],
                action_params=raw_step.get("action_params"),
                estimated_duration_days=raw_step["estimated_duration_days"],
                estimated_score_impact_low=raw_step["estimated_score_impact_low"],
                estimated_score_impact_high=raw_step["estimated_score_impact_high"],
                depends_on=depends_on_ids if depends_on_ids else None,
                status=StepStatus.PENDING.value,
                verification_type=raw_step.get("verification_type"),
                compliance_status=step_compliance_status,
            )
            db.add(step)

        created_paths.append(credit_path)

    db.commit()
    for p in created_paths:
        db.refresh(p)

    return PathGenerateResponse(
        paths=[_path_to_response(p) for p in created_paths],
        generation_group_id=generation_group_id,
        total=len(created_paths),
    )


@router.get("", response_model=PathListResponse)
def list_paths(
    request: Request,
    status: str | None = None,
    goal_type: str | None = None,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> PathListResponse:
    """List credit paths for the authenticated user."""
    set_rls_user(db, user_id)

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


@router.get("/{path_id}", response_model=PathResponse)
def get_path(
    path_id: str,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> PathResponse:
    """Get a credit path with all steps."""
    set_rls_user(db, user_id)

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
    db: Session = Depends(get_db),
) -> StepListResponse:
    """List steps for a path."""
    set_rls_user(db, user_id)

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
    db: Session = Depends(get_db),
) -> StepResponse:
    """Update a step's status."""
    set_rls_user(db, user_id)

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
