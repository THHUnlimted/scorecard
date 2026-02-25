"""Celery task and hook registration for cross-bureau gap detection.

The hook callback dispatches a Celery task (not inline) so that the
workflow transition is not blocked by potentially slow tradeline queries.

Importing this module registers the resolved_success → cross_bureau_check
hook on the workflow service.
"""

import logging

from app.models.dispute import DisputeInstance
from app.services.workflow import register_transition_hook
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Celery task — runs gap detection asynchronously
# ---------------------------------------------------------------------------


@celery_app.task(
    name="app.tasks.gap_detection.detect_gaps_task",
    bind=True,
    max_retries=3,
    default_retry_delay=30,
)
def detect_gaps_task(self, instance_id: str, user_id: str) -> dict:
    """Celery task: run gap detection for a resolved dispute instance.

    Dispatched by the resolved_success → cross_bureau_check hook.
    Queries user's tradeline data, runs normalization and validation,
    and creates GapRecommendation records.

    Returns summary of gaps detected.
    """
    from app.config import settings
    from app.database import get_session_local
    from app.services.gap_detection import GapDetectionService

    db = None
    try:
        db = get_session_local()()

        instance = (
            db.query(DisputeInstance)
            .filter(DisputeInstance.id == instance_id)
            .first()
        )

        if instance is None:
            logger.warning(
                "detect_gaps_task: instance %s not found", instance_id
            )
            return {"error": "instance_not_found", "instance_id": instance_id}

        # Use configurable thresholds
        fuzzy_threshold = getattr(settings, "gap_fuzzy_match_threshold", 85)
        balance_tolerance = getattr(
            settings, "gap_balance_tolerance_pct", 10.0
        )

        service = GapDetectionService(
            fuzzy_threshold=fuzzy_threshold,
            balance_tolerance_pct=balance_tolerance,
        )

        gaps = service.detect_gaps(instance, db)
        db.commit()

        result = {
            "instance_id": instance_id,
            "user_id": user_id,
            "gaps_created": len(gaps),
            "gap_ids": [str(g.id) for g in gaps],
        }
        logger.info("detect_gaps_task completed: %s", result)
        return result

    except Exception as exc:
        logger.exception(
            "detect_gaps_task failed for instance %s: %s",
            instance_id,
            exc,
        )
        if db is not None:
            db.rollback()
        try:
            self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            logger.error("detect_gaps_task: max retries exceeded")
            return {
                "error": str(exc),
                "instance_id": instance_id,
                "max_retries_exceeded": True,
            }
    finally:
        if db is not None:
            db.close()

    return {"instance_id": instance_id, "gaps_created": 0}


# ---------------------------------------------------------------------------
# Hook callback — dispatches the Celery task
# ---------------------------------------------------------------------------


def _on_resolved_success_to_cross_bureau(
    instance: DisputeInstance,
    db,
    metadata: dict,
) -> None:
    """Hook callback: dispatch gap detection as a Celery task.

    This runs inside the workflow transition but only enqueues a task
    (fast) — the actual gap detection runs asynchronously in a Celery
    worker.
    """
    instance_id = str(instance.id)
    user_id = instance.user_id

    logger.info(
        "Hook fired: resolved_success → cross_bureau_check for instance %s, "
        "dispatching gap detection task",
        instance_id,
    )

    detect_gaps_task.delay(instance_id, user_id)


# Register the hook at module import time.
# main.py imports this module to ensure registration happens during startup.
register_transition_hook(
    "resolved_success",
    "cross_bureau_check",
    _on_resolved_success_to_cross_bureau,
)
