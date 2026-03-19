"""Pydantic schemas for credit score endpoints."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.models.base import Bureau
from app.models.score import ScoringModel, ScoreSource
from app.utils import coerce_enum


class ScoreCreate(BaseModel):
    """Request body for POST /api/v1/scores."""

    bureau: str = Field(..., description="Bureau: experian, equifax, transunion")
    scoring_model: str = Field(..., description="e.g. fico_8, vantage_3")
    score_value: int = Field(..., ge=300, le=850)
    source: str = Field(..., description="manual_entry, credit_report_import, monitoring_service")
    score_date: datetime | None = None

    @field_validator("bureau")
    @classmethod
    def validate_bureau(cls, v: str) -> str:
        return coerce_enum(v, Bureau)

    @field_validator("scoring_model")
    @classmethod
    def validate_scoring_model(cls, v: str) -> str:
        return coerce_enum(v, ScoringModel)

    @field_validator("source")
    @classmethod
    def validate_source(cls, v: str) -> str:
        return coerce_enum(v, ScoreSource)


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
