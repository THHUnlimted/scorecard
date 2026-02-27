"""Auto-verification Celery task for path steps.

Checks in_progress steps with score_check or account_update verification
types against current user data and auto-completes them if criteria are met.
"""

import logging

from app.models.audit import ActorType
from app.models.path import PathStep, StepStatus, VerificationType
from app.models.score import Score
from app.models.account import Account
from app.services.step_workflow import StepWorkflowService
from app.tasks.celery_app import celery_app
from app.utils import enum_val

logger = logging.getLogger(__name__)


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    name="app.tasks.step_verification.check_step_verification",
)
def check_step_verification(self):
    """Check steps awaiting auto-verification and complete them if criteria met.

    Queries all PathStep with status=in_progress and verification_type
    in (score_check, account_update). Idempotent — skips already-completed steps.
    """
    from app.database import get_session_local

    db = get_session_local()()
    try:
        steps = (
            db.query(PathStep)
            .filter(
                PathStep.status == StepStatus.IN_PROGRESS.value,
                PathStep.verification_type.in_([
                    VerificationType.SCORE_CHECK.value,
                    VerificationType.ACCOUNT_UPDATE.value,
                ]),
            )
            .all()
        )

        checked = 0
        completed = 0
        service = StepWorkflowService()

        for step in steps:
            checked += 1

            # Skip if already completed (idempotent)
            if enum_val(step.status) == StepStatus.COMPLETED.value:
                continue

            try:
                params = step.action_params or {}
                verification_type = enum_val(step.verification_type)

                if verification_type == VerificationType.SCORE_CHECK.value:
                    if _check_score_criteria(step.user_id, params, db):
                        service.apply_transition(
                            step=step,
                            trigger="complete",
                            actor_type=ActorType.SYSTEM,
                            actor_id="celery:step_verification",
                            db=db,
                            metadata={
                                "reason": "score_check_passed",
                                "verification_type": "score_check",
                            },
                        )
                        db.commit()
                        completed += 1

                elif verification_type == VerificationType.ACCOUNT_UPDATE.value:
                    if _check_account_criteria(step.user_id, params, db):
                        service.apply_transition(
                            step=step,
                            trigger="complete",
                            actor_type=ActorType.SYSTEM,
                            actor_id="celery:step_verification",
                            db=db,
                            metadata={
                                "reason": "account_update_verified",
                                "verification_type": "account_update",
                            },
                        )
                        db.commit()
                        completed += 1

            except Exception:
                logger.exception(
                    "Error verifying step %s, skipping", step.id
                )
                db.rollback()
                continue

        logger.info(
            "Step verification: checked=%d, completed=%d", checked, completed
        )
        return {"checked": checked, "completed": completed}

    except Exception as exc:
        db.rollback()
        logger.exception("Step verification task failed")
        raise self.retry(exc=exc)
    finally:
        db.close()


def _check_score_criteria(user_id: str, params: dict, db) -> bool:
    """Check if user's latest score meets the target criteria."""
    target_score = params.get("target_score")
    if target_score is None:
        return False

    latest_score = (
        db.query(Score)
        .filter(Score.user_id == user_id)
        .order_by(Score.created_at.desc())
        .first()
    )

    if latest_score is None:
        return False

    return latest_score.score_value >= target_score


def _check_account_criteria(user_id: str, params: dict, db) -> bool:
    """Check if user's account meets the target criteria."""
    account_ref = params.get("account_reference")
    if not account_ref:
        return False

    account = (
        db.query(Account)
        .filter(Account.id == account_ref, Account.user_id == user_id)
        .first()
    )

    if account is None:
        return False

    # Check balance target
    target_balance = params.get("target_balance")
    if target_balance is not None:
        current_balance = account.current_balance or 0.0
        if current_balance > target_balance:
            return False

    # Check payment status
    target_status = params.get("target_payment_status")
    if target_status is not None:
        current_status = enum_val(account.payment_status) if account.payment_status else None
        if current_status != target_status:
            return False

    return True
