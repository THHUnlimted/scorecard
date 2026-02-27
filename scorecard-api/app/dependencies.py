"""Shared FastAPI dependencies for authenticated database access.

Centralizes the RLS user context setup so that individual routers
don't need to call set_rls_user() manually.
"""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import get_db, set_rls_user
from app.middleware.auth import get_current_user_id


def get_authed_db(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> Session:
    """Yield a DB session with RLS context already set.

    FastAPI resolves get_current_user_id once per request, so endpoints
    that also declare user_id: str = Depends(get_current_user_id) will
    receive the same value without a duplicate JWT decode.
    """
    set_rls_user(db, user_id)
    return db
