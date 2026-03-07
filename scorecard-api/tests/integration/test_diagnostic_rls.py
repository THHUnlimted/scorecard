"""Integration tests for diagnostic_results RLS isolation.

Requires Docker PostgreSQL (docker-compose up).
Uses rls_session_pair fixture for cross-user isolation testing.
"""

import json
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import text


def _insert_user(session, user_id):
    """Insert a minimal user record."""
    session.execute(
        text(
            "INSERT INTO users (user_id, created_at, updated_at) "
            "VALUES (:uid, now(), now()) ON CONFLICT (user_id) DO NOTHING"
        ),
        {"uid": user_id},
    )
    session.flush()


def _insert_account(session, user_id, creditor_name="Test Card"):
    """Insert a minimal account record for the user."""
    acct_id = str(uuid.uuid4())
    session.execute(
        text(
            "INSERT INTO accounts (id, user_id, creditor_name, account_type, "
            "late_payments_30, late_payments_60, late_payments_90, is_authorized_user, "
            "created_at, updated_at) "
            "VALUES (:id, :uid, :name, 'credit_card', 0, 0, 0, false, now(), now())"
        ),
        {"id": acct_id, "uid": user_id, "name": creditor_name},
    )
    session.flush()
    return acct_id


def _insert_score(session, user_id, score_value=720):
    """Insert a score record for the user."""
    score_id = str(uuid.uuid4())
    session.execute(
        text(
            "INSERT INTO scores (id, user_id, bureau, scoring_model, score_value, "
            "source, created_at, updated_at) "
            "VALUES (:id, :uid, 'experian', 'fico_8', :val, 'manual_entry', now(), now())"
        ),
        {"id": score_id, "uid": user_id, "val": score_value},
    )
    session.flush()
    return score_id


def _insert_diagnostic(session, user_id, primary_drag="payment_history", score_potential=750):
    """Insert a diagnostic_results record for the user."""
    diag_id = str(uuid.uuid4())
    report_data = json.dumps({
        "factors": [
            {
                "factor_name": "payment_history",
                "weight": 0.35,
                "status": "good",
                "contribution_estimate_low": 0,
                "contribution_estimate_high": 0,
                "specific_items": [],
                "remediation_estimate_low": 0,
                "remediation_estimate_high": 0,
                "recommended_action": "Keep paying on time.",
                "statistical_framing": "Community data.",
                "data_source": "community_data",
            },
            {
                "factor_name": "utilization",
                "weight": 0.30,
                "status": "needs_attention",
                "contribution_estimate_low": -20,
                "contribution_estimate_high": -10,
                "specific_items": [],
                "remediation_estimate_low": 10,
                "remediation_estimate_high": 20,
                "recommended_action": "Pay down balances.",
                "statistical_framing": "Community data.",
                "data_source": "community_data",
            },
            {
                "factor_name": "credit_age",
                "weight": 0.15,
                "status": "good",
                "contribution_estimate_low": 0,
                "contribution_estimate_high": 0,
                "specific_items": [],
                "remediation_estimate_low": 0,
                "remediation_estimate_high": 0,
                "recommended_action": "Keep oldest accounts open.",
                "statistical_framing": "Community data.",
                "data_source": "community_data",
            },
            {
                "factor_name": "credit_mix",
                "weight": 0.10,
                "status": "good",
                "contribution_estimate_low": 0,
                "contribution_estimate_high": 0,
                "specific_items": [],
                "remediation_estimate_low": 0,
                "remediation_estimate_high": 0,
                "recommended_action": "Maintain diverse accounts.",
                "statistical_framing": "Community data.",
                "data_source": "community_data",
            },
            {
                "factor_name": "inquiries",
                "weight": 0.10,
                "status": "good",
                "contribution_estimate_low": 0,
                "contribution_estimate_high": 0,
                "specific_items": [],
                "remediation_estimate_low": 0,
                "remediation_estimate_high": 0,
                "recommended_action": "Limit applications.",
                "statistical_framing": "Community data.",
                "data_source": "community_data",
            },
        ],
        "primary_drag_factor": primary_drag,
        "overall_score_potential": score_potential,
        "ranked_actions": ["Pay down balances.", "Keep paying on time."],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "expires_at": None,
        "snapshot_score": 720,
        "snapshot_utilization": 0.30,
        "snapshot_account_count": 1,
    })
    session.execute(
        text(
            "INSERT INTO diagnostic_results (id, user_id, report_data, "
            "overall_score_potential, primary_drag_factor, staleness_trigger, "
            "generated_at, created_at, updated_at) "
            "VALUES (:id, :uid, CAST(:data AS jsonb), :potential, :drag, 'initial', now(), now(), now())"
        ),
        {
            "id": diag_id,
            "uid": user_id,
            "data": report_data,
            "potential": score_potential,
            "drag": primary_drag,
        },
    )
    session.flush()
    return diag_id


class TestDiagnosticRLS:
    """Integration tests for diagnostic_results RLS policies."""

    def test_user_can_read_own_diagnostic(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        _insert_user(session_a, user_a_id)
        _insert_account(session_a, user_a_id)
        _insert_score(session_a, user_a_id)
        diag_id = _insert_diagnostic(session_a, user_a_id)

        # User A should see their own diagnostic
        count = session_a.execute(
            text("SELECT count(*) FROM diagnostic_results")
        ).scalar()
        assert count == 1

    def test_user_cannot_read_other_users_diagnostic(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        _insert_user(session_a, user_a_id)
        _insert_account(session_a, user_a_id)
        _insert_score(session_a, user_a_id)
        _insert_diagnostic(session_a, user_a_id)

        # User B should NOT see User A's diagnostics
        count = session_b.execute(
            text("SELECT count(*) FROM diagnostic_results")
        ).scalar()
        assert count == 0, f"User B saw {count} diagnostics belonging to User A"

    def test_history_returns_correct_user_only(self, rls_session_pair):
        session_a, session_b, user_a_id, user_b_id = rls_session_pair

        _insert_user(session_a, user_a_id)
        _insert_user(session_b, user_b_id)

        # Insert diagnostics for both users
        _insert_diagnostic(session_a, user_a_id, primary_drag="utilization", score_potential=750)
        _insert_diagnostic(session_b, user_b_id, primary_drag="payment_history", score_potential=700)

        # User A sees only their own
        rows_a = session_a.execute(
            text("SELECT primary_drag_factor FROM diagnostic_results ORDER BY generated_at DESC")
        ).fetchall()
        assert len(rows_a) == 1
        assert rows_a[0][0] == "utilization"

        # User B sees only their own
        rows_b = session_b.execute(
            text("SELECT primary_drag_factor FROM diagnostic_results ORDER BY generated_at DESC")
        ).fetchall()
        assert len(rows_b) == 1
        assert rows_b[0][0] == "payment_history"

    def test_jsonb_report_data_structure(self, rls_session_pair):
        session_a, _, user_a_id, _ = rls_session_pair

        _insert_user(session_a, user_a_id)
        diag_id = _insert_diagnostic(session_a, user_a_id)

        row = session_a.execute(
            text("SELECT report_data FROM diagnostic_results WHERE id = :id"),
            {"id": diag_id},
        ).fetchone()

        report_data = row[0]
        assert isinstance(report_data, dict)
        assert "factors" in report_data
        assert len(report_data["factors"]) == 5
        assert "primary_drag_factor" in report_data
        assert "snapshot_score" in report_data
        assert "snapshot_utilization" in report_data
        assert "snapshot_account_count" in report_data

    def test_insert_allowed_for_app_role(self, rls_session_pair):
        """Verify scorecard_app can INSERT into diagnostic_results."""
        session_a, _, user_a_id, _ = rls_session_pair

        _insert_user(session_a, user_a_id)
        diag_id = _insert_diagnostic(session_a, user_a_id)

        # Verify insertion succeeded
        exists = session_a.execute(
            text("SELECT 1 FROM diagnostic_results WHERE id = :id"),
            {"id": diag_id},
        ).scalar()
        assert exists == 1
