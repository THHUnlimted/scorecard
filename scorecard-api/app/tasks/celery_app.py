"""Celery application configuration.

Uses Redis as broker and result backend.
Celery Beat is configured for periodic tasks (e.g. 30-day timer checks in Step 2d).

On Windows, run the worker with ``--pool=solo`` for local development:
    celery -A app.tasks.celery_app worker --pool=solo --loglevel=info
    celery -A app.tasks.celery_app beat --loglevel=info
"""

from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery_app = Celery(
    "scorecard",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Retry connection on startup so worker doesn't crash if Redis is slow
    broker_connection_retry_on_startup=True,
    # Autodiscover tasks in app.tasks modules
    include=["app.tasks.scheduled", "app.tasks.gap_detection", "app.tasks.step_verification", "app.tasks.path_recalculation", "app.tasks.notifications", "app.tasks.cleanup"],
)

# Celery Beat schedule — placeholder for Phase 2 timer tasks (Step 2d)
celery_app.conf.beat_schedule = {
    "check-dispute-deadlines": {
        "task": "app.tasks.scheduled.check_dispute_deadlines",
        # Run daily at 06:00 UTC
        "schedule": crontab(hour=6, minute=0),
    },
    "check-step-verification": {
        "task": "app.tasks.step_verification.check_step_verification",
        # Run every 6 hours
        "schedule": crontab(hour="*/6", minute=0),
    },
    "check-approval-thresholds": {
        "task": "app.tasks.notifications.check_approval_thresholds_task",
        # Run daily at 08:00 UTC
        "schedule": crontab(hour=8, minute=0),
    },
    "check-payment-reminders": {
        "task": "app.tasks.notifications.check_payment_reminders_task",
        # Run daily at 09:00 UTC
        "schedule": crontab(hour=9, minute=0),
    },
    "cleanup-stale-imports": {
        "task": "app.tasks.cleanup.cleanup_stale_imports",
        # Run every 15 minutes
        "schedule": crontab(minute="*/15"),
    },
}
