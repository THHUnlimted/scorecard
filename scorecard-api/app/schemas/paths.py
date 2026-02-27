"""Pydantic schemas for credit path endpoints."""

from datetime import datetime

from pydantic import BaseModel, Field


class FinancialConstraints(BaseModel):
    """User's financial constraints for path generation."""

    available_cash: float = Field(..., ge=0, description="Total available cash")
    monthly_income: float = Field(..., ge=0, description="Monthly income")
    max_monthly_payment: float = Field(..., ge=0, description="Max monthly payment the user can make")
    willing_to_open_new_accounts: bool = Field(default=True)
    willing_to_take_on_debt: bool = Field(default=False)


class PathGenerateRequest(BaseModel):
    """Request body for POST /api/v1/paths/generate."""

    goal_type: str = Field(
        ...,
        description="One of: mortgage_readiness, general_improvement, card_approval",
    )
    financial_constraints: FinancialConstraints


class StepResponse(BaseModel):
    """Response for a single path step."""

    id: str
    path_id: str
    step_order: int
    title: str
    description: str
    action_type: str
    action_params: dict | None = None
    estimated_duration_days: int
    estimated_score_impact_low: int
    estimated_score_impact_high: int
    depends_on: list[str] | None = None
    status: str
    verification_type: str | None = None
    verification_notes: str | None = None
    completed_at: datetime | None = None
    compliance_status: str
    created_at: datetime


class StepStatusUpdate(BaseModel):
    """Request body for PATCH step status."""

    status: str = Field(..., description="New status: in_progress, completed, skipped, failed")
    verification_notes: str | None = None


class PathResponse(BaseModel):
    """Response for a single credit path with steps."""

    id: str
    user_id: str
    goal_type: str
    strategy: str
    title: str
    description: str
    estimated_timeline_days: int
    estimated_score_impact_low: int
    estimated_score_impact_high: int
    tradeoffs: str | None = None
    status: str
    financial_constraints: dict | None = None
    compliance_status: str
    ai_model_used: str | None = None
    ai_cost_estimate: float | None = None
    generation_group_id: str
    steps: list[StepResponse]
    created_at: datetime


class PathListResponse(BaseModel):
    """Response for GET /api/v1/paths."""

    paths: list[PathResponse]
    total: int


class PathGenerateResponse(BaseModel):
    """Response for POST /api/v1/paths/generate."""

    paths: list[PathResponse]
    generation_group_id: str
    total: int


class StepListResponse(BaseModel):
    """Response for GET /api/v1/paths/{path_id}/steps."""

    steps: list[StepResponse]
    total: int


class StepCompleteRequest(BaseModel):
    """Request body for POST step complete."""

    verification_notes: str | None = None


class StepFailRequest(BaseModel):
    """Request body for POST step fail."""

    reason: str | None = None


class ContingencyOption(BaseModel):
    """A single contingency option for a failed step."""

    id: str
    title: str
    description: str | None = None


class StepFailResponse(BaseModel):
    """Response for POST step fail — includes contingency options."""

    step: StepResponse
    contingencies: list[ContingencyOption] | None = None


class ContingencyRequest(BaseModel):
    """Request body for POST contingency."""

    contingency_id: str


class PathProgressResponse(BaseModel):
    """Response for GET path progress."""

    total_steps: int
    completed: int
    in_progress: int
    failed: int
    skipped: int
    locked: int
    available: int
    pending: int
    percent_complete: float
