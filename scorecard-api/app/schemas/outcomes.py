"""Pydantic schemas for outcome tracking endpoints."""

from datetime import datetime

from pydantic import BaseModel, Field


class OutcomeCreateRequest(BaseModel):
    product_id: str
    outcome: str = "pending"
    credit_line_amount: int | None = None
    denial_reason: str | None = None


class OutcomeUpdateRequest(BaseModel):
    outcome: str | None = None
    credit_line_amount: int | None = None
    denial_reason: str | None = None


class OutcomeResponse(BaseModel):
    id: str
    user_id: str
    product_id: str
    outcome: str
    reported_at: datetime
    credit_line_amount: int | None = None
    denial_reason: str | None = None
    diagnostic_snapshot_id: str | None = None
    created_at: datetime
    updated_at: datetime


class OutcomeListResponse(BaseModel):
    items: list[OutcomeResponse]
    total: int


class ApprovalStatsResponse(BaseModel):
    product_id: str
    total_outcomes: int
    approved_count: int
    denied_count: int
    approval_rate: float = Field(ge=0, le=1)
    sample_sufficient: bool


class SimilarProfileStatsResponse(BaseModel):
    product_id: str
    matching_profiles: int
    approved_count: int
    approval_rate: float
    avg_score_at_application: float | None = None
