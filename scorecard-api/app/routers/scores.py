"""Credit score API endpoints — /api/v1/scores.

POST — record a new score (append-only)
GET — list all scores for the authenticated user
GET /latest — get the latest score per bureau/model combination
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.dependencies import get_authed_db
from app.middleware.auth import get_current_user_id
from app.models.score import Score, ScoringModel, ScoreSource
from app.schemas.scores import (
    LatestScoreResponse,
    ScoreCreate,
    ScoreListResponse,
    ScoreResponse,
)
from app.utils import enum_val

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/scores", tags=["scores"])

_VALID_SCORING_MODELS = {e.value for e in ScoringModel}
_VALID_SOURCES = {e.value for e in ScoreSource}
_VALID_BUREAUS = {"experian", "equifax", "transunion"}


def _score_to_response(s: Score) -> ScoreResponse:
    return ScoreResponse(
        id=s.id,
        user_id=s.user_id,
        bureau=s.bureau,
        scoring_model=enum_val(s.scoring_model),
        score_value=s.score_value,
        source=enum_val(s.source),
        score_date=s.score_date,
        created_at=s.created_at,
    )


def _check_score_change_trigger(new_score: Score, user_id: str, db: Session) -> None:
    """Check if the new score triggers a path recalculation."""
    try:
        from app.services.recalculation import detect_score_change, get_user_active_path
        from app.tasks.path_recalculation import recalculate_path_task

        # Find previous score for same bureau/model (excluding the new one)
        prev_score = (
            db.query(Score)
            .filter(
                Score.user_id == user_id,
                Score.bureau == new_score.bureau,
                Score.scoring_model == new_score.scoring_model,
                Score.id != new_score.id,
            )
            .order_by(Score.created_at.desc())
            .first()
        )
        if not prev_score:
            return

        # Check if user has an active path
        active_path = get_user_active_path(user_id, db)
        if not active_path:
            return

        triggered, trigger_data = detect_score_change(
            prev_score.score_value, new_score.score_value
        )
        if triggered:
            recalculate_path_task.delay(
                user_id=user_id,
                trigger_type="score_change",
                trigger_data=trigger_data,
            )
    except Exception:
        logger.exception("Error checking score change trigger")


@router.post("", response_model=ScoreResponse, status_code=201)
def record_score(
    body: ScoreCreate,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> ScoreResponse:
    """Record a new credit score (append-only — no updates or deletes)."""

    if body.bureau not in _VALID_BUREAUS:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_BUREAU",
                "message": f"Invalid bureau. Must be one of: {sorted(_VALID_BUREAUS)}",
            },
        )
    if body.scoring_model not in _VALID_SCORING_MODELS:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_SCORING_MODEL",
                "message": f"Invalid scoring_model. Must be one of: {sorted(_VALID_SCORING_MODELS)}",
            },
        )
    if body.source not in _VALID_SOURCES:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_SOURCE",
                "message": f"Invalid source. Must be one of: {sorted(_VALID_SOURCES)}",
            },
        )

    score = Score(
        user_id=user_id,
        bureau=body.bureau,
        scoring_model=body.scoring_model,
        score_value=body.score_value,
        source=body.source,
        score_date=body.score_date,
    )
    db.add(score)
    db.commit()
    db.refresh(score)

    # Check for score change trigger
    _check_score_change_trigger(score, user_id, db)

    return _score_to_response(score)


@router.get("", response_model=ScoreListResponse)
def list_scores(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> ScoreListResponse:
    """List all credit scores for the authenticated user."""

    scores = (
        db.query(Score)
        .filter(Score.user_id == user_id)
        .order_by(Score.created_at.desc())
        .all()
    )

    return ScoreListResponse(
        scores=[_score_to_response(s) for s in scores],
        total=len(scores),
    )


@router.get("/latest", response_model=LatestScoreResponse)
def get_latest_scores(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> LatestScoreResponse:
    """Get the latest score for each bureau/scoring_model combination."""

    # Get all scores, then pick latest per (bureau, scoring_model) in Python.
    # This avoids SQLite timestamp-tie issues in tests while remaining correct
    # on PostgreSQL.  For large datasets, consider a window function approach.
    all_scores = (
        db.query(Score)
        .filter(Score.user_id == user_id)
        .order_by(Score.created_at.desc())
        .all()
    )

    seen: set[tuple[str, str]] = set()
    latest: list[Score] = []
    for s in all_scores:
        key = (enum_val(s.bureau), enum_val(s.scoring_model))
        if key not in seen:
            seen.add(key)
            latest.append(s)

    return LatestScoreResponse(
        scores=[_score_to_response(s) for s in latest],
        total=len(latest),
    )
