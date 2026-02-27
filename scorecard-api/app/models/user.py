"""User profile ORM model.

The User table stores profile information for authenticated users.
user_id is the PK (Clerk JWT ``sub``), NOT a UUID — so UserOwnedMixin
is NOT used here; RLS still filters on the ``user_id`` column directly.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin
from app.services.encryption import EncryptedString


class User(Base, TimestampMixin):
    """User profile — keyed by Clerk JWT ``sub`` claim.

    Does NOT use UserOwnedMixin because user_id IS the primary key.
    RLS policy filters on user_id column directly.
    """

    __tablename__ = "users"
    __versioned__ = {}

    user_id: Mapped[str] = mapped_column(
        String(255), primary_key=True
    )
    # PII: encrypted at rest via EncryptedString (AES-256-GCM)
    email: Mapped[Optional[str]] = mapped_column(
        EncryptedString(length=500), nullable=True
    )
    display_name: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True
    )
    available_cash: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    monthly_income: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    preferences: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )
    last_recalculation_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
