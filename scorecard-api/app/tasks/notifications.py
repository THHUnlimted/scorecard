"""Celery tasks for notifications + step completion hook.

Importing this module registers the step completion hook that dispatches
path_progress notifications when a step transitions to completed.
"""

import logging

from app.models.path import PathStep, StepStatus
from app.services.step_workflow import register_step_transition_hook
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Celery tasks
# ---------------------------------------------------------------------------


@celery_app.task(
    name="app.tasks.notifications.send_notification_task",
    bind=True,
    max_retries=3,
    default_retry_delay=30,
)
def send_notification_task(
    self,
    user_id: str,
    notification_type: str,
    title: str,
    body: str,
    metadata: dict | None = None,
) -> dict:
    """Send a multi-channel notification for a user."""
    from app.database import get_session_local
    from app.services.notification_service import get_notification_service

    db = None
    try:
        db = get_session_local()()
        service = get_notification_service()
        results = service.send_multi_channel(
            user_id=user_id,
            notification_type=notification_type,
            title=title,
            body=body,
            db=db,
            metadata=metadata,
        )
        db.commit()
        return {
            "status": "sent",
            "count": len(results),
            "notification_ids": [n.id for n in results],
        }
    except Exception as exc:
        logger.exception(
            "Failed to send notification for user %s", user_id
        )
        if db:
            db.rollback()
        try:
            raise self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            return {"status": "failed", "reason": "max_retries_exceeded"}
    finally:
        if db:
            db.close()


@celery_app.task(
    name="app.tasks.notifications.check_approval_thresholds_task",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def check_approval_thresholds_task(self) -> dict:
    """Check all users for new product approval threshold crossings.

    For each user with scores, compare latest score against products'
    min_fico_score. Skip if already notified for the same product.
    """
    from sqlalchemy import desc

    from app.database import get_session_local
    from app.models.notification import Notification
    from app.models.product import Product
    from app.models.score import Score
    from app.models.user import User

    db = None
    try:
        db = get_session_local()()

        # Get all users
        users = db.query(User).all()
        dispatched = 0

        for user in users:
            # Get latest score
            latest_score = (
                db.query(Score)
                .filter(Score.user_id == user.user_id)
                .order_by(desc(Score.created_at))
                .first()
            )
            if not latest_score:
                continue

            score_val = latest_score.score_value

            # Get active products with min_fico_score
            products = (
                db.query(Product)
                .filter(
                    Product.is_active == True,  # noqa: E712
                    Product.min_fico_score.isnot(None),
                    Product.min_fico_score <= score_val,
                )
                .all()
            )

            if not products:
                continue

            # Get existing approval_threshold notifications for this user
            existing = (
                db.query(Notification)
                .filter(
                    Notification.user_id == user.user_id,
                    Notification.notification_type == "approval_threshold",
                )
                .all()
            )
            # Python-side filter for product_id in metadata (SQLite compat)
            notified_product_ids = set()
            for notif in existing:
                if notif.metadata_ and isinstance(notif.metadata_, dict):
                    pid = notif.metadata_.get("product_id")
                    if pid:
                        notified_product_ids.add(pid)

            for product in products:
                if product.id in notified_product_ids:
                    continue

                send_notification_task.delay(
                    user_id=user.user_id,
                    notification_type="approval_threshold",
                    title=f"You may qualify for {product.product_name}",
                    body=(
                        f"Your credit score of {score_val} meets the minimum "
                        f"requirement of {product.min_fico_score} for "
                        f"{product.issuer} {product.product_name}."
                    ),
                    metadata={"product_id": product.id, "score": score_val},
                )
                dispatched += 1

        db.commit()
        return {"status": "completed", "dispatched": dispatched}

    except Exception as exc:
        logger.exception("check_approval_thresholds_task failed")
        if db:
            db.rollback()
        try:
            raise self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            return {"status": "failed", "reason": "max_retries_exceeded"}
    finally:
        if db:
            db.close()


@celery_app.task(
    name="app.tasks.notifications.check_payment_reminders_task",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def check_payment_reminders_task(self) -> dict:
    """MVP stub — full implementation deferred to Phase 5 (requires due_date on accounts)."""
    logger.info("check_payment_reminders_task ran (stub)")
    return {"status": "stub"}


# ---------------------------------------------------------------------------
# Step completion hook — dispatches path_progress notification
# ---------------------------------------------------------------------------


def _on_step_completed(step: PathStep, db, metadata: dict) -> None:
    """Fire a path_progress notification when a step is completed."""
    try:
        from sqlalchemy.orm import Session

        if not isinstance(db, Session):
            return

        path = db.query(PathStep).filter(
            PathStep.path_id == step.path_id
        ).all()

        total = len(path)
        completed = sum(
            1 for s in path
            if s.status in (StepStatus.COMPLETED.value, "completed")
        )

        send_notification_task.delay(
            user_id=step.user_id,
            notification_type="path_progress",
            title="Step completed!",
            body=f"You completed step {completed} of {total} on your credit path.",
            metadata={
                "step_id": str(step.id),
                "path_id": str(step.path_id),
                "completed": completed,
                "total": total,
            },
        )
    except Exception:
        logger.warning(
            "Failed to dispatch path_progress notification for step %s",
            step.id,
            exc_info=True,
        )


register_step_transition_hook(
    StepStatus.IN_PROGRESS.value,
    StepStatus.COMPLETED.value,
    _on_step_completed,
)
