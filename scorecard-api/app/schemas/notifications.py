"""Pydantic schemas for notification endpoints."""

from datetime import datetime

from pydantic import BaseModel, Field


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


class NotificationPreferencesUpdateRequest(BaseModel):
    preferences: list[PreferenceItem] = Field(..., min_length=1)
