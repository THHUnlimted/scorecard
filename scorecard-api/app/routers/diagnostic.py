"""Diagnostic endpoints — 5-factor FICO breakdown.

All endpoints use get_authed_db() (diagnostic_results has RLS).
"""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.dependencies import get_authed_db
from app.middleware.auth import get_current_user_id
from app.middleware.rate_limit import AI_LIMIT, limiter
from app.models.account import Account
from app.models.diagnostic import DiagnosticResult
from app.models.score import Score
from app.schemas.diagnostic import (
    DiagnosticHistoryResponse,
    DiagnosticReportResponse,
    DiagnosticRefreshResponse,
    FactorAssessmentResponse,
    SpecificItemResponse,
)
from app.services.credit_diagnostic import (
    ComplianceError,
    generate_diagnostic,
    get_cached_or_generate,
    StalenessTrigger,
)

router = APIRouter(prefix="/api/v1/diagnostic", tags=["diagnostic"])


def _report_to_response(report) -> DiagnosticReportResponse:
    """Convert a DiagnosticReport dataclass to Pydantic response."""
    factors = []
    for f in report.factors:
        items = [
            SpecificItemResponse(
                account_id=item.account_id,
                creditor_name=item.creditor_name,
                description=item.description,
                impact_estimate_low=item.impact_estimate_low,
                impact_estimate_high=item.impact_estimate_high,
                recommended_action=item.recommended_action,
            )
            for item in f.specific_items
        ]
        factors.append(FactorAssessmentResponse(
            factor_name=f.factor_name,
            weight=f.weight,
            status=f.status,
            contribution_estimate_low=f.contribution_estimate_low,
            contribution_estimate_high=f.contribution_estimate_high,
            specific_items=items,
            remediation_estimate_low=f.remediation_estimate_low,
            remediation_estimate_high=f.remediation_estimate_high,
            recommended_action=f.recommended_action,
            statistical_framing=f.statistical_framing,
            data_source=f.data_source,
        ))

    return DiagnosticReportResponse(
        user_id=report.user_id,
        factors=factors,
        primary_drag_factor=report.primary_drag_factor,
        overall_score_potential=report.overall_score_potential,
        ranked_actions=report.ranked_actions,
        generated_at=report.generated_at,
        expires_at=report.expires_at,
    )


@router.get("", response_model=DiagnosticReportResponse)
def get_diagnostic(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
):
    """Return current diagnostic (cached or freshly generated)."""
    # Check for sufficient data
    account_count = db.query(Account).filter(Account.user_id == user_id).count()
    score_count = db.query(Score).filter(Score.user_id == user_id).count()

    if account_count == 0 and score_count == 0:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INSUFFICIENT_DATA",
                "message": "No accounts or scores found. Add credit data before requesting a diagnostic.",
            },
        )

    try:
        report = get_cached_or_generate(user_id, db)
    except ComplianceError as e:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "COMPLIANCE_FAILED",
                "message": "Diagnostic text failed compliance validation.",
                "violations": e.violations,
            },
        )

    return _report_to_response(report)


@router.get("/history", response_model=list[DiagnosticHistoryResponse])
def get_diagnostic_history(
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
):
    """Return paginated historical diagnostics (summary only)."""
    records = (
        db.query(DiagnosticResult)
        .filter(DiagnosticResult.user_id == user_id)
        .order_by(desc(DiagnosticResult.generated_at))
        .offset(offset)
        .limit(limit)
        .all()
    )

    results = []
    for rec in records:
        # Extract factor statuses from report_data
        factor_statuses = {}
        if rec.report_data and "factors" in rec.report_data:
            for fd in rec.report_data["factors"]:
                factor_statuses[fd["factor_name"]] = fd["status"]

        results.append(DiagnosticHistoryResponse(
            id=rec.id,
            generated_at=rec.generated_at,
            primary_drag_factor=rec.primary_drag_factor,
            overall_score_potential=rec.overall_score_potential,
            factor_statuses=factor_statuses,
        ))

    return results


@router.post("/refresh", response_model=DiagnosticRefreshResponse)
@limiter.limit(AI_LIMIT)
def refresh_diagnostic(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
):
    """Force regeneration of diagnostic (rate limited to 1/hour)."""
    # Check for sufficient data
    account_count = db.query(Account).filter(Account.user_id == user_id).count()
    score_count = db.query(Score).filter(Score.user_id == user_id).count()

    if account_count == 0 and score_count == 0:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INSUFFICIENT_DATA",
                "message": "No accounts or scores found. Add credit data before requesting a diagnostic.",
            },
        )

    # Rate limit: 1 refresh per hour
    latest = (
        db.query(DiagnosticResult)
        .filter(DiagnosticResult.user_id == user_id)
        .order_by(desc(DiagnosticResult.generated_at))
        .first()
    )

    if latest is not None:
        one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
        # Compare with timezone awareness
        gen_at = latest.generated_at
        if gen_at.tzinfo is None:
            gen_at = gen_at.replace(tzinfo=timezone.utc)
        if gen_at > one_hour_ago:
            raise HTTPException(
                status_code=429,
                detail={
                    "error_code": "REFRESH_RATE_LIMITED",
                    "message": "Diagnostic refresh is limited to once per hour.",
                },
            )

    try:
        report = generate_diagnostic(user_id, db, trigger=StalenessTrigger.MANUAL.value)
    except ComplianceError as e:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "COMPLIANCE_FAILED",
                "message": "Diagnostic text failed compliance validation.",
                "violations": e.violations,
            },
        )

    return _report_to_response(report)
