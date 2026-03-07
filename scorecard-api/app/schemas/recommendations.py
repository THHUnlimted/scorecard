"""Pydantic schemas for card recommendation endpoints."""

from pydantic import BaseModel

from app.schemas.products import ProductResponse


class CriterionResultResponse(BaseModel):
    criterion: str
    product_threshold: float | None = None
    user_value: float | None = None
    status: str
    margin: float | None = None


class SpecialRequirementResultResponse(BaseModel):
    requirement_key: str
    status: str
    description: str
    detail: str | None = None


class ProductRecommendationResponse(BaseModel):
    product: ProductResponse
    likelihood: int
    badge: str
    score_used: int | None = None
    scoring_model_used: str | None = None
    was_fallback: bool
    criteria_breakdown: list[CriterionResultResponse]
    special_requirements: list[SpecialRequirementResultResponse]
    disqualifying_factors: list[str]


class RecommendationListResponse(BaseModel):
    recommendations: list[ProductRecommendationResponse]
    total: int


class ApplyResponse(BaseModel):
    url: str
    product_id: str
    clicked_at: str
