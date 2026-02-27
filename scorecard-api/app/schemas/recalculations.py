"""Pydantic schemas for path recalculation endpoints."""

from datetime import datetime

from pydantic import BaseModel


class RecalculationResponse(BaseModel):
    """Response for a single recalculation record."""

    id: str
    user_id: str
    trigger_type: str
    trigger_data: dict | None = None
    old_path_id: str | None = None
    new_path_id: str | None = None
    diff_summary: dict | None = None
    status: str
    error_message: str | None = None
    created_at: datetime


class RecalculationListResponse(BaseModel):
    """Response for GET /api/v1/paths/recalculations."""

    recalculations: list[RecalculationResponse]
    total: int


class ManualRecalculateResponse(BaseModel):
    """Response for POST /api/v1/paths/recalculate."""

    recalculation_id: str
    status: str
    message: str
