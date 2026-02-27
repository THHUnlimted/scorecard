"""Pydantic schemas for credit score endpoints."""

from datetime import datetime

from pydantic import BaseModel, Field


class ScoreCreate(BaseModel):
    """Request body for POST /api/v1/scores."""

    bureau: str = Field(..., description="Bureau: experian, equifax, transunion")
    scoring_model: str = Field(..., description="e.g. fico_8, vantage_3")
    score_value: int = Field(..., ge=300, le=850)
    source: str = Field(..., description="manual_entry, credit_report_import, monitoring_service")
    score_date: datetime | None = None


class ScoreResponse(BaseModel):
    """Response for a single score record."""

    id: str
    user_id: str
    bureau: str
    scoring_model: str
    score_value: int
    source: str
    score_date: datetime | None = None
    created_at: datetime


class ScoreListResponse(BaseModel):
    """Response for GET /api/v1/scores."""

    scores: list[ScoreResponse]
    total: int


class LatestScoreResponse(BaseModel):
    """Response for GET /api/v1/scores/latest."""

    scores: list[ScoreResponse]
    total: int
