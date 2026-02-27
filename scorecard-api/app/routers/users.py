"""User profile API endpoints — /api/v1/users.

POST /profile creates or upserts the user profile.
GET /profile returns the current user's profile.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db, set_rls_user
from app.middleware.auth import get_current_user_id
from app.models.user import User
from app.schemas.users import UserProfileCreate, UserProfileResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.post("/profile", response_model=UserProfileResponse, status_code=200)
def create_or_update_profile(
    body: UserProfileCreate,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Create or update the authenticated user's profile (upsert)."""
    set_rls_user(db, user_id)

    user = db.query(User).filter(User.user_id == user_id).first()
    if user is None:
        user = User(user_id=user_id)
        db.add(user)

    # Update fields from request
    update_data = body.model_dump(exclude_unset=True)
    for field_name, value in update_data.items():
        setattr(user, field_name, value)

    db.commit()
    db.refresh(user)

    return UserProfileResponse(
        user_id=user.user_id,
        email=user.email,
        display_name=user.display_name,
        available_cash=user.available_cash,
        monthly_income=user.monthly_income,
        preferences=user.preferences,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.get("/profile", response_model=UserProfileResponse)
def get_profile(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Get the authenticated user's profile."""
    set_rls_user(db, user_id)

    user = db.query(User).filter(User.user_id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "USER_NOT_FOUND",
                "message": "User profile not found. Create one first via POST /api/v1/users/profile.",
            },
        )

    return UserProfileResponse(
        user_id=user.user_id,
        email=user.email,
        display_name=user.display_name,
        available_cash=user.available_cash,
        monthly_income=user.monthly_income,
        preferences=user.preferences,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )
