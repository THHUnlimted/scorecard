"""Pydantic schemas for credit account endpoints."""

from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from app.models.account import AccountType, PaymentStatus
from app.models.base import Bureau
from app.utils import coerce_enum


def _coerce_account_type(v: str | None) -> str | None:
    return coerce_enum(v, AccountType) if v is not None else None


def _coerce_payment_status(v: str | None) -> str | None:
    return coerce_enum(v, PaymentStatus) if v is not None else None


def _coerce_bureau(v: str | None) -> str | None:
    return coerce_enum(v, Bureau) if v is not None else None


class AccountCreate(BaseModel):
    """Request body for POST /api/v1/accounts."""

    creditor_name: str = Field(..., max_length=255)
    account_type: str = Field(..., description="One of: credit_card, auto_loan, mortgage, student_loan, personal_loan, home_equity, collection, other")
    account_number_last4: str | None = Field(None, max_length=4)
    current_balance: float | None = Field(None, ge=0)
    credit_limit: float | None = Field(None, ge=0)
    monthly_payment: float | None = Field(None, ge=0)
    payment_status: str | None = None
    date_opened: date | None = None
    date_closed: date | None = None
    last_payment_date: date | None = None
    late_payments_30: int = Field(0, ge=0)
    late_payments_60: int = Field(0, ge=0)
    late_payments_90: int = Field(0, ge=0)
    is_authorized_user: bool = False
    bureau: str | None = None

    @field_validator("account_type")
    @classmethod
    def validate_account_type(cls, v: str) -> str:
        return coerce_enum(v, AccountType)

    @field_validator("payment_status")
    @classmethod
    def validate_payment_status(cls, v: str | None) -> str | None:
        return _coerce_payment_status(v)

    @field_validator("bureau")
    @classmethod
    def validate_bureau(cls, v: str | None) -> str | None:
        return _coerce_bureau(v)


class AccountUpdate(BaseModel):
    """Request body for PUT /api/v1/accounts/{account_id}."""

    creditor_name: str | None = Field(None, max_length=255)
    account_type: str | None = None
    account_number_last4: str | None = Field(None, max_length=4)
    current_balance: float | None = None
    credit_limit: float | None = None
    monthly_payment: float | None = None
    payment_status: str | None = None
    date_opened: date | None = None
    date_closed: date | None = None
    last_payment_date: date | None = None
    late_payments_30: int | None = Field(None, ge=0)
    late_payments_60: int | None = Field(None, ge=0)
    late_payments_90: int | None = Field(None, ge=0)
    is_authorized_user: bool | None = None
    bureau: str | None = None

    @field_validator("account_type")
    @classmethod
    def validate_account_type(cls, v: str | None) -> str | None:
        return _coerce_account_type(v)

    @field_validator("payment_status")
    @classmethod
    def validate_payment_status(cls, v: str | None) -> str | None:
        return _coerce_payment_status(v)

    @field_validator("bureau")
    @classmethod
    def validate_bureau(cls, v: str | None) -> str | None:
        return _coerce_bureau(v)


class AccountResponse(BaseModel):
    """Response for a single account."""

    id: str
    user_id: str
    creditor_name: str
    account_type: str
    account_number_last4: str | None = None
    current_balance: float | None = None
    credit_limit: float | None = None
    monthly_payment: float | None = None
    payment_status: str | None = None
    date_opened: date | None = None
    date_closed: date | None = None
    last_payment_date: date | None = None
    late_payments_30: int = 0
    late_payments_60: int = 0
    late_payments_90: int = 0
    is_authorized_user: bool = False
    bureau: str | None = None
    created_at: datetime
    updated_at: datetime


class AccountListResponse(BaseModel):
    """Response for GET /api/v1/accounts."""

    accounts: list[AccountResponse]
    total: int
