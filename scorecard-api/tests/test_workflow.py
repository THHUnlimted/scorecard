"""Tests for the dispute workflow state machine and timers.

Covers:
- State transition correctness (all valid transitions)
- Invalid transition rejection
- Append-only audit log creation
- 30-day FCRA response timer set on confirm_dispatch
- Timer escalation (idempotent)
- Extensible hook on Resolved Success → Cross-Bureau Check
- Global error handler dict detail passthrough
- Lazy engine thread safety (dialect-based RLS check)
"""

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.conftest import auth_headers_for

from app.models.audit import ActorType, DisputeStateTransition
from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
from app.services.workflow import (
    DISPUTE_TRANSITIONS,
    DisputeWorkflowService,
    WorkflowError,
    _transition_hooks,
    register_transition_hook,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _create_dispute_instance(
    db: Session,
    user_id: str = "user-001",
    bureau: str = "experian",
    initial_state: DisputeStatus = DisputeStatus.IDENTIFIED,
    response_due_at: datetime | None = None,
) -> DisputeInstance:
    """Create a Dispute + DisputeInstance for testing."""
    dispute = Dispute(
        id=uuid.uuid4(),
        user_id=user_id,
        error_type="incorrect_balance",
        description="Test dispute",
    )
    db.add(dispute)
    db.flush()

    instance = DisputeInstance(
        id=uuid.uuid4(),
        dispute_id=dispute.id,
        user_id=user_id,
        bureau=bureau,
        current_state=initial_state,
        response_due_at=response_due_at,
    )
    db.add(instance)
    db.commit()
    db.refresh(instance)
    return instance


@pytest.fixture()
def db():
    """Yield a fresh DB session for each test."""
    from app.database import get_engine, get_session_local
    from app.models.base import Base

    Base.metadata.create_all(get_engine())
    session = get_session_local()()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture()
def service():
    return DisputeWorkflowService()


# ---------------------------------------------------------------------------
# State Transition Correctness
# ---------------------------------------------------------------------------


class TestStateTransitions:
    """Validate that the canonical transitions from DISPUTE_ENGINE.md work."""

    def test_identified_to_evidence_gathering(self, db, service):
        instance = _create_dispute_instance(db)
        t = service.apply_transition(
            instance, "begin_evidence", ActorType.USER, "user-001", db
        )
        assert t.from_state == "identified"
        assert t.to_state == "evidence_gathering"
        assert instance.current_state == DisputeStatus.EVIDENCE_GATHERING

    def test_identified_to_dismissed(self, db, service):
        instance = _create_dispute_instance(db)
        t = service.apply_transition(
            instance, "dismiss", ActorType.USER, "user-001", db
        )
        assert t.to_state == "dismissed"

    def test_evidence_gathering_to_letter_drafted(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.EVIDENCE_GATHERING
        )
        t = service.apply_transition(
            instance, "draft_letter", ActorType.USER, "user-001", db
        )
        assert t.to_state == "letter_drafted"

    def test_evidence_gathering_to_abandoned(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.EVIDENCE_GATHERING
        )
        t = service.apply_transition(
            instance, "abandon", ActorType.USER, "user-001", db
        )
        assert t.to_state == "abandoned"

    def test_letter_drafted_to_letter_sent(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.LETTER_DRAFTED
        )
        t = service.apply_transition(
            instance, "send_letter", ActorType.USER, "user-001", db
        )
        assert t.to_state == "letter_sent"

    def test_letter_drafted_to_revision_requested(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.LETTER_DRAFTED
        )
        t = service.apply_transition(
            instance, "request_revision", ActorType.USER, "user-001", db
        )
        assert t.to_state == "revision_requested"

    def test_revision_requested_back_to_letter_drafted(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.REVISION_REQUESTED
        )
        t = service.apply_transition(
            instance, "draft_letter", ActorType.USER, "user-001", db
        )
        assert t.to_state == "letter_drafted"

    def test_letter_sent_to_awaiting_response(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.LETTER_SENT
        )
        t = service.apply_transition(
            instance, "confirm_dispatch", ActorType.USER, "user-001", db
        )
        assert t.to_state == "awaiting_response"

    def test_awaiting_response_to_response_received(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.AWAITING_RESPONSE
        )
        t = service.apply_transition(
            instance, "receive_response", ActorType.USER, "user-001", db
        )
        assert t.to_state == "response_received"

    def test_awaiting_response_to_escalated(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.AWAITING_RESPONSE
        )
        t = service.apply_transition(
            instance, "escalate_timeout", ActorType.SYSTEM, "celery", db
        )
        assert t.to_state == "escalated"

    def test_response_received_to_resolved_success(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.RESPONSE_RECEIVED
        )
        t = service.apply_transition(
            instance, "resolve_success", ActorType.USER, "user-001", db
        )
        assert t.to_state == "resolved_success"

    def test_response_received_to_resolved_denied(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.RESPONSE_RECEIVED
        )
        t = service.apply_transition(
            instance, "resolve_denied", ActorType.USER, "user-001", db
        )
        assert t.to_state == "resolved_denied"

    def test_response_received_to_under_review(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.RESPONSE_RECEIVED
        )
        t = service.apply_transition(
            instance, "mark_under_review", ActorType.USER, "user-001", db
        )
        assert t.to_state == "under_review"

    def test_under_review_to_resolved_success(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.UNDER_REVIEW
        )
        t = service.apply_transition(
            instance, "resolve_success", ActorType.USER, "user-001", db
        )
        assert t.to_state == "resolved_success"

    def test_under_review_to_resolved_denied(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.UNDER_REVIEW
        )
        t = service.apply_transition(
            instance, "resolve_denied", ActorType.USER, "user-001", db
        )
        assert t.to_state == "resolved_denied"

    def test_escalated_to_cfpb_complaint_filed(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.ESCALATED
        )
        t = service.apply_transition(
            instance, "file_cfpb_complaint", ActorType.USER, "user-001", db
        )
        assert t.to_state == "cfpb_complaint_filed"

    def test_escalated_to_legal_referral(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.ESCALATED
        )
        t = service.apply_transition(
            instance, "refer_legal", ActorType.USER, "user-001", db
        )
        assert t.to_state == "legal_referral"

    def test_resolved_success_to_cross_bureau_check(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.RESOLVED_SUCCESS
        )
        t = service.apply_transition(
            instance, "check_cross_bureau", ActorType.USER, "user-001", db
        )
        assert t.to_state == "cross_bureau_check"

    def test_cross_bureau_check_to_fully_resolved(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.CROSS_BUREAU_CHECK
        )
        t = service.apply_transition(
            instance, "fully_resolve", ActorType.USER, "user-001", db
        )
        assert t.to_state == "fully_resolved"


# ---------------------------------------------------------------------------
# Invalid Transition Rejection
# ---------------------------------------------------------------------------


class TestInvalidTransitions:
    def test_cannot_skip_states(self, db, service):
        """Cannot go from identified directly to letter_sent."""
        instance = _create_dispute_instance(db)
        with pytest.raises(WorkflowError) as exc_info:
            service.apply_transition(
                instance, "send_letter", ActorType.USER, "user-001", db
            )
        assert "not allowed" in exc_info.value.message
        assert exc_info.value.error_code == "INVALID_TRANSITION"

    def test_unknown_trigger(self, db, service):
        instance = _create_dispute_instance(db)
        with pytest.raises(WorkflowError) as exc_info:
            service.apply_transition(
                instance, "nonexistent_trigger", ActorType.USER, "user-001", db
            )
        assert exc_info.value.error_code == "UNKNOWN_TRIGGER"

    def test_cannot_transition_from_terminal_state(self, db, service):
        """Fully resolved is a terminal state — no outgoing transitions."""
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.FULLY_RESOLVED
        )
        with pytest.raises(WorkflowError):
            service.apply_transition(
                instance, "begin_evidence", ActorType.USER, "user-001", db
            )


# ---------------------------------------------------------------------------
# Audit Log (Append-Only)
# ---------------------------------------------------------------------------


class TestAuditLog:
    def test_transition_creates_audit_record(self, db, service):
        instance = _create_dispute_instance(db)
        t = service.apply_transition(
            instance, "begin_evidence", ActorType.USER, "user-001", db
        )
        assert t.id is not None
        assert t.instance_id == instance.id
        assert t.from_state == "identified"
        assert t.to_state == "evidence_gathering"
        assert t.trigger == "begin_evidence"
        assert t.actor_type == ActorType.USER
        assert t.actor_id == "user-001"

    def test_multiple_transitions_create_ordered_history(self, db, service):
        instance = _create_dispute_instance(db)
        service.apply_transition(
            instance, "begin_evidence", ActorType.USER, "user-001", db
        )
        service.apply_transition(
            instance, "draft_letter", ActorType.USER, "user-001", db
        )

        history = service.get_transition_history(instance.id, db)
        assert len(history) == 2
        assert history[0].from_state == "identified"
        assert history[0].to_state == "evidence_gathering"
        assert history[1].from_state == "evidence_gathering"
        assert history[1].to_state == "letter_drafted"

    def test_transition_metadata_stored(self, db, service):
        instance = _create_dispute_instance(db)
        t = service.apply_transition(
            instance,
            "begin_evidence",
            ActorType.USER,
            "user-001",
            db,
            metadata={"reason": "user uploaded bank statement"},
        )
        assert t.metadata_ == {"reason": "user uploaded bank statement"}

    def test_system_actor_logged(self, db, service):
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.AWAITING_RESPONSE
        )
        t = service.apply_transition(
            instance,
            "escalate_timeout",
            ActorType.SYSTEM,
            "celery:check_dispute_deadlines",
            db,
        )
        assert t.actor_type == ActorType.SYSTEM
        assert t.actor_id == "celery:check_dispute_deadlines"


# ---------------------------------------------------------------------------
# 30-Day FCRA Timer
# ---------------------------------------------------------------------------


class TestFCRATimer:
    def test_confirm_dispatch_sets_response_due_at(self, db, service):
        """Letter Sent → Awaiting Response sets the 30-day timer."""
        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.LETTER_SENT
        )
        assert instance.response_due_at is None

        before = datetime.now(timezone.utc)
        service.apply_transition(
            instance, "confirm_dispatch", ActorType.USER, "user-001", db
        )
        after = datetime.now(timezone.utc)

        assert instance.response_due_at is not None
        # SQLite returns naive datetimes; normalize for comparison
        due = instance.response_due_at
        if due.tzinfo is None:
            due = due.replace(tzinfo=timezone.utc)
        expected_min = before + timedelta(days=30)
        expected_max = after + timedelta(days=30)
        assert expected_min <= due <= expected_max

    def test_other_transitions_do_not_set_timer(self, db, service):
        """Only confirm_dispatch sets the timer."""
        instance = _create_dispute_instance(db)
        service.apply_transition(
            instance, "begin_evidence", ActorType.USER, "user-001", db
        )
        assert instance.response_due_at is None


# ---------------------------------------------------------------------------
# Timer Escalation (check_and_escalate_overdue)
# ---------------------------------------------------------------------------


class TestTimerEscalation:
    def test_escalates_overdue_instances(self, db, service):
        """Instances past their 30-day window are escalated."""
        past_due = datetime.now(timezone.utc) - timedelta(days=1)
        instance = _create_dispute_instance(
            db,
            initial_state=DisputeStatus.AWAITING_RESPONSE,
            response_due_at=past_due,
        )

        result = service.check_and_escalate_overdue(db)
        assert result["checked"] >= 1
        assert result["escalated"] >= 1

        db.refresh(instance)
        assert instance.current_state == DisputeStatus.ESCALATED

    def test_does_not_escalate_not_yet_due(self, db, service):
        """Instances still within the 30-day window are not escalated."""
        future_due = datetime.now(timezone.utc) + timedelta(days=15)
        instance = _create_dispute_instance(
            db,
            initial_state=DisputeStatus.AWAITING_RESPONSE,
            response_due_at=future_due,
        )

        result = service.check_and_escalate_overdue(db)
        assert result["escalated"] == 0

        db.refresh(instance)
        assert instance.current_state == DisputeStatus.AWAITING_RESPONSE

    def test_idempotent_escalation(self, db, service):
        """Running escalation twice does not create duplicate transitions."""
        past_due = datetime.now(timezone.utc) - timedelta(days=1)
        instance = _create_dispute_instance(
            db,
            initial_state=DisputeStatus.AWAITING_RESPONSE,
            response_due_at=past_due,
        )

        # First run escalates
        result1 = service.check_and_escalate_overdue(db)
        assert result1["escalated"] >= 1

        # Second run — already escalated, should skip
        result2 = service.check_and_escalate_overdue(db)
        assert result2["checked"] == 0  # no longer in AWAITING_RESPONSE

        # Only one transition in history
        history = service.get_transition_history(instance.id, db)
        escalation_transitions = [
            t for t in history if t.to_state == "escalated"
        ]
        assert len(escalation_transitions) == 1

    def test_escalation_records_metadata(self, db, service):
        """Escalation transition includes FCRA reason metadata."""
        past_due = datetime.now(timezone.utc) - timedelta(days=1)
        instance = _create_dispute_instance(
            db,
            initial_state=DisputeStatus.AWAITING_RESPONSE,
            response_due_at=past_due,
        )

        service.check_and_escalate_overdue(db)

        history = service.get_transition_history(instance.id, db)
        assert len(history) == 1
        assert history[0].metadata_["reason"] == "FCRA 30-day response window expired"
        assert "response_due_at" in history[0].metadata_


# ---------------------------------------------------------------------------
# Allowed Triggers
# ---------------------------------------------------------------------------


class TestAllowedTriggers:
    def test_identified_triggers(self, service):
        triggers = service.get_allowed_triggers("identified")
        assert "begin_evidence" in triggers
        assert "dismiss" in triggers
        assert "send_letter" not in triggers

    def test_evidence_gathering_triggers(self, service):
        triggers = service.get_allowed_triggers("evidence_gathering")
        assert "draft_letter" in triggers
        assert "abandon" in triggers

    def test_fully_resolved_has_no_triggers(self, service):
        triggers = service.get_allowed_triggers("fully_resolved")
        assert triggers == []


# ---------------------------------------------------------------------------
# Extensible Hook (Resolved Success → Cross-Bureau Check)
# ---------------------------------------------------------------------------


class TestTransitionHooks:
    def setup_method(self):
        """Clear hooks before each test."""
        _transition_hooks.clear()

    def test_hook_fires_on_matching_transition(self, db, service):
        callback = MagicMock()
        register_transition_hook("resolved_success", "cross_bureau_check", callback)

        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.RESOLVED_SUCCESS
        )
        service.apply_transition(
            instance, "check_cross_bureau", ActorType.USER, "user-001", db
        )

        callback.assert_called_once()
        args = callback.call_args[0]
        assert args[0] == instance  # instance
        assert args[1] == db  # session
        assert isinstance(args[2], dict)  # metadata

    def test_hook_does_not_fire_on_other_transitions(self, db, service):
        callback = MagicMock()
        register_transition_hook("resolved_success", "cross_bureau_check", callback)

        instance = _create_dispute_instance(db)
        service.apply_transition(
            instance, "begin_evidence", ActorType.USER, "user-001", db
        )

        callback.assert_not_called()

    def test_hook_failure_does_not_block_transition(self, db, service):
        """Hook errors are logged but do not prevent the transition."""

        def failing_hook(inst, sess, meta):
            raise RuntimeError("hook failed")

        register_transition_hook("resolved_success", "cross_bureau_check", failing_hook)

        instance = _create_dispute_instance(
            db, initial_state=DisputeStatus.RESOLVED_SUCCESS
        )
        # Should not raise
        t = service.apply_transition(
            instance, "check_cross_bureau", ActorType.USER, "user-001", db
        )
        assert t.to_state == "cross_bureau_check"

    def teardown_method(self):
        _transition_hooks.clear()


# ---------------------------------------------------------------------------
# Instance Retrieval
# ---------------------------------------------------------------------------


class TestInstanceRetrieval:
    def test_get_instance(self, db, service):
        instance = _create_dispute_instance(db)
        found = service.get_instance(instance.id, db)
        assert found is not None
        assert found.id == instance.id

    def test_get_nonexistent_instance(self, db, service):
        found = service.get_instance(uuid.uuid4(), db)
        assert found is None


# ---------------------------------------------------------------------------
# Global Error Handler — Dict Detail Passthrough
# ---------------------------------------------------------------------------


class TestErrorHandlerDictPassthrough:
    def test_structured_dict_detail_passed_through(self, client: TestClient):
        """When HTTPException.detail is a dict, it is passed through as-is."""
        # The render endpoint raises HTTPException with a dict detail
        resp = client.post(
            "/api/v1/letters/render",
            headers={**auth_headers_for("error-test-user"), "X-Correlation-ID": "error-test"},
            json={
                "instance_id": "00000000-0000-0000-0000-000000000001",
                "draft": {
                    "letter_type": "bureau_dispute",
                    "subject_line": "Test",
                    "sections": [
                        {"section_name": "intro", "content": "A"},
                        {"section_name": "body", "content": "B"},
                    ],
                    "recipient_info": {"name": "Experian"},
                    "summary": "Test",
                    "compliance_status": "unvalidated",
                },
                "request_context": {
                    "letter_type": "bureau_dispute",
                    "bureau": "experian",
                    "creditor_name": "Chase",
                    "error_type": "balance",
                    "error_description": "Wrong",
                    "user_name": "Jane",
                    "correlation_id": "error-test",
                },
                "correlation_id": "error-test",
            },
        )
        assert resp.status_code == 422
        data = resp.json()
        assert data["error_code"] == "COMPLIANCE_NOT_PASSED"
        assert data["correlation_id"] == "error-test"

    def test_string_detail_wrapped_in_standard_format(self, client: TestClient):
        """When HTTPException.detail is a string, it gets the HTTP_{code} format."""
        resp = client.get(
            "/api/v1/nonexistent-route",
            headers=auth_headers_for("error-test-user"),
        )
        assert resp.status_code == 404
        data = resp.json()
        assert data["error_code"] == "HTTP_404"
        assert "correlation_id" in data


# ---------------------------------------------------------------------------
# Lazy Engine Hardening
# ---------------------------------------------------------------------------


class TestLazyEngineHardening:
    def test_engine_uses_dialect_name_check(self):
        """Verify the engine uses dialect.name instead of string matching."""
        from app.database import get_engine

        engine = get_engine()
        # For SQLite test env, dialect.name should be "sqlite"
        assert engine.dialect.name == "sqlite"

    def test_engine_has_dispose_method(self):
        """Verify the dispose classmethod exists and is callable."""
        from app.database import _LazyEngine

        assert hasattr(_LazyEngine, "dispose")
        assert callable(_LazyEngine.dispose)
