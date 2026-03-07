"""Integration test: full Phase 2-4 user journey.

Exercises the complete lifecycle from dispute resolution through
diagnostic analysis and product recommendations. Requires Docker
PostgreSQL (docker-compose up).
"""

import json
import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import text

from app.models.audit import ActorType
from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
from app.services.workflow import DisputeWorkflowService


class TestCrossPhaseJourney:
    """Phase 2-4 user journey: dispute -> diagnostic -> recommendations -> outcome."""

    @pytest.fixture()
    def journey_session(self, docker_app_engine):
        """App-role session for cross-phase journey (RLS-scoped)."""
        from sqlalchemy.orm import sessionmaker

        factory = sessionmaker(bind=docker_app_engine, autocommit=False, autoflush=False)
        session = factory()
        yield session
        session.rollback()
        session.close()

    def test_dispute_to_diagnostic_journey(self, journey_session):
        """Full lifecycle: dispute resolution -> accounts/scores -> diagnostic -> recommendations -> outcome."""
        from app.database import set_rls_user

        user_id = f"journey_user_{uuid.uuid4().hex[:8]}"
        db = journey_session
        set_rls_user(db, user_id)

        # -----------------------------------------------------------
        # Phase 2: Create and resolve a dispute
        # -----------------------------------------------------------
        dispute_id = uuid.uuid4()
        instance_id = uuid.uuid4()

        dispute = Dispute(
            id=dispute_id,
            user_id=user_id,
            error_type="late_payment",
            description="Journey test: dispute late payment",
        )
        db.add(dispute)
        db.flush()

        instance = DisputeInstance(
            id=instance_id,
            dispute_id=dispute_id,
            user_id=user_id,
            bureau=Bureau.EXPERIAN,
            current_state=DisputeStatus.IDENTIFIED,
            creditor_name="Journey Test Bank",
            account_number_last4="1234",
            reported_balance=5000.0,
        )
        db.add(instance)
        db.flush()

        # Walk dispute through state machine to resolved_success
        service = DisputeWorkflowService()

        transitions = [
            "begin_evidence",
            "draft_letter",
            "send_letter",
            "confirm_dispatch",
            "receive_response",
            "resolve_success",
        ]
        for trigger in transitions:
            actor_type = ActorType.SYSTEM if trigger == "receive_response" else ActorType.USER
            actor_id = "system:bureau" if trigger == "receive_response" else user_id
            service.apply_transition(
                instance=instance,
                trigger=trigger,
                actor_type=actor_type,
                actor_id=actor_id,
                db=db,
            )

        assert instance.current_state == DisputeStatus.RESOLVED_SUCCESS

        # -----------------------------------------------------------
        # Phase 3: Add accounts + scores (pre-requisites for diagnostic)
        # -----------------------------------------------------------
        # Insert user record for Phase 3+ tables (users table separate from disputes)
        db.execute(
            text(
                "INSERT INTO users (user_id, created_at, updated_at) "
                "VALUES (:uid, now(), now()) ON CONFLICT (user_id) DO NOTHING"
            ),
            {"uid": user_id},
        )
        db.flush()

        # Add credit accounts
        acct_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO accounts (id, user_id, creditor_name, account_type, "
                "current_balance, credit_limit, date_opened, "
                "late_payments_30, late_payments_60, late_payments_90, is_authorized_user, "
                "created_at, updated_at) "
                "VALUES (:id, :uid, 'Journey Bank Card', 'CREDIT_CARD', "
                "2500, 10000, '2021-06-01', 0, 0, 0, false, now(), now())"
            ),
            {"id": acct_id, "uid": user_id},
        )

        # Add a score
        score_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO scores (id, user_id, bureau, scoring_model, score_value, "
                "source, created_at, updated_at) "
                "VALUES (:id, :uid, 'experian', 'FICO_8', 710, 'MANUAL_ENTRY', now(), now())"
            ),
            {"id": score_id, "uid": user_id},
        )
        db.flush()

        # -----------------------------------------------------------
        # Phase 4: Generate diagnostic (5 factors)
        # -----------------------------------------------------------
        from app.services.credit_diagnostic import generate_diagnostic

        report = generate_diagnostic(
            user_id=user_id, db=db
        )
        assert len(report.factors) == 5
        factor_names = {f.factor_name for f in report.factors}
        assert factor_names == {
            "payment_history", "utilization", "credit_age", "credit_mix", "inquiries"
        }

        # -----------------------------------------------------------
        # Phase 4: Seed product + get recommendations
        # -----------------------------------------------------------
        product_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO products (id, issuer, product_name, product_type, category, "
                "data_confidence, annual_fee, is_active, min_fico_score, "
                "created_at, updated_at) "
                "VALUES (:id, 'JourneyBank', 'Journey Card', 'CREDIT_CARD', 'CASH_BACK', "
                "'COMMUNITY', 0, true, 650, now(), now())"
            ),
            {"id": product_id},
        )
        db.flush()

        from app.services.approval_matching import get_recommendations

        recs = get_recommendations(
            user_id=user_id, db=db
        )
        assert recs is not None
        assert len(recs) >= 1
        assert any(r.product.id == product_id for r in recs)

        # -----------------------------------------------------------
        # Phase 4: Report outcome (approved)
        # -----------------------------------------------------------
        outcome_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO product_outcomes "
                "(id, user_id, product_id, outcome, reported_at, created_at, updated_at) "
                "VALUES (:id, :uid, :pid, 'approved', now(), now(), now())"
            ),
            {"id": outcome_id, "uid": user_id, "pid": product_id},
        )
        db.flush()

        # Verify outcome exists and is correct
        row = db.execute(
            text("SELECT outcome FROM product_outcomes WHERE id = :id"),
            {"id": outcome_id},
        ).fetchone()
        assert row is not None
        assert row[0] == "approved"

        # Full chain verified: dispute -> score -> diagnostic -> recommendation -> outcome
