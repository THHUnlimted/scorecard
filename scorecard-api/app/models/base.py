"""Declarative base and common mixins for all ORM models."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Bureau(str, enum.Enum):
    EXPERIAN = "experian"
    EQUIFAX = "equifax"
    TRANSUNION = "transunion"


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    """Adds created_at / updated_at columns."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class UserOwnedMixin:
    """Adds user_id column — required for RLS enforcement.

    Every table storing user credit data must include this mixin so that
    RLS policies can restrict access to the owning user.
    """

    user_id: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True
    )


def generate_uuid() -> str:
    return str(uuid.uuid4())
