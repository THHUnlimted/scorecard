"""Pydantic schemas for product catalog endpoints."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.models.base import Bureau
from app.models.product import DataConfidence, ProductCategory, ProductType
from app.models.score import ScoringModel
from app.utils import coerce_enum


class ProductCreate(BaseModel):
    """Request body for POST /api/v1/admin/products."""

    issuer: str = Field(..., description="Card issuer (e.g. Chase, Capital One)")
    product_name: str = Field(..., description="Product name (e.g. Sapphire Preferred)")
    product_type: str = Field(..., description="credit_card, personal_loan, auto_loan, secured_card")
    category: str = Field(..., description="travel, cash_back, balance_transfer, student, business, secured, rewards")
    data_confidence: str = Field(..., description="verified, community, estimated")
    preferred_scoring_model: str | None = None
    preferred_bureau: str | None = None
    min_fico_score: int | None = None
    min_income: int | None = None
    max_utilization: float | None = None
    max_dti: float | None = None
    min_account_age_months: int | None = None
    max_inquiries_12mo: int | None = None
    special_requirements: dict | None = None
    annual_fee: int = Field(0, ge=0, description="Annual fee in cents")
    signup_bonus_description: str | None = None
    affiliate_url: str | None = None
    affiliate_commission_cents: int | None = None
    is_active: bool = True
    last_verified_at: datetime | None = None

    @field_validator("product_type")
    @classmethod
    def validate_product_type(cls, v: str) -> str:
        return coerce_enum(v, ProductType)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        return coerce_enum(v, ProductCategory)

    @field_validator("data_confidence")
    @classmethod
    def validate_data_confidence(cls, v: str) -> str:
        return coerce_enum(v, DataConfidence)

    @field_validator("preferred_scoring_model")
    @classmethod
    def validate_preferred_scoring_model(cls, v: str | None) -> str | None:
        return coerce_enum(v, ScoringModel) if v is not None else None

    @field_validator("preferred_bureau")
    @classmethod
    def validate_preferred_bureau(cls, v: str | None) -> str | None:
        return coerce_enum(v, Bureau) if v is not None else None


class ProductUpdate(BaseModel):
    """Request body for PUT /api/v1/admin/products/{product_id}."""

    issuer: str | None = None
    product_name: str | None = None
    product_type: str | None = None
    category: str | None = None
    data_confidence: str | None = None
    preferred_scoring_model: str | None = None
    preferred_bureau: str | None = None
    min_fico_score: int | None = None
    min_income: int | None = None
    max_utilization: float | None = None
    max_dti: float | None = None
    min_account_age_months: int | None = None
    max_inquiries_12mo: int | None = None
    special_requirements: dict | None = None
    annual_fee: int | None = None
    signup_bonus_description: str | None = None
    affiliate_url: str | None = None
    affiliate_commission_cents: int | None = None
    is_active: bool | None = None
    last_verified_at: datetime | None = None

    @field_validator("product_type")
    @classmethod
    def validate_product_type(cls, v: str | None) -> str | None:
        return coerce_enum(v, ProductType) if v is not None else None

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str | None) -> str | None:
        return coerce_enum(v, ProductCategory) if v is not None else None

    @field_validator("data_confidence")
    @classmethod
    def validate_data_confidence(cls, v: str | None) -> str | None:
        return coerce_enum(v, DataConfidence) if v is not None else None

    @field_validator("preferred_scoring_model")
    @classmethod
    def validate_preferred_scoring_model(cls, v: str | None) -> str | None:
        return coerce_enum(v, ScoringModel) if v is not None else None

    @field_validator("preferred_bureau")
    @classmethod
    def validate_preferred_bureau(cls, v: str | None) -> str | None:
        return coerce_enum(v, Bureau) if v is not None else None


class ProductResponse(BaseModel):
    """Public product response — excludes affiliate fields (FTC compliance)."""

    id: str
    issuer: str
    product_name: str
    product_type: str
    category: str
    data_confidence: str
    preferred_scoring_model: str | None = None
    preferred_bureau: str | None = None
    min_fico_score: int | None = None
    min_income: int | None = None
    max_utilization: float | None = None
    max_dti: float | None = None
    min_account_age_months: int | None = None
    max_inquiries_12mo: int | None = None
    special_requirements: dict | None = None
    annual_fee: int
    signup_bonus_description: str | None = None
    is_active: bool
    last_verified_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class ProductAdminResponse(ProductResponse):
    """Admin product response — includes affiliate fields."""

    affiliate_url: str | None = None
    affiliate_commission_cents: int | None = None


class ProductListResponse(BaseModel):
    """Response for GET /api/v1/products."""

    products: list[ProductResponse]
    total: int


class SeedResult(BaseModel):
    """Response for POST /api/v1/admin/products/seed."""

    created: int
    updated: int
    total: int
    errors: list[str]
