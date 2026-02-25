"""Hook failure detection test.

Simulates Redis being unavailable when the gap detection hook fires
(resolved_success -> cross_bureau_check transition). Verifies:
1. The transition still succeeds (not blocked by hook failure)
2. The failure is logged (detectable)
"""

import logging
import uuid
from unittest.mock import MagicMock, patch

import pytest

from app.models.audit import ActorType
from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
from app.services.workflow import DisputeWorkflowService


@pytest.fixture()
def _workflow_service():
    return DisputeWorkflowService()


@pytest.fixture()
def _resolved_instance(app):
    """Seed a dispute instance in RESOLVED_SUCCESS state."""
    from app.database import SessionLocal, get_engine
    from app.models.base import Base

    Base.metadata.create_all(get_engine())

    db = SessionLocal()
    user_id = f"hook_fail_user_{uuid.uuid4().hex[:8]}"

    dispute = Dispute(
        id=uuid.uuid4(),
        user_id=user_id,
        error_type="late_payment",
    )
    db.add(dispute)

    instance = DisputeInstance(
        id=uuid.uuid4(),
        dispute_id=dispute.id,
        user_id=user_id,
        bureau=Bureau.EXPERIAN,
        current_state=DisputeStatus.RESOLVED_SUCCESS,
        creditor_name="Test Corp",
    )
    db.add(instance)
    db.commit()
    db.refresh(instance)

    yield db, instance, user_id
    db.close()


class TestHookFailure:
    """Verify hook failure on Celery dispatch is detectable and non-blocking."""

    def test_transition_succeeds_when_celery_dispatch_fails(
        self, _workflow_service, _resolved_instance
    ):
        """The resolved_success -> cross_bureau_check transition must
        succeed even when the gap detection Celery task fails to dispatch
        (e.g., Redis is down)."""
        db, instance, user_id = _resolved_instance

        with patch(
            "app.tasks.gap_detection.detect_gaps_task.delay",
            side_effect=ConnectionError("Redis connection refused"),
        ):
            transition = _workflow_service.apply_transition(
                instance=instance,
                trigger="check_cross_bureau",
                actor_type=ActorType.USER,
                actor_id=user_id,
                db=db,
            )

        assert transition is not None
        assert transition.to_state == DisputeStatus.CROSS_BUREAU_CHECK.value
        current = (
            instance.current_state.value
            if hasattr(instance.current_state, "value")
            else instance.current_state
        )
        assert current == DisputeStatus.CROSS_BUREAU_CHECK.value

    def test_hook_failure_is_logged(
        self, _workflow_service, _resolved_instance, caplog
    ):
        """Verify that when the hook callback raises (Redis down),
        the failure is logged at ERROR level so it is detectable."""
        db, instance, user_id = _resolved_instance

        with patch(
            "app.tasks.gap_detection.detect_gaps_task.delay",
            side_effect=ConnectionError("Redis connection refused"),
        ):
            with caplog.at_level(logging.ERROR, logger="app.services.workflow"):
                _workflow_service.apply_transition(
                    instance=instance,
                    trigger="check_cross_bureau",
                    actor_type=ActorType.USER,
                    actor_id=user_id,
                    db=db,
                )

        # Verify that the hook failure was logged
        hook_fail_logs = [
            r for r in caplog.records
            if "Hook failed" in r.message
        ]
        assert len(hook_fail_logs) >= 1, (
            "Expected a 'Hook failed' log entry when Celery dispatch fails"
        )

    def test_transition_audit_record_created_despite_hook_failure(
        self, _workflow_service, _resolved_instance
    ):
        """Verify the audit trail (DisputeStateTransition) is created
        even when the hook callback fails."""
        db, instance, user_id = _resolved_instance

        with patch(
            "app.tasks.gap_detection.detect_gaps_task.delay",
            side_effect=ConnectionError("Redis connection refused"),
        ):
            transition = _workflow_service.apply_transition(
                instance=instance,
                trigger="check_cross_bureau",
                actor_type=ActorType.USER,
                actor_id=user_id,
                db=db,
            )

        assert transition.id is not None
        assert transition.from_state == DisputeStatus.RESOLVED_SUCCESS.value
        assert transition.to_state == DisputeStatus.CROSS_BUREAU_CHECK.value
        assert transition.trigger == "check_cross_bureau"
