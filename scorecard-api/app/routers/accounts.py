"""Credit account API endpoints — /api/v1/accounts.

POST — create a new account
GET — list all accounts for the authenticated user
PUT /{account_id} — update an existing account
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db, set_rls_user
from app.middleware.auth import get_current_user_id
from app.models.account import Account, AccountType, PaymentStatus
from app.schemas.accounts import (
    AccountCreate,
    AccountListResponse,
    AccountResponse,
    AccountUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/accounts", tags=["accounts"])

# Valid enum values for validation
_VALID_ACCOUNT_TYPES = {e.value for e in AccountType}
_VALID_PAYMENT_STATUSES = {e.value for e in PaymentStatus}


def _account_to_response(acct: Account) -> AccountResponse:
    return AccountResponse(
        id=acct.id,
        user_id=acct.user_id,
        creditor_name=acct.creditor_name,
        account_type=acct.account_type.value if hasattr(acct.account_type, "value") else acct.account_type,
        account_number_last4=acct.account_number_last4,
        current_balance=acct.current_balance,
        credit_limit=acct.credit_limit,
        monthly_payment=acct.monthly_payment,
        payment_status=acct.payment_status.value if hasattr(acct.payment_status, "value") else acct.payment_status,
        date_opened=acct.date_opened,
        date_closed=acct.date_closed,
        last_payment_date=acct.last_payment_date,
        late_payments_30=acct.late_payments_30,
        late_payments_60=acct.late_payments_60,
        late_payments_90=acct.late_payments_90,
        is_authorized_user=acct.is_authorized_user,
        bureau=acct.bureau,
        created_at=acct.created_at,
        updated_at=acct.updated_at,
    )


@router.post("", response_model=AccountResponse, status_code=201)
def create_account(
    body: AccountCreate,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> AccountResponse:
    """Create a new credit account for the authenticated user."""
    set_rls_user(db, user_id)

    if body.account_type not in _VALID_ACCOUNT_TYPES:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_ACCOUNT_TYPE",
                "message": f"Invalid account_type. Must be one of: {sorted(_VALID_ACCOUNT_TYPES)}",
            },
        )
    if body.payment_status and body.payment_status not in _VALID_PAYMENT_STATUSES:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_PAYMENT_STATUS",
                "message": f"Invalid payment_status. Must be one of: {sorted(_VALID_PAYMENT_STATUSES)}",
            },
        )

    acct = Account(
        user_id=user_id,
        **body.model_dump(),
    )
    db.add(acct)
    db.commit()
    db.refresh(acct)

    return _account_to_response(acct)


@router.get("", response_model=AccountListResponse)
def list_accounts(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> AccountListResponse:
    """List all credit accounts for the authenticated user."""
    set_rls_user(db, user_id)

    accounts = (
        db.query(Account)
        .filter(Account.user_id == user_id)
        .order_by(Account.created_at.desc())
        .all()
    )

    return AccountListResponse(
        accounts=[_account_to_response(a) for a in accounts],
        total=len(accounts),
    )


@router.put("/{account_id}", response_model=AccountResponse)
def update_account(
    account_id: str,
    body: AccountUpdate,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> AccountResponse:
    """Update an existing credit account."""
    set_rls_user(db, user_id)

    acct = (
        db.query(Account)
        .filter(Account.id == account_id, Account.user_id == user_id)
        .first()
    )
    if acct is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "ACCOUNT_NOT_FOUND",
                "message": f"Account {account_id} not found",
            },
        )

    update_data = body.model_dump(exclude_unset=True)

    if "account_type" in update_data and update_data["account_type"] not in _VALID_ACCOUNT_TYPES:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_ACCOUNT_TYPE",
                "message": f"Invalid account_type. Must be one of: {sorted(_VALID_ACCOUNT_TYPES)}",
            },
        )
    if "payment_status" in update_data and update_data["payment_status"] and update_data["payment_status"] not in _VALID_PAYMENT_STATUSES:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_PAYMENT_STATUS",
                "message": f"Invalid payment_status. Must be one of: {sorted(_VALID_PAYMENT_STATUSES)}",
            },
        )

    for field_name, value in update_data.items():
        setattr(acct, field_name, value)

    db.commit()
    db.refresh(acct)

    return _account_to_response(acct)
