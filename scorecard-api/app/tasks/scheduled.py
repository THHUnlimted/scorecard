"""Scheduled Celery tasks — 30-day FCRA deadline check and escalation.

Runs daily via Celery Beat at 06:00 UTC.  Checks for dispute instances
past their response window and triggers idempotent escalation.

Idempotent: only escalates instances currently in AWAITING_RESPONSE.
If an instance has already been escalated, it is skipped.
"""

import logging

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    name="app.tasks.scheduled.check_dispute_deadlines",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def check_dispute_deadlines(self) -> dict:
    """Check for disputes past their 30-day FCRA response window.

    Queries all DisputeInstances where:
    - current_state == AWAITING_RESPONSE
    - response_due_at is not None
    - response_due_at <= now

    For each match, applies the escalate_timeout trigger.  The
    WorkflowService ensures this is idempotent — already-escalated
    instances are skipped.

    Returns {"checked": N, "escalated": M}.
    """
    from app.database import get_session_local
    from app.services.workflow import DisputeWorkflowService

    db = None
    try:
        db = get_session_local()()
        service = DisputeWorkflowService()
        result = service.check_and_escalate_overdue(db=db)
        logger.info(
            "check_dispute_deadlines: checked=%d, escalated=%d",
            result["checked"],
            result["escalated"],
        )
        return result
    except Exception as exc:
        logger.exception("check_dispute_deadlines failed: %s", exc)
        # Retry with backoff on transient errors (e.g. DB connection)
        try:
            self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            logger.error("check_dispute_deadlines: max retries exceeded")
            return {"checked": 0, "escalated": 0, "error": str(exc)}
    finally:
        if db is not None:
            db.close()
