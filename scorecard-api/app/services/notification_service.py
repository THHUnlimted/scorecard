"""Novu-backed notification service with graceful degradation.

Uses httpx for Novu REST API calls — no new SDK dependency.
Falls back to log-only mode when novu_api_key is not configured.

Service uses explicit user_id filters (not RLS) because it may be
called from Celery tasks outside request context.
"""

import logging
from datetime import datetime, timezone

import httpx
from sqlalchemy.orm import Session

from app.models.base import generate_uuid
from app.models.notification import (
    DeliveryStatus,
    Notification,
    NotificationChannel,
    NotificationPreference,
)

logger = logging.getLogger(__name__)

_NOVU_BASE_URL = "https://api.novu.co/v1"


class NovuNotificationService:
    def __init__(self, api_key: str | None = None):
        if api_key is None:
            from app.config import settings
            api_key = settings.novu_api_key

        self._api_key = api_key
        self._novu_enabled = bool(api_key)
        if not self._novu_enabled:
            logger.warning(
                "Novu API key not configured — notifications will be log-only"
            )

    def send_notification(
        self,
        user_id: str,
        notification_type: str,
        channel: str,
        title: str,
        body: str,
        db: Session,
        metadata: dict | None = None,
    ) -> Notification | None:
        """Send a single notification on a specific channel.

        Returns the Notification record, or None if the user has disabled
        this type+channel in their preferences.
        Caller is responsible for db.commit().
        """
        # Check preference — absence means default enabled
        pref = (
            db.query(NotificationPreference)
            .filter(
                NotificationPreference.user_id == user_id,
                NotificationPreference.notification_type == notification_type,
                NotificationPreference.channel == channel,
            )
            .first()
        )
        if pref is not None and not pref.enabled:
            logger.debug(
                "Notification %s/%s disabled for user %s",
                notification_type, channel, user_id,
            )
            return None

        # Create record
        notif = Notification(
            id=generate_uuid(),
            user_id=user_id,
            notification_type=notification_type,
            channel=channel,
            title=title,
            body=body,
            delivery_status=DeliveryStatus.PENDING.value,
            metadata_=metadata,
        )
        db.add(notif)
        db.flush()

        # Attempt delivery via Novu
        if self._novu_enabled:
            self._ensure_subscriber(user_id)
            delivered = self._call_novu(user_id, channel, title, body)
        else:
            logger.info(
                "Log-only notification: user=%s type=%s channel=%s title=%s",
                user_id, notification_type, channel, title,
            )
            delivered = False

        if delivered:
            notif.delivery_status = DeliveryStatus.DELIVERED.value
            notif.delivered_at = datetime.now(timezone.utc)
        else:
            notif.delivery_status = DeliveryStatus.FAILED.value

        db.flush()
        return notif

    def send_multi_channel(
        self,
        user_id: str,
        notification_type: str,
        title: str,
        body: str,
        db: Session,
        metadata: dict | None = None,
    ) -> list[Notification]:
        """Send notification to all enabled channels."""
        results = []
        for ch in NotificationChannel:
            notif = self.send_notification(
                user_id=user_id,
                notification_type=notification_type,
                channel=ch.value,
                title=title,
                body=body,
                db=db,
                metadata=metadata,
            )
            if notif is not None:
                results.append(notif)
        return results

    def _call_novu(
        self,
        subscriber_id: str,
        channel: str,
        title: str,
        body: str,
    ) -> bool:
        """POST to Novu trigger API. Returns True on success, never raises."""
        try:
            resp = httpx.post(
                f"{_NOVU_BASE_URL}/events/trigger",
                headers={
                    "Authorization": f"ApiKey {self._api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "name": "scorecard-notification",
                    "to": {"subscriberId": subscriber_id},
                    "payload": {
                        "title": title,
                        "body": body,
                        "channel": channel,
                    },
                },
                timeout=10.0,
            )
            if resp.status_code < 300:
                return True
            logger.warning(
                "Novu API returned %s: %s", resp.status_code, resp.text[:200]
            )
            return False
        except httpx.TimeoutException:
            logger.warning("Novu API timeout for subscriber %s", subscriber_id)
            return False
        except Exception:
            logger.exception("Novu API error for subscriber %s", subscriber_id)
            return False

    def _ensure_subscriber(self, user_id: str) -> None:
        """Create or update subscriber in Novu. Idempotent, best-effort."""
        try:
            httpx.post(
                f"{_NOVU_BASE_URL}/subscribers",
                headers={
                    "Authorization": f"ApiKey {self._api_key}",
                    "Content-Type": "application/json",
                },
                json={"subscriberId": user_id},
                timeout=10.0,
            )
        except Exception:
            logger.warning(
                "Failed to ensure Novu subscriber for %s", user_id, exc_info=True
            )


# Module-level singleton
_service_instance: NovuNotificationService | None = None


def get_notification_service() -> NovuNotificationService:
    global _service_instance
    if _service_instance is None:
        _service_instance = NovuNotificationService()
    return _service_instance
