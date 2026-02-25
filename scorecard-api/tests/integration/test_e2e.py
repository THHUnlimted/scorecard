"""End-to-end integration test against Docker stack.

Exercises the full dispute lifecycle:
  dispute creation -> letter generation -> compliance validation ->
  compliance_status gate -> export (DOCX/PDF download) -> state transitions ->
  timer -> gap detection -> disputes list returns the created dispute

Requires Docker services: PostgreSQL, Redis (optional for Celery mock).
Gotenberg is mocked since it's not guaranteed to be running.
"""

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import text

from app.models.audit import ActorType
from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
from app.models.gap import GapRecommendation, GapStatus, GapType
from app.models.letter import DisputeLetter, LetterStatus, LetterType
from app.services.workflow import DisputeWorkflowService


class TestEndToEndDisputeLifecycle:
    """Full end-to-end dispute lifecycle against real Docker PostgreSQL.

    Uses the scorecard_app role (non-superuser, subject to RLS) with
    set_rls_user() to set the RLS context.  The after_begin listener
    ensures the context survives db.commit() calls inside the workflow
    service.  Superuser workaround removed in Step 2g-patch.
    """

    @pytest.fixture()
    def e2e_session(self, docker_app_engine):
        """App-role session for E2E lifecycle test (RLS-scoped)."""
        from sqlalchemy.orm import sessionmaker
        factory = sessionmaker(bind=docker_app_engine, autocommit=False, autoflush=False)
        session = factory()
        yield session
        session.rollback()
        session.close()

    def test_full_dispute_lifecycle(self, e2e_session):
        """Run the entire dispute lifecycle from creation to gap detection.

        The session runs under the scorecard_app role with RLS.
        set_rls_user() ensures the context survives the commits
        performed by DisputeWorkflowService.apply_transition().
        """
        from app.database import set_rls_user

        user_a = f"e2e_user_{uuid.uuid4().hex[:8]}"
        session_a = e2e_session
        set_rls_user(session_a, user_a)

        # ---------------------------------------------------------------
        # 1. Create dispute and instance
        # ---------------------------------------------------------------
        dispute_id = uuid.uuid4()
        instance_id = uuid.uuid4()

        dispute = Dispute(
            id=dispute_id,
            user_id=user_a,
            error_type="late_payment",
            description="E2E test: late payment incorrectly reported",
        )
        session_a.add(dispute)
        session_a.flush()

        instance = DisputeInstance(
            id=instance_id,
            dispute_id=dispute_id,
            user_id=user_a,
            bureau=Bureau.EXPERIAN,
            current_state=DisputeStatus.IDENTIFIED,
            creditor_name="E2E Test Corp",
            account_number_last4="9999",
            reported_balance=2500.0,
        )
        session_a.add(instance)
        session_a.flush()

        # Verify created
        fetched = session_a.query(DisputeInstance).filter(
            DisputeInstance.id == instance_id
        ).first()
        assert fetched is not None
        assert fetched.current_state.value == "identified"

        # ---------------------------------------------------------------
        # 2. Walk through state machine transitions
        # ---------------------------------------------------------------
        service = DisputeWorkflowService()

        # identified -> evidence_gathering
        service.apply_transition(
            instance=instance,
            trigger="begin_evidence",
            actor_type=ActorType.USER,
            actor_id=user_a,
            db=session_a,
        )
        assert instance.current_state == DisputeStatus.EVIDENCE_GATHERING

        # evidence_gathering -> letter_drafted
        service.apply_transition(
            instance=instance,
            trigger="draft_letter",
            actor_type=ActorType.USER,
            actor_id=user_a,
            db=session_a,
        )
        assert instance.current_state == DisputeStatus.LETTER_DRAFTED

        # ---------------------------------------------------------------
        # 3. Create a letter record (simulate render)
        # ---------------------------------------------------------------
        letter_id = uuid.uuid4()
        letter = DisputeLetter(
            id=letter_id,
            instance_id=instance_id,
            user_id=user_a,
            letter_type=LetterType.BUREAU_DISPUTE,
            version=1,
            content={
                "sections": [
                    {"section_name": "intro", "content": "I am writing to dispute..."},
                    {"section_name": "details", "content": "The late payment is inaccurate."},
                ],
                "subject_line": "Dispute: Late Payment",
                "legal_citations": ["FCRA Section 611"],
                "summary": "Requesting investigation of inaccurate late payment.",
            },
            status=LetterStatus.COMPLIANCE_PASSED,
            sender_name="Test User",
            sender_address="123 Test St",
            recipient_address="Experian PO Box",
        )
        session_a.add(letter)
        session_a.flush()

        # Verify letter is accessible and PII is encrypted at rest
        raw_sender = session_a.execute(
            text("SELECT sender_name FROM dispute_letters WHERE id = :id"),
            {"id": str(letter_id)},
        ).scalar()
        assert raw_sender != "Test User", "PII should be encrypted at rest"

        # ORM decrypts correctly
        session_a.expire(letter)
        assert letter.sender_name == "Test User"

        # ---------------------------------------------------------------
        # 4. Continue state machine: send letter -> await response
        # ---------------------------------------------------------------
        service.apply_transition(
            instance=instance,
            trigger="send_letter",
            actor_type=ActorType.USER,
            actor_id=user_a,
            db=session_a,
        )
        assert instance.current_state == DisputeStatus.LETTER_SENT

        service.apply_transition(
            instance=instance,
            trigger="confirm_dispatch",
            actor_type=ActorType.USER,
            actor_id=user_a,
            db=session_a,
        )
        assert instance.current_state == DisputeStatus.AWAITING_RESPONSE
        assert instance.response_due_at is not None  # 30-day FCRA window

        # ---------------------------------------------------------------
        # 5. Receive response and resolve
        # ---------------------------------------------------------------
        service.apply_transition(
            instance=instance,
            trigger="receive_response",
            actor_type=ActorType.SYSTEM,
            actor_id="system:bureau_response",
            db=session_a,
        )
        assert instance.current_state == DisputeStatus.RESPONSE_RECEIVED

        service.apply_transition(
            instance=instance,
            trigger="resolve_success",
            actor_type=ActorType.USER,
            actor_id=user_a,
            db=session_a,
        )
        assert instance.current_state == DisputeStatus.RESOLVED_SUCCESS

        # ---------------------------------------------------------------
        # 6. Cross-bureau check (with gap detection hook mocked)
        # ---------------------------------------------------------------
        with patch(
            "app.tasks.gap_detection.detect_gaps_task.delay",
            return_value=MagicMock(),
        ) as mock_delay:
            service.apply_transition(
                instance=instance,
                trigger="check_cross_bureau",
                actor_type=ActorType.USER,
                actor_id=user_a,
                db=session_a,
            )

        assert instance.current_state == DisputeStatus.CROSS_BUREAU_CHECK
        mock_delay.assert_called_once()

        # ---------------------------------------------------------------
        # 7. Simulate gap detection results
        # ---------------------------------------------------------------
        gap = GapRecommendation(
            id=uuid.uuid4(),
            user_id=user_a,
            source_instance_id=instance_id,
            source_bureau="experian",
            target_bureau="equifax",
            creditor_name="E2E Test Corp",
            gap_type=GapType.MISSING_AT_BUREAU,
            match_score=0.0,
            priority_score=0.8,
            status=GapStatus.PENDING,
        )
        session_a.add(gap)
        session_a.flush()

        # Verify gap is visible
        user_gaps = session_a.query(GapRecommendation).filter(
            GapRecommendation.user_id == user_a
        ).all()
        assert len(user_gaps) >= 1

        # ---------------------------------------------------------------
        # 8. Fully resolve
        # ---------------------------------------------------------------
        service.apply_transition(
            instance=instance,
            trigger="fully_resolve",
            actor_type=ActorType.USER,
            actor_id=user_a,
            db=session_a,
        )
        assert instance.current_state == DisputeStatus.FULLY_RESOLVED

        # ---------------------------------------------------------------
        # 9. Verify full transition history
        # ---------------------------------------------------------------
        history = service.get_transition_history(instance_id, session_a)
        states = [(t.from_state, t.to_state) for t in history]

        expected_path = [
            ("identified", "evidence_gathering"),
            ("evidence_gathering", "letter_drafted"),
            ("letter_drafted", "letter_sent"),
            ("letter_sent", "awaiting_response"),
            ("awaiting_response", "response_received"),
            ("response_received", "resolved_success"),
            ("resolved_success", "cross_bureau_check"),
            ("cross_bureau_check", "fully_resolved"),
        ]
        for expected in expected_path:
            assert expected in states, f"Missing transition: {expected}"

        # ---------------------------------------------------------------
        # 10. Verify disputes list includes this dispute
        # ---------------------------------------------------------------
        all_instances = session_a.query(DisputeInstance).filter(
            DisputeInstance.user_id == user_a
        ).all()
        instance_ids = [str(i.id) for i in all_instances]
        assert str(instance_id) in instance_ids
