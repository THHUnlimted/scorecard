"""Celery task for path recalculation and dispute resolution hooks.

Importing this module registers dispute resolution hooks that trigger
path recalculation when a dispute is resolved.
"""

import logging
from datetime import datetime, timezone

from app.models.dispute import DisputeInstance, DisputeStatus
from app.services.workflow import register_transition_hook
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Celery task — recalculate path asynchronously
# ---------------------------------------------------------------------------


@celery_app.task(
    name="app.tasks.path_recalculation.recalculate_path_task",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def recalculate_path_task(
    self,
    user_id: str,
    trigger_type: str,
    trigger_data: dict | None = None,
    recalculation_id: str | None = None,
) -> dict:
    """Recalculate a user's improvement path based on credit profile changes.

    Flow:
    1. Check 24hr cap → skip if blocked
    2. Create/reuse PathRecalculation record
    3. Find active path, extract goal_type + financial_constraints
    4. Generate new paths
    5. Compute diff between old and new recommended path
    6. Carry over completed steps
    7. Mark old path as superseded
    8. Update user.last_recalculation_at
    9. Mark recalculation as completed
    """
    from app.database import get_session_local
    from app.models.base import generate_uuid
    from app.models.path import (
        CreditPath,
        PathRecalculation,
        PathStatus,
        PathStrategy,
        RecalculationStatus,
    )
    from app.models.user import User
    from app.services.path_generation import PathGenerationError, generate_paths_for_user
    from app.services.recalculation import (
        check_recalculation_cap,
        compute_path_diff,
        get_user_active_path,
    )
    from app.services.step_workflow import StepWorkflowService
    from app.utils import enum_val

    db = None
    try:
        db = get_session_local()()

        # 1. Check 24hr cap
        if check_recalculation_cap(user_id, db):
            # Create a skipped record
            if recalculation_id:
                recalc = db.query(PathRecalculation).filter(
                    PathRecalculation.id == recalculation_id
                ).first()
                if recalc:
                    recalc.status = RecalculationStatus.SKIPPED.value
                    recalc.error_message = "Recalculation cap: within 24h of last recalculation"
                    db.commit()
            else:
                recalc = PathRecalculation(
                    id=generate_uuid(),
                    user_id=user_id,
                    trigger_type=trigger_type,
                    trigger_data=trigger_data,
                    status=RecalculationStatus.SKIPPED.value,
                    error_message="Recalculation cap: within 24h of last recalculation",
                )
                db.add(recalc)
                db.commit()
            return {"status": "skipped", "reason": "24h_cap"}

        # 2. Create/reuse PathRecalculation record
        if recalculation_id:
            recalc = db.query(PathRecalculation).filter(
                PathRecalculation.id == recalculation_id
            ).first()
        else:
            recalc = PathRecalculation(
                id=generate_uuid(),
                user_id=user_id,
                trigger_type=trigger_type,
                trigger_data=trigger_data,
                status=RecalculationStatus.PENDING.value,
            )
            db.add(recalc)
            db.flush()

        # 3. Find active path
        old_path = get_user_active_path(user_id, db)
        if not old_path:
            recalc.status = RecalculationStatus.FAILED.value
            recalc.error_message = "No active path found for user"
            db.commit()
            return {"status": "failed", "reason": "no_active_path"}

        recalc.old_path_id = old_path.id
        goal_type = enum_val(old_path.goal_type)
        financial_constraints = old_path.financial_constraints or {}

        # 4. Generate new paths
        try:
            result = generate_paths_for_user(
                user_id=user_id,
                goal_type=goal_type,
                financial_constraints=financial_constraints,
                db=db,
            )
        except PathGenerationError as exc:
            recalc.status = RecalculationStatus.FAILED.value
            recalc.error_message = f"Path generation failed: {exc.message}"
            db.commit()
            return {"status": "failed", "reason": exc.error_code}

        # 5. Find the recommended path from the new set
        new_recommended = None
        for p in result.paths:
            if enum_val(p.strategy) == PathStrategy.RECOMMENDED.value:
                new_recommended = p
                break
        if not new_recommended and result.paths:
            new_recommended = result.paths[0]

        if not new_recommended:
            recalc.status = RecalculationStatus.FAILED.value
            recalc.error_message = "No paths generated"
            db.commit()
            return {"status": "failed", "reason": "no_paths_generated"}

        # 6. Compute diff between old and new recommended path steps
        old_steps = list(old_path.steps) if old_path.steps else []
        new_steps = list(new_recommended.steps) if new_recommended.steps else []
        diff = compute_path_diff(old_steps, new_steps)

        # 7. Carry over completed steps
        workflow_service = StepWorkflowService()
        carried = workflow_service.carry_over_progress(
            path_id=new_recommended.id,
            user_id=user_id,
            db=db,
        )
        diff["carried_over"] = carried

        # 8. Mark old path as superseded
        old_path.status = PathStatus.SUPERSEDED.value

        # 9. Update user.last_recalculation_at
        user = db.query(User).filter(User.user_id == user_id).first()
        if user:
            user.last_recalculation_at = datetime.now(timezone.utc)

        # 10. Complete recalculation record
        recalc.new_path_id = new_recommended.id
        recalc.diff_summary = diff
        recalc.status = RecalculationStatus.COMPLETED.value

        db.commit()

        # Dispatch recalculation_alert notification (best-effort)
        try:
            from app.tasks.notifications import send_notification_task
            send_notification_task.delay(
                user_id=user_id,
                notification_type="recalculation_alert",
                title="Path updated",
                body="Your credit path has been recalculated based on your updated profile.",
                metadata={"old_path_id": old_path.id, "new_path_id": new_recommended.id},
            )
        except Exception:
            logger.warning("Failed to send recalculation_alert notification", exc_info=True)

        return {
            "status": "completed",
            "recalculation_id": recalc.id,
            "old_path_id": old_path.id,
            "new_path_id": new_recommended.id,
            "carried_over": carried,
        }

    except PathGenerationError as exc:
        if db and recalc:
            recalc.status = RecalculationStatus.FAILED.value
            recalc.error_message = f"Path generation failed: {exc.message}"
            db.commit()
        return {"status": "failed", "reason": exc.error_code}

    except Exception as exc:
        logger.exception(
            "Unexpected error in recalculate_path_task for user %s", user_id
        )
        if db:
            try:
                if recalculation_id:
                    recalc = db.query(PathRecalculation).filter(
                        PathRecalculation.id == recalculation_id
                    ).first()
                if recalc:
                    recalc.status = RecalculationStatus.FAILED.value
                    recalc.error_message = f"Unexpected error: {str(exc)[:500]}"
                    db.commit()
            except Exception:
                logger.exception("Failed to mark recalculation as failed")

        try:
            raise self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            return {"status": "failed", "reason": "max_retries_exceeded"}

    finally:
        if db:
            db.close()


# ---------------------------------------------------------------------------
# Dispute resolution hooks — dispatch recalculation on dispute resolution
# ---------------------------------------------------------------------------


def _on_dispute_resolved(
    instance: DisputeInstance, db, metadata: dict
) -> None:
    """Hook callback: dispatch path recalculation when a dispute is resolved."""
    user_id = instance.user_id
    trigger_data = {
        "dispute_instance_id": str(instance.id),
        "dispute_id": str(instance.dispute_id) if instance.dispute_id else None,
    }
    logger.info(
        "Dispatching path recalculation for user %s after dispute resolution",
        user_id,
    )
    recalculate_path_task.delay(
        user_id=user_id,
        trigger_type="dispute_resolved",
        trigger_data=trigger_data,
    )


# Register hooks for dispute resolution transitions
# response_received → resolved_success / resolved_denied
register_transition_hook(
    DisputeStatus.RESPONSE_RECEIVED.value,
    DisputeStatus.RESOLVED_SUCCESS.value,
    _on_dispute_resolved,
)
register_transition_hook(
    DisputeStatus.RESPONSE_RECEIVED.value,
    DisputeStatus.RESOLVED_DENIED.value,
    _on_dispute_resolved,
)

# under_review → resolved_success / resolved_denied
register_transition_hook(
    DisputeStatus.UNDER_REVIEW.value,
    DisputeStatus.RESOLVED_SUCCESS.value,
    _on_dispute_resolved,
)
register_transition_hook(
    DisputeStatus.UNDER_REVIEW.value,
    DisputeStatus.RESOLVED_DENIED.value,
    _on_dispute_resolved,
)
