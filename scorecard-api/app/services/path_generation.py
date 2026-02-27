"""Path generation service — extracts core logic from the paths router.

Callable from both HTTP endpoints and Celery tasks (no FastAPI Depends).
"""

import logging
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.base import generate_uuid
from app.models.path import CreditPath, PathStatus, PathStep, StepStatus
from app.models.score import ComplianceStatus, Score
from app.models.user import User
from app.services.ai.claude_credit import AIGenerationResult, ClaudeCreditService
from app.services.compliance.base import ContentType
from app.services.compliance.validator import CROAComplianceValidator
from app.services.path_service import (
    validate_financial_constraints,
    validate_step_dependencies,
    validate_step_order,
)
from app.utils import enum_val

logger = logging.getLogger(__name__)


@dataclass
class PathGenerationResult:
    paths: list[CreditPath]
    generation_group_id: str


class PathGenerationError(Exception):
    def __init__(self, message: str, error_code: str = "PATH_GENERATION_ERROR"):
        self.message = message
        self.error_code = error_code
        super().__init__(message)


def generate_paths_for_user(
    user_id: str,
    goal_type: str,
    financial_constraints: dict,
    db: Session,
    claude_service: ClaudeCreditService | None = None,
) -> PathGenerationResult:
    """Generate credit improvement paths for a user.

    Raises PathGenerationError instead of HTTPException so it can be
    called from both HTTP endpoints and Celery tasks.
    """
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
        raise PathGenerationError(
            "At least one score is required to generate paths. "
            "Record scores first via POST /api/v1/scores.",
            error_code="NO_SCORES",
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

    # Call Claude
    ai_result: AIGenerationResult | None = None
    try:
        if claude_service is None:
            claude_service = ClaudeCreditService()
        ai_result = claude_service.calculate_paths(
            credit_profile=credit_profile,
            goal_type=goal_type,
            financial_constraints=financial_constraints,
        )
    except Exception as e:
        logger.warning("Claude path generation failed (graceful degradation): %s", e)

    if ai_result is None:
        raise PathGenerationError(
            "AI path generation is temporarily unavailable. Please try again later.",
            error_code="AI_UNAVAILABLE",
        )

    raw_paths = ai_result.data
    per_path_cost = (ai_result.cost_estimate / len(raw_paths)) if ai_result.cost_estimate else None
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
            goal_type=goal_type,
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
            ai_cost_estimate=per_path_cost,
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
                status=StepStatus.LOCKED.value if depends_on_ids else StepStatus.AVAILABLE.value,
                verification_type=raw_step.get("verification_type"),
                compliance_status=step_compliance_status,
            )
            db.add(step)

        created_paths.append(credit_path)

    db.commit()
    for p in created_paths:
        db.refresh(p)

    return PathGenerationResult(
        paths=created_paths,
        generation_group_id=generation_group_id,
    )
