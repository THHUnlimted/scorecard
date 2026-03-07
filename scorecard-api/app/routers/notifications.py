"""Notification endpoints — list, read, preferences.

All endpoints use get_authed_db() (notifications + preferences have RLS).
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.dependencies import get_authed_db
from app.middleware.auth import get_current_user_id
from app.models.notification import (
    DeliveryStatus,
    Notification,
    NotificationPreference,
)
from app.schemas.notifications import (
    NotificationListResponse,
    NotificationPreferenceResponse,
    NotificationPreferencesUpdateRequest,
    NotificationResponse,
    UnreadCountResponse,
)
from app.models.base import generate_uuid

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


@router.get("", response_model=NotificationListResponse)
def list_notifications(
    notification_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
):
    """List notifications for the authenticated user."""
    query = db.query(Notification).filter(Notification.user_id == user_id)

    if notification_type is not None:
        query = query.filter(Notification.notification_type == notification_type)
    if status is not None:
        query = query.filter(Notification.delivery_status == status)

    total = query.count()
    notifications = (
        query.order_by(desc(Notification.created_at))
        .offset(offset)
        .limit(limit)
        .all()
    )

    return NotificationListResponse(
        notifications=[
            NotificationResponse(
                id=n.id,
                notification_type=n.notification_type,
                channel=n.channel,
                title=n.title,
                body=n.body,
                delivery_status=n.delivery_status,
                delivered_at=n.delivered_at,
                read_at=n.read_at,
                metadata=n.metadata_,
                created_at=n.created_at,
            )
            for n in notifications
        ],
        total=total,
    )


@router.get("/unread-count", response_model=UnreadCountResponse)
def get_unread_count(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
):
    """Count notifications that have not been read."""
    count = (
        db.query(func.count(Notification.id))
        .filter(
            Notification.user_id == user_id,
            Notification.delivery_status != DeliveryStatus.READ.value,
        )
        .scalar()
    )
    return UnreadCountResponse(count=count or 0)


@router.get("/preferences", response_model=list[NotificationPreferenceResponse])
def get_preferences(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
):
    """List notification preferences. Empty list means all defaults (enabled)."""
    prefs = (
        db.query(NotificationPreference)
        .filter(NotificationPreference.user_id == user_id)
        .all()
    )
    return [
        NotificationPreferenceResponse(
            notification_type=p.notification_type,
            channel=p.channel,
            enabled=p.enabled,
        )
        for p in prefs
    ]


@router.put("/preferences", response_model=list[NotificationPreferenceResponse])
def update_preferences(
    payload: NotificationPreferencesUpdateRequest,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
):
    """Bulk upsert notification preferences."""
    results = []
    for item in payload.preferences:
        existing = (
            db.query(NotificationPreference)
            .filter(
                NotificationPreference.user_id == user_id,
                NotificationPreference.notification_type == item.notification_type,
                NotificationPreference.channel == item.channel,
            )
            .first()
        )
        if existing:
            existing.enabled = item.enabled
        else:
            existing = NotificationPreference(
                id=generate_uuid(),
                user_id=user_id,
                notification_type=item.notification_type,
                channel=item.channel,
                enabled=item.enabled,
            )
            db.add(existing)

        results.append(
            NotificationPreferenceResponse(
                notification_type=existing.notification_type,
                channel=existing.channel,
                enabled=existing.enabled,
            )
        )

    db.commit()
    return results


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
def mark_as_read(
    notification_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
):
    """Mark a notification as read."""
    notif = (
        db.query(Notification)
        .filter(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        )
        .first()
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")

    notif.delivery_status = DeliveryStatus.READ.value
    notif.read_at = datetime.now(timezone.utc)
    db.commit()

    return NotificationResponse(
        id=notif.id,
        notification_type=notif.notification_type,
        channel=notif.channel,
        title=notif.title,
        body=notif.body,
        delivery_status=notif.delivery_status,
        delivered_at=notif.delivered_at,
        read_at=notif.read_at,
        metadata=notif.metadata_,
        created_at=notif.created_at,
    )
