"""Pydantic schemas for score simulation endpoints."""

from datetime import datetime

from pydantic import BaseModel, Field


class SimulationRequest(BaseModel):
    """Request body for POST /api/v1/simulation/estimate."""

    action_type: str = Field(
        ...,
        description="One of: pay_down_balance, open_account, close_account, dispute_item, become_authorized_user, request_credit_limit_increase",
    )
    action_params: dict = Field(
        ...,
        description="Action-specific parameters (e.g. {account_id, amount} for pay_down_balance)",
    )


class ScoreRange(BaseModel):
    """Estimated score range for a single scoring model."""

    scoring_model: str
    current_score: int
    estimated_low: int
    estimated_high: int
    change_low: int
    change_high: int


class SimulationResult(BaseModel):
    """Full simulation result returned to the client."""

    simulation_id: str
    action_type: str
    action_params: dict
    score_ranges: list[ScoreRange]
    explanation_text: str | None = None
    disclaimer_text: str
    compliance_status: str
    confidence_level: str
    factors: list[str]
    created_at: datetime


class SimulationHistoryResponse(BaseModel):
    """Response for GET /api/v1/simulation/history."""

    simulations: list[SimulationResult]
    total: int
