"""Pydantic schemas for user profile endpoints."""

from datetime import datetime

from pydantic import BaseModel, Field


class UserProfileCreate(BaseModel):
    """Request body for POST /api/v1/users/profile (create or upsert)."""

    email: str | None = Field(None, description="User's email address (encrypted at rest)")
    display_name: str | None = Field(None, max_length=255)
    available_cash: float | None = Field(None, ge=0)
    monthly_income: float | None = Field(None, ge=0)
    preferences: dict | None = None


class UserProfileResponse(BaseModel):
    """Response for user profile endpoints."""

    user_id: str
    email: str | None = None
    display_name: str | None = None
    available_cash: float | None = None
    monthly_income: float | None = None
    preferences: dict | None = None
    created_at: datetime
    updated_at: datetime
