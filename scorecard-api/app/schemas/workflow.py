"""Pydantic schemas for dispute workflow API endpoints."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class DisputeInstanceResponse(BaseModel):
    """Current state of a dispute instance with allowed transitions."""

    instance_id: uuid.UUID
    dispute_id: uuid.UUID
    bureau: str
    current_state: str
    allowed_triggers: list[str]
    response_due_at: datetime | None = None
    correlation_id: str


class TransitionRequest(BaseModel):
    """Request body for POST /disputes/{instance_id}/transition."""

    trigger: str = Field(..., description="Trigger name for the transition (e.g. 'begin_evidence', 'send_letter')")
    actor_type: str = Field(..., description="'user' or 'system'")
    actor_id: str = Field(..., description="ID of the actor performing the transition")
    metadata: dict | None = Field(None, description="Optional metadata for the transition")
    correlation_id: str = Field(..., description="Request correlation ID")


class TransitionResponse(BaseModel):
    """Response after applying a state transition."""

    instance_id: uuid.UUID
    from_state: str
    to_state: str
    trigger: str
    current_state: str
    allowed_triggers: list[str]
    response_due_at: datetime | None = None
    transition_id: uuid.UUID
    correlation_id: str


class TransitionHistoryItem(BaseModel):
    """A single entry in the transition history."""

    id: str
    from_state: str
    to_state: str
    trigger: str
    actor_type: str
    actor_id: str
    metadata: dict | None = None
    created_at: str | None = None


class TransitionHistoryResponse(BaseModel):
    """Full append-only transition history for a dispute instance."""

    instance_id: uuid.UUID
    transitions: list[dict]
    correlation_id: str


class DisputeListItem(BaseModel):
    """Summary item for the disputes list endpoint."""

    instance_id: uuid.UUID
    dispute_id: uuid.UUID
    bureau: str
    current_state: str
    creditor_name: str | None = None
    error_type: str
    response_due_at: datetime | None = None
    created_at: datetime


class DisputeListResponse(BaseModel):
    """Response for GET /api/v1/disputes — list all dispute instances for a user."""

    disputes: list[DisputeListItem]
    total: int
    correlation_id: str
