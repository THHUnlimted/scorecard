"""Pydantic schemas for notification endpoints."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.models.notification import NotificationChannel, NotificationType
from app.utils import coerce_enum


class NotificationResponse(BaseModel):
    id: str
    notification_type: str
    channel: str
    title: str
    body: str
    delivery_status: str
    delivered_at: datetime | None = None
    read_at: datetime | None = None
    metadata: dict | None = None
    created_at: datetime


class NotificationListResponse(BaseModel):
    notifications: list[NotificationResponse]
    total: int


class UnreadCountResponse(BaseModel):
    count: int


class NotificationPreferenceResponse(BaseModel):
    notification_type: str
    channel: str
    enabled: bool


class PreferenceItem(BaseModel):
    notification_type: str
    channel: str
    enabled: bool

    @field_validator("notification_type")
    @classmethod
    def validate_notification_type(cls, v: str) -> str:
        return coerce_enum(v, NotificationType)

    @field_validator("channel")
    @classmethod
    def validate_channel(cls, v: str) -> str:
        return coerce_enum(v, NotificationChannel)


class NotificationPreferencesUpdateRequest(BaseModel):
    preferences: list[PreferenceItem] = Field(..., min_length=1)
