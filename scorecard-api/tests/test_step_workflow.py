"""Unit tests for step workflow state machine — StepWorkflowService."""

import uuid

import pytest
from sqlalchemy.orm import Session

from app.models.audit import ActorType
from app.models.base import generate_uuid
from app.models.path import (
    CreditPath,
    PathStep,
    PathStepTransition,
    StepStatus,
)
from app.services.step_workflow import (
    STEP_TRANSITIONS,
    StepWorkflowError,
    StepWorkflowService,
)
from app.utils import enum_val
from tests.conftest import auth_headers_for


def _make_path(db, user_id="wf_test_user"):
    """Insert a CreditPath and return it."""
    path = CreditPath(
        id=generate_uuid(),
        user_id=user_id,
        goal_type="general_improvement",
        strategy="recommended",
        title="Test path",
        description="Test path desc",
        estimated_timeline_days=90,
        estimated_score_impact_low=10,
        estimated_score_impact_high=30,
        status="active",
        compliance_status="compliance_passed",
        generation_group_id=generate_uuid(),
    )
    db.add(path)
    db.flush()
    return path


def _make_step(
    db, path, order=1, status="available", depends_on=None, action_type="pay_down_balance",
    action_params=None, verification_type=None,
):
    """Insert a PathStep and return it."""
    step = PathStep(
        id=generate_uuid(),
        user_id=path.user_id,
        path_id=path.id,
        step_order=order,
        title=f"Step {order}",
        description=f"Description for step {order}",
        action_type=action_type,
        action_params=action_params,
        estimated_duration_days=30,
        estimated_score_impact_low=5,
        estimated_score_impact_high=15,
        depends_on=depends_on,
        status=status,
        verification_type=verification_type,
        compliance_status="compliance_passed",
    )
    db.add(step)
    db.flush()
    return step


class TestStepStateMachine:
    """Test state machine transitions."""

    def test_all_valid_transitions_succeed(self, app):
        """Every defined transition in STEP_TRANSITIONS should succeed."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            for t in STEP_TRANSITIONS:
                path = _make_path(db, user_id=f"wf_trans_{t['trigger']}_{t['source']}")
                actor_type = ActorType.SYSTEM if t["trigger"] == "unlock" else ActorType.USER
                step = _make_step(db, path, status=t["source"])

                record = service.apply_transition(
                    step=step,
                    trigger=t["trigger"],
                    actor_type=actor_type,
                    actor_id="test",
                    db=db,
                    auto_unlock=False,
                )
                assert enum_val(step.status) == t["dest"]
                assert record.from_status == t["source"]
                assert record.to_status == t["dest"]
                db.commit()
        finally:
            db.close()

    def test_invalid_transition_raises(self, app):
        """Transitions not in the state machine should raise StepWorkflowError."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = _make_path(db, user_id="wf_invalid")
            step = _make_step(db, path, status="available")

            with pytest.raises(StepWorkflowError, match="not allowed"):
                service.apply_transition(
                    step=step,
                    trigger="complete",  # available -> completed not valid
                    actor_type=ActorType.USER,
                    actor_id="test",
                    db=db,
                    auto_unlock=False,
                )
        finally:
            db.close()

    def test_unknown_trigger_raises(self, app):
        """Unknown trigger name should raise StepWorkflowError."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = _make_path(db, user_id="wf_unknown")
            step = _make_step(db, path, status="available")

            with pytest.raises(StepWorkflowError, match="Unknown trigger"):
                service.apply_transition(
                    step=step,
                    trigger="nonexistent_trigger",
                    actor_type=ActorType.USER,
                    actor_id="test",
                    db=db,
                    auto_unlock=False,
                )
        finally:
            db.close()

    def test_unlock_rejected_for_user_actor(self, app):
        """The 'unlock' trigger should be system-only."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = _make_path(db, user_id="wf_unlock_user")
            step = _make_step(db, path, status="locked")

            with pytest.raises(StepWorkflowError, match="system-only"):
                service.apply_transition(
                    step=step,
                    trigger="unlock",
                    actor_type=ActorType.USER,
                    actor_id="test",
                    db=db,
                    auto_unlock=False,
                )
        finally:
            db.close()

    def test_completed_sets_completed_at(self, app):
        """Completing a step should set completed_at."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = _make_path(db, user_id="wf_completed_at")
            step = _make_step(db, path, status="in_progress")

            assert step.completed_at is None

            service.apply_transition(
                step=step,
                trigger="complete",
                actor_type=ActorType.USER,
                actor_id="test",
                db=db,
                auto_unlock=False,
            )

            assert step.completed_at is not None
            assert enum_val(step.status) == "completed"
        finally:
            db.close()

    def test_audit_record_created(self, app):
        """Each transition should create a PathStepTransition record."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = _make_path(db, user_id="wf_audit")
            step = _make_step(db, path, status="available")

            record = service.apply_transition(
                step=step,
                trigger="start",
                actor_type=ActorType.USER,
                actor_id="wf_audit_user",
                db=db,
                auto_unlock=False,
            )
            db.commit()

            assert record.step_id == step.id
            assert record.from_status == "available"
            assert record.to_status == "in_progress"
            assert record.trigger == "start"
            assert record.actor_id == "wf_audit_user"

            # Verify it's in the history
            history = service.get_transition_history(step.id, db)
            assert len(history) >= 1
        finally:
            db.close()


class TestDependencyResolution:
    """Test dependency-based step unlocking."""

    def test_linear_chain(self, app):
        """A -> B -> C: completing A should unlock B."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = _make_path(db, user_id="wf_linear")
            step_a = _make_step(db, path, order=1, status="available")
            step_b = _make_step(db, path, order=2, status="locked", depends_on=[step_a.id])
            step_c = _make_step(db, path, order=3, status="locked", depends_on=[step_b.id])

            # Start and complete A
            service.apply_transition(step_a, "start", ActorType.USER, "test", db, auto_unlock=False)
            service.apply_transition(step_a, "complete", ActorType.USER, "test", db)
            db.commit()

            # B should now be available, C still locked
            db.refresh(step_b)
            db.refresh(step_c)
            assert enum_val(step_b.status) == "available"
            assert enum_val(step_c.status) == "locked"
        finally:
            db.close()

    def test_diamond_pattern(self, app):
        """A -> B, A -> C, B+C -> D: D only unlocks when both B and C are done."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = _make_path(db, user_id="wf_diamond")
            step_a = _make_step(db, path, order=1, status="available")
            step_b = _make_step(db, path, order=2, status="locked", depends_on=[step_a.id])
            step_c = _make_step(db, path, order=3, status="locked", depends_on=[step_a.id])
            step_d = _make_step(db, path, order=4, status="locked", depends_on=[step_b.id, step_c.id])

            # Complete A -> B and C unlock
            service.apply_transition(step_a, "start", ActorType.USER, "test", db, auto_unlock=False)
            service.apply_transition(step_a, "complete", ActorType.USER, "test", db)
            db.commit()
            db.refresh(step_b)
            db.refresh(step_c)
            db.refresh(step_d)
            assert enum_val(step_b.status) == "available"
            assert enum_val(step_c.status) == "available"
            assert enum_val(step_d.status) == "locked"

            # Complete B -> D still locked (C not done)
            service.apply_transition(step_b, "start", ActorType.USER, "test", db, auto_unlock=False)
            service.apply_transition(step_b, "complete", ActorType.USER, "test", db)
            db.commit()
            db.refresh(step_d)
            assert enum_val(step_d.status) == "locked"

            # Complete C -> D unlocks
            service.apply_transition(step_c, "start", ActorType.USER, "test", db, auto_unlock=False)
            service.apply_transition(step_c, "complete", ActorType.USER, "test", db)
            db.commit()
            db.refresh(step_d)
            assert enum_val(step_d.status) == "available"
        finally:
            db.close()

    def test_independent_branches(self, app):
        """Steps with no deps start as available and don't block each other."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = _make_path(db, user_id="wf_independent")
            step_a = _make_step(db, path, order=1, status="available")
            step_b = _make_step(db, path, order=2, status="available")

            # Both can be started independently
            service.apply_transition(step_a, "start", ActorType.USER, "test", db, auto_unlock=False)
            service.apply_transition(step_b, "start", ActorType.USER, "test", db, auto_unlock=False)
            db.commit()

            assert enum_val(step_a.status) == "in_progress"
            assert enum_val(step_b.status) == "in_progress"
        finally:
            db.close()

    def test_skip_unlocks_downstream(self, app):
        """Skipping a step should also unlock downstream steps."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = _make_path(db, user_id="wf_skip_unlock")
            step_a = _make_step(db, path, order=1, status="available")
            step_b = _make_step(db, path, order=2, status="locked", depends_on=[step_a.id])

            service.apply_transition(step_a, "skip", ActorType.USER, "test", db)
            db.commit()
            db.refresh(step_b)
            assert enum_val(step_b.status) == "available"
        finally:
            db.close()


class TestGetAllowedTriggers:
    def test_available_triggers(self):
        service = StepWorkflowService()
        triggers = service.get_allowed_triggers("available")
        assert "start" in triggers
        assert "skip" in triggers

    def test_locked_triggers(self):
        service = StepWorkflowService()
        triggers = service.get_allowed_triggers("locked")
        assert "unlock" in triggers
        assert "skip" in triggers

    def test_in_progress_triggers(self):
        service = StepWorkflowService()
        triggers = service.get_allowed_triggers("in_progress")
        assert "complete" in triggers
        assert "fail" in triggers

    def test_completed_has_no_triggers(self):
        service = StepWorkflowService()
        triggers = service.get_allowed_triggers("completed")
        assert triggers == []


class TestPathProgress:
    def test_progress_calculation(self, app):
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = _make_path(db, user_id="wf_progress")
            _make_step(db, path, order=1, status="completed")
            _make_step(db, path, order=2, status="in_progress")
            _make_step(db, path, order=3, status="locked")
            _make_step(db, path, order=4, status="available")
            db.commit()

            progress = service.get_path_progress(path.id, path.user_id, db)
            assert progress["total_steps"] == 4
            assert progress["completed"] == 1
            assert progress["in_progress"] == 1
            assert progress["locked"] == 1
            assert progress["available"] == 1
            assert progress["percent_complete"] == 25.0
        finally:
            db.close()


class TestContingency:
    def test_get_contingency_options(self, app):
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = _make_path(db, user_id="wf_contingency")
            step = _make_step(
                db, path, order=1, status="failed",
                action_params={
                    "contingency": [
                        {"id": "alt1", "title": "Alternative action", "description": "Try this instead"},
                    ],
                },
            )
            db.commit()

            options = service.get_contingency_options(step)
            assert options is not None
            assert len(options) == 1
            assert options[0]["id"] == "alt1"
        finally:
            db.close()

    def test_no_contingency_returns_none(self, app):
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = _make_path(db, user_id="wf_no_contingency")
            step = _make_step(db, path, order=1, status="failed")
            db.commit()

            options = service.get_contingency_options(step)
            assert options is None
        finally:
            db.close()


class TestCarryOverProgress:
    """Unit tests for StepWorkflowService.carry_over_progress()."""

    def test_matching_identity_carried_over(self, app):
        """Completed step with matching identity tuple is carried over."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            user_id = "wf_carry_match"
            # Old path with a completed step
            old_path = _make_path(db, user_id=user_id)
            _make_step(
                db, old_path, order=1, status="completed",
                action_type="pay_down_balance",
                action_params={"account_reference": "acct_123", "target_criteria": "500"},
            )
            db.commit()

            # New path with a matching identity step
            new_path = _make_path(db, user_id=user_id)
            new_step = _make_step(
                db, new_path, order=1, status="available",
                action_type="pay_down_balance",
                action_params={"account_reference": "acct_123", "target_criteria": "500"},
            )
            db.commit()

            carried = service.carry_over_progress(new_path.id, user_id, db)
            db.commit()

            assert carried == 1
            db.refresh(new_step)
            assert enum_val(new_step.status) == "completed"
        finally:
            db.close()

    def test_different_action_type_no_carry_over(self, app):
        """Different action_type → no carry-over."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            user_id = "wf_carry_diff_action"
            old_path = _make_path(db, user_id=user_id)
            _make_step(
                db, old_path, order=1, status="completed",
                action_type="pay_down_balance",
                action_params={"account_reference": "acct_123", "target_criteria": "500"},
            )
            db.commit()

            new_path = _make_path(db, user_id=user_id)
            new_step = _make_step(
                db, new_path, order=1, status="available",
                action_type="dispute_error",
                action_params={"account_reference": "acct_123", "target_criteria": "500"},
            )
            db.commit()

            carried = service.carry_over_progress(new_path.id, user_id, db)
            assert carried == 0
            db.refresh(new_step)
            assert enum_val(new_step.status) == "available"
        finally:
            db.close()

    def test_different_account_reference_no_carry_over(self, app):
        """Same action_type but different account_reference → no carry-over."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            user_id = "wf_carry_diff_acct"
            old_path = _make_path(db, user_id=user_id)
            _make_step(
                db, old_path, order=1, status="completed",
                action_type="pay_down_balance",
                action_params={"account_reference": "acct_123", "target_criteria": "500"},
            )
            db.commit()

            new_path = _make_path(db, user_id=user_id)
            new_step = _make_step(
                db, new_path, order=1, status="available",
                action_type="pay_down_balance",
                action_params={"account_reference": "acct_456", "target_criteria": "500"},
            )
            db.commit()

            carried = service.carry_over_progress(new_path.id, user_id, db)
            assert carried == 0
            db.refresh(new_step)
            assert enum_val(new_step.status) == "available"
        finally:
            db.close()

    def test_multiple_matching_completions(self, app):
        """Multiple matching identity steps → all carried over."""
        service = StepWorkflowService()
        from app.database import get_session_local

        db = get_session_local()()
        try:
            user_id = "wf_carry_multi"
            old_path = _make_path(db, user_id=user_id)
            _make_step(
                db, old_path, order=1, status="completed",
                action_type="pay_down_balance",
                action_params={"account_reference": "acct_A", "target_criteria": "500"},
            )
            _make_step(
                db, old_path, order=2, status="completed",
                action_type="dispute_error",
                action_params={"account_reference": "acct_B", "target_criteria": "remove"},
            )
            db.commit()

            new_path = _make_path(db, user_id=user_id)
            new_step_1 = _make_step(
                db, new_path, order=1, status="available",
                action_type="pay_down_balance",
                action_params={"account_reference": "acct_A", "target_criteria": "500"},
            )
            new_step_2 = _make_step(
                db, new_path, order=2, status="locked",
                action_type="dispute_error",
                action_params={"account_reference": "acct_B", "target_criteria": "remove"},
            )
            db.commit()

            carried = service.carry_over_progress(new_path.id, user_id, db)
            db.commit()

            assert carried == 2
            db.refresh(new_step_1)
            db.refresh(new_step_2)
            assert enum_val(new_step_1.status) == "completed"
            assert enum_val(new_step_2.status) == "completed"
        finally:
            db.close()
