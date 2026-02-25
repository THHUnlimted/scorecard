"""Pydantic schemas for gap recommendation API endpoints."""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class GapRecommendationResponse(BaseModel):
    """Response schema for a single gap recommendation."""

    id: uuid.UUID
    source_instance_id: uuid.UUID
    source_bureau: str
    target_bureau: str
    creditor_name: str
    account_number_suffix: Optional[str] = None
    gap_type: str
    match_score: float
    priority_score: float
    status: str
    prefilled_instance_id: Optional[uuid.UUID] = None
    metadata: Optional[dict] = None
    created_at: Optional[datetime] = None
    correlation_id: Optional[str] = None


class GapRecommendationListResponse(BaseModel):
    """Response schema for listing gap recommendations."""

    recommendations: list[GapRecommendationResponse]
    total: int
    correlation_id: Optional[str] = None


class PreFillRequest(BaseModel):
    """Request to create a pre-filled follow-up dispute from a gap."""

    gap_recommendation_id: uuid.UUID
    actor_id: str = Field(..., description="User ID of the requesting user")
    correlation_id: Optional[str] = None


class PreFillResponse(BaseModel):
    """Response after creating a pre-filled dispute instance."""

    dispute_id: uuid.UUID
    instance_id: uuid.UUID
    bureau: str
    creditor_name: str
    cloned_evidence_count: int
    source_gap_id: uuid.UUID
    correlation_id: Optional[str] = None
