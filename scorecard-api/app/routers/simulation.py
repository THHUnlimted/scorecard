"""Score simulation API endpoints — /api/v1/simulation.

POST /estimate — run a score simulation
GET /history — get simulation history
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.dependencies import get_authed_db
from app.middleware.auth import get_current_user_id
from app.middleware.rate_limit import AI_LIMIT, limiter
from app.models.account import Account
from app.models.score import (
    ComplianceStatus,
    Score,
    ScoreSimulation,
    SimulationActionType,
)
from app.models.user import User
from app.schemas.simulation import (
    ScoreRange,
    SimulationHistoryResponse,
    SimulationRequest,
    SimulationResult,
)
from app.services.ai.claude_credit import AIGenerationResult, ClaudeCreditService
from app.services.compliance.base import ContentType
from app.services.compliance.validator import CROAComplianceValidator
from app.services.score_simulation import (
    AccountSnapshot,
    CreditProfile,
    ScoreSimulationEngine,
    ScoreSnapshot,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/simulation", tags=["simulation"])

# Standard disclaimer — not AI-generated, always included
SIMULATION_DISCLAIMER = (
    "This is an estimated projection based on general credit scoring principles. "
    "Actual score changes may vary. These estimates are not a guarantee of any "
    "specific outcome. Credit scores are determined by the credit bureaus using "
    "proprietary models, and many factors can influence your score. This tool is "
    "for educational purposes only and should not be considered financial advice."
)

_VALID_ACTION_TYPES = {e.value for e in SimulationActionType}


def _build_credit_profile(
    user: User | None,
    accounts: list[Account],
    scores: list[Score],
) -> CreditProfile:
    """Assemble a CreditProfile from DB models."""
    account_snapshots = []
    for a in accounts:
        account_snapshots.append(
            AccountSnapshot(
                id=a.id,
                account_type=a.account_type.value if hasattr(a.account_type, "value") else a.account_type,
                current_balance=a.current_balance or 0.0,
                credit_limit=a.credit_limit or 0.0,
                monthly_payment=a.monthly_payment or 0.0,
                payment_status=a.payment_status.value if hasattr(a.payment_status, "value") else (a.payment_status or "current"),
                date_opened=a.date_opened,
                date_closed=a.date_closed,
                late_payments_30=a.late_payments_30,
                late_payments_60=a.late_payments_60,
                late_payments_90=a.late_payments_90,
                is_authorized_user=a.is_authorized_user,
            )
        )

    score_snapshots = []
    for s in scores:
        score_snapshots.append(
            ScoreSnapshot(
                bureau=s.bureau,
                scoring_model=s.scoring_model.value if hasattr(s.scoring_model, "value") else s.scoring_model,
                score_value=s.score_value,
            )
        )

    return CreditProfile(
        accounts=account_snapshots,
        scores=score_snapshots,
        available_cash=user.available_cash or 0.0 if user else 0.0,
        monthly_income=user.monthly_income or 0.0 if user else 0.0,
    )


@router.post("/estimate", response_model=SimulationResult, status_code=200)
@limiter.limit(AI_LIMIT)
def run_simulation(
    body: SimulationRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> SimulationResult:
    """Run a score simulation for the given action.

    1. Assemble CreditProfile from DB
    2. Run simulation engine (pure computation)
    3. Call Claude for explanation (graceful degradation)
    4. Validate compliance
    5. Persist result
    6. Return (or 422 if compliance fails)
    """

    if body.action_type not in _VALID_ACTION_TYPES:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_ACTION_TYPE",
                "message": f"Invalid action_type. Must be one of: {sorted(_VALID_ACTION_TYPES)}",
            },
        )

    # 1. Assemble profile
    user = db.query(User).filter(User.user_id == user_id).first()
    accounts = (
        db.query(Account)
        .filter(Account.user_id == user_id)
        .all()
    )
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
                "message": "At least one score is required to run a simulation. Record scores first via POST /api/v1/scores.",
            },
        )

    profile = _build_credit_profile(user, accounts, scores)

    # 2. Run simulation engine
    engine = ScoreSimulationEngine()
    output = engine.simulate(profile, body.action_type, body.action_params)

    # 3. Claude explanation (graceful degradation)
    explanation_text = None
    ai_cost_estimate = None
    try:
        claude_service = ClaudeCreditService()
        explain_result: AIGenerationResult | None = claude_service.explain_simulation(
            action_type=body.action_type,
            action_params=body.action_params,
            score_ranges=[
                {
                    "scoring_model": sr.scoring_model,
                    "current_score": sr.current_score,
                    "estimated_low": sr.estimated_low,
                    "estimated_high": sr.estimated_high,
                }
                for sr in output.score_ranges
            ],
            factors=output.factors,
            confidence=output.confidence,
        )
        if explain_result is not None:
            explanation_text = explain_result.data
            ai_cost_estimate = explain_result.cost_estimate
    except Exception as e:
        logger.warning("Claude explanation failed (graceful degradation): %s", e)

    # 4. Compliance validation
    compliance_status = ComplianceStatus.COMPLIANCE_PASSED.value
    if explanation_text:
        validator = CROAComplianceValidator()
        result = validator.validate_text(explanation_text, ContentType.SIMULATION_LANGUAGE)
        if not result.passed:
            compliance_status = ComplianceStatus.COMPLIANCE_FAILED.value
            logger.warning(
                "Simulation explanation failed compliance: %s",
                result.violations,
            )

    # 5. Persist simulation record
    sim_record = ScoreSimulation(
        user_id=user_id,
        action_type=body.action_type,
        action_params=body.action_params,
        results={
            "score_ranges": [
                {
                    "scoring_model": sr.scoring_model,
                    "current_score": sr.current_score,
                    "estimated_low": sr.estimated_low,
                    "estimated_high": sr.estimated_high,
                    "change_low": sr.change_low,
                    "change_high": sr.change_high,
                }
                for sr in output.score_ranges
            ],
        },
        explanation_text=explanation_text,
        disclaimer_text=SIMULATION_DISCLAIMER,
        compliance_status=compliance_status,
        confidence_level=output.confidence,
        factors={"factors": output.factors},
        ai_cost_estimate=ai_cost_estimate,
    )
    db.add(sim_record)
    db.commit()
    db.refresh(sim_record)

    # 6. Compliance gating — failed compliance = 422, record stored for audit
    if compliance_status == ComplianceStatus.COMPLIANCE_FAILED.value:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "COMPLIANCE_FAILED",
                "message": "Simulation explanation did not pass compliance validation. Results stored for audit.",
                "simulation_id": sim_record.id,
            },
        )

    return SimulationResult(
        simulation_id=sim_record.id,
        action_type=body.action_type,
        action_params=body.action_params,
        score_ranges=[
            ScoreRange(
                scoring_model=sr.scoring_model,
                current_score=sr.current_score,
                estimated_low=sr.estimated_low,
                estimated_high=sr.estimated_high,
                change_low=sr.change_low,
                change_high=sr.change_high,
            )
            for sr in output.score_ranges
        ],
        explanation_text=explanation_text if compliance_status == ComplianceStatus.COMPLIANCE_PASSED.value else None,
        disclaimer_text=SIMULATION_DISCLAIMER,
        compliance_status=compliance_status,
        confidence_level=output.confidence,
        factors=output.factors,
        created_at=sim_record.created_at,
    )


@router.get("/history", response_model=SimulationHistoryResponse)
def get_simulation_history(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> SimulationHistoryResponse:
    """Get simulation history for the authenticated user."""

    sims = (
        db.query(ScoreSimulation)
        .filter(ScoreSimulation.user_id == user_id)
        .order_by(ScoreSimulation.created_at.desc())
        .all()
    )

    results = []
    for sim in sims:
        score_ranges = []
        if sim.results and "score_ranges" in sim.results:
            for sr in sim.results["score_ranges"]:
                score_ranges.append(
                    ScoreRange(
                        scoring_model=sr["scoring_model"],
                        current_score=sr["current_score"],
                        estimated_low=sr["estimated_low"],
                        estimated_high=sr["estimated_high"],
                        change_low=sr.get("change_low", 0),
                        change_high=sr.get("change_high", 0),
                    )
                )

        factors_list = []
        if sim.factors and "factors" in sim.factors:
            factors_list = sim.factors["factors"]

        results.append(
            SimulationResult(
                simulation_id=sim.id,
                action_type=sim.action_type.value if hasattr(sim.action_type, "value") else sim.action_type,
                action_params=sim.action_params or {},
                score_ranges=score_ranges,
                explanation_text=sim.explanation_text,
                disclaimer_text=sim.disclaimer_text,
                compliance_status=sim.compliance_status.value if hasattr(sim.compliance_status, "value") else sim.compliance_status,
                confidence_level=sim.confidence_level.value if hasattr(sim.confidence_level, "value") else (sim.confidence_level or "medium"),
                factors=factors_list,
                created_at=sim.created_at,
            )
        )

    return SimulationHistoryResponse(
        simulations=results,
        total=len(results),
    )
