"""Pydantic schemas for the diagnostic endpoints."""

from datetime import datetime

from pydantic import BaseModel, Field


class SpecificItemResponse(BaseModel):
    """A specific account or condition contributing to a factor assessment."""

    account_id: str | None = None
    creditor_name: str
    description: str
    impact_estimate_low: int
    impact_estimate_high: int
    recommended_action: str


class FactorAssessmentResponse(BaseModel):
    """Assessment of a single FICO factor."""

    factor_name: str
    weight: float
    status: str
    contribution_estimate_low: int
    contribution_estimate_high: int
    specific_items: list[SpecificItemResponse] = Field(default_factory=list)
    remediation_estimate_low: int = 0
    remediation_estimate_high: int = 0
    recommended_action: str = ""
    statistical_framing: str = ""
    data_source: str = "community_data"


class DiagnosticReportResponse(BaseModel):
    """Full 5-factor diagnostic report response."""

    user_id: str
    factors: list[FactorAssessmentResponse]
    primary_drag_factor: str
    overall_score_potential: int
    ranked_actions: list[str]
    generated_at: datetime
    expires_at: datetime | None = None


class DiagnosticHistoryResponse(BaseModel):
    """Summary for historical diagnostic listing."""

    id: str
    generated_at: datetime
    primary_drag_factor: str
    overall_score_potential: int | None = None
    factor_statuses: dict[str, str] = Field(default_factory=dict)


class DiagnosticRefreshResponse(DiagnosticReportResponse):
    """Wraps DiagnosticReportResponse (same shape, explicit type)."""

    pass
