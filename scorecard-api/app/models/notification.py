"""Notification and NotificationPreference ORM models with related enums."""

import enum

from sqlalchemy import Boolean, DateTime, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UserOwnedMixin, generate_uuid


class NotificationType(str, enum.Enum):
    PATH_PROGRESS = "path_progress"
    RECALCULATION_ALERT = "recalculation_alert"
    PAYMENT_REMINDER = "payment_reminder"
    APPROVAL_THRESHOLD = "approval_threshold"
    REGULATORY_CHANGE = "regulatory_change"


class NotificationChannel(str, enum.Enum):
    IN_APP = "in_app"
    PUSH = "push"
    EMAIL = "email"


class DeliveryStatus(str, enum.Enum):
    PENDING = "pending"
    DELIVERED = "delivered"
    FAILED = "failed"
    READ = "read"


class Notification(Base, TimestampMixin, UserOwnedMixin):
    """User notification record.

    Mutable — delivery_status and read_at are updated after creation.
    RLS enforced via user_id (UserOwnedMixin).
    """

    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    notification_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    channel: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    title: Mapped[str] = mapped_column(
        String(200), nullable=False
    )
    body: Mapped[str] = mapped_column(
        Text, nullable=False
    )
    delivery_status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="pending"
    )
    delivered_at: Mapped[str | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    read_at: Mapped[str | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata", JSONB, nullable=True
    )


class NotificationPreference(Base, TimestampMixin, UserOwnedMixin):
    """Per-user, per-type, per-channel notification preference.

    Absence of a record means the default (enabled).
    RLS enforced via user_id (UserOwnedMixin).
    """

    __tablename__ = "notification_preferences"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "notification_type", "channel",
            name="uq_notification_preferences_user_type_channel",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    notification_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    channel: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )
