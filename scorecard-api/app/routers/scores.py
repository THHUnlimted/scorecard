"""Credit score API endpoints — /api/v1/scores.

POST — record a new score (append-only)
GET — list all scores for the authenticated user
GET /latest — get the latest score per bureau/model combination
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db, set_rls_user
from app.middleware.auth import get_current_user_id
from app.models.score import Score, ScoringModel, ScoreSource
from app.schemas.scores import (
    LatestScoreResponse,
    ScoreCreate,
    ScoreListResponse,
    ScoreResponse,
)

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
        scoring_model=s.scoring_model.value if hasattr(s.scoring_model, "value") else s.scoring_model,
        score_value=s.score_value,
        source=s.source.value if hasattr(s.source, "value") else s.source,
        score_date=s.score_date,
        created_at=s.created_at,
    )


@router.post("", response_model=ScoreResponse, status_code=201)
def record_score(
    body: ScoreCreate,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> ScoreResponse:
    """Record a new credit score (append-only — no updates or deletes)."""
    set_rls_user(db, user_id)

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

    return _score_to_response(score)


@router.get("", response_model=ScoreListResponse)
def list_scores(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> ScoreListResponse:
    """List all credit scores for the authenticated user."""
    set_rls_user(db, user_id)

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
    db: Session = Depends(get_db),
) -> LatestScoreResponse:
    """Get the latest score for each bureau/scoring_model combination."""
    set_rls_user(db, user_id)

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
        bureau_val = s.bureau.value if hasattr(s.bureau, "value") else str(s.bureau)
        model_val = s.scoring_model.value if hasattr(s.scoring_model, "value") else str(s.scoring_model)
        key = (bureau_val, model_val)
        if key not in seen:
            seen.add(key)
            latest.append(s)

    return LatestScoreResponse(
        scores=[_score_to_response(s) for s in latest],
        total=len(latest),
    )
