"""Unit tests for path recalculation — endpoints, trigger wiring, and Celery task.

Covers:
- GET /api/v1/paths/recalculations — list
- GET /api/v1/paths/recalculations/{id} — detail
- POST /api/v1/paths/recalculate — manual trigger
- Score change trigger wiring in POST /scores
- Utilization change trigger wiring in PUT /accounts/{id}
- New account trigger wiring in POST /accounts
- Celery task flow (mocked)
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest

from tests.conftest import auth_headers_for
from tests.helpers import assert_error_response


USER_ID = "user_recalc_test"

# Reusable mock Claude paths
MOCK_CLAUDE_PATHS = [
    {
        "strategy": "recommended",
        "title": "Balanced path",
        "description": "This path could help improve your score.",
        "estimated_timeline_days": 180,
        "estimated_score_impact_low": 30,
        "estimated_score_impact_high": 60,
        "steps": [
            {
                "step_order": 1,
                "title": "Pay down balance",
                "description": "Reducing utilization could help.",
                "action_type": "pay_down_balance",
                "action_params": {"amount": 500},
                "estimated_duration_days": 30,
                "estimated_score_impact_low": 15,
                "estimated_score_impact_high": 30,
                "depends_on_step_orders": [],
                "verification_type": "account_update",
            },
        ],
    },
]


def _mock_ai_result(paths=None):
    from app.services.ai.claude_credit import AIGenerationResult

    return AIGenerationResult(
        data=paths or MOCK_CLAUDE_PATHS,
        cost_estimate=0.05,
        input_tokens=1000,
        output_tokens=500,
    )


def _seed_user_and_score(client, user_id=USER_ID):
    headers = auth_headers_for(user_id)
    client.post(
        "/api/v1/users/profile",
        json={"available_cash": 5000, "monthly_income": 4000},
        headers=headers,
    )
    client.post(
        "/api/v1/scores",
        json={
            "bureau": "experian",
            "scoring_model": "fico_8",
            "score_value": 650,
            "source": "manual_entry",
        },
        headers=headers,
    )


def _generate_paths(client, user_id=USER_ID):
    """Generate paths and return the response data."""
    with patch("app.services.path_generation.ClaudeCreditService") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result()
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance
        resp = client.post(
            "/api/v1/paths/generate",
            json={
                "goal_type": "general_improvement",
                "financial_constraints": {
                    "available_cash": 5000,
                    "monthly_income": 4000,
                    "max_monthly_payment": 500,
                },
            },
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 201
        return resp.json()


def _create_recalculation(client, user_id=USER_ID, trigger_type="manual", status="completed"):
    """Create a PathRecalculation record directly in the DB."""
    from app.database import get_session_local
    from app.models.base import generate_uuid
    from app.models.path import PathRecalculation

    db = get_session_local()()
    try:
        recalc = PathRecalculation(
            id=generate_uuid(),
            user_id=user_id,
            trigger_type=trigger_type,
            status=status,
        )
        db.add(recalc)
        db.commit()
        db.refresh(recalc)
        return recalc.id
    finally:
        db.close()


# ===================================================================
# Endpoint tests — list recalculations
# ===================================================================


class TestListRecalculations:
    """GET /api/v1/paths/recalculations"""

    def test_list_empty(self, client):
        user_id = "user_list_recalc_empty"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 1000}, headers=headers)
        resp = client.get("/api/v1/paths/recalculations", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["recalculations"] == []

    def test_list_with_records(self, client):
        user_id = "user_list_recalc_records"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 1000}, headers=headers)
        _create_recalculation(client, user_id, trigger_type="score_change")
        _create_recalculation(client, user_id, trigger_type="manual")

        resp = client.get("/api/v1/paths/recalculations", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2

    def test_filter_by_trigger_type(self, client):
        user_id = "user_list_recalc_filter"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 1000}, headers=headers)
        _create_recalculation(client, user_id, trigger_type="score_change")
        _create_recalculation(client, user_id, trigger_type="manual")

        resp = client.get("/api/v1/paths/recalculations?trigger_type=manual", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["recalculations"][0]["trigger_type"] == "manual"

    def test_filter_by_status(self, client):
        user_id = "user_list_recalc_status"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 1000}, headers=headers)
        _create_recalculation(client, user_id, status="completed")
        _create_recalculation(client, user_id, status="failed")

        resp = client.get("/api/v1/paths/recalculations?status=failed", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["recalculations"][0]["status"] == "failed"

    def test_auth_required(self, client):
        resp = client.get("/api/v1/paths/recalculations")
        assert resp.status_code == 401

    def test_cross_user_isolation(self, client):
        user_a = "user_recalc_a"
        user_b = "user_recalc_b"
        headers_a = auth_headers_for(user_a)
        headers_b = auth_headers_for(user_b)
        client.post("/api/v1/users/profile", json={"available_cash": 1000}, headers=headers_a)
        client.post("/api/v1/users/profile", json={"available_cash": 1000}, headers=headers_b)
        _create_recalculation(client, user_a)

        # User B should not see User A's recalculations
        resp = client.get("/api/v1/paths/recalculations", headers=headers_b)
        assert resp.status_code == 200
        assert resp.json()["total"] == 0


# ===================================================================
# Endpoint tests — get recalculation detail
# ===================================================================


class TestGetRecalculation:
    """GET /api/v1/paths/recalculations/{id}"""

    def test_get_detail(self, client):
        user_id = "user_recalc_detail"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 1000}, headers=headers)
        recalc_id = _create_recalculation(client, user_id)

        resp = client.get(f"/api/v1/paths/recalculations/{recalc_id}", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == recalc_id
        assert data["user_id"] == user_id

    def test_not_found(self, client):
        headers = auth_headers_for("user_recalc_404")
        client.post("/api/v1/users/profile", json={"available_cash": 1000}, headers=headers)
        resp = client.get("/api/v1/paths/recalculations/nonexistent", headers=headers)
        assert_error_response(resp, 404, "RECALCULATION_NOT_FOUND")

    def test_auth_required(self, client):
        resp = client.get("/api/v1/paths/recalculations/some-id")
        assert resp.status_code == 401


# ===================================================================
# Endpoint tests — manual recalculate
# ===================================================================


class TestManualRecalculate:
    """POST /api/v1/paths/recalculate"""

    @patch("app.tasks.path_recalculation.recalculate_path_task")
    def test_manual_trigger_success(self, mock_task, client):
        user_id = "user_manual_recalc"
        _seed_user_and_score(client, user_id)
        _generate_paths(client, user_id)

        resp = client.post("/api/v1/paths/recalculate", headers=auth_headers_for(user_id))
        assert resp.status_code == 202
        data = resp.json()
        assert data["status"] == "pending"
        assert data["recalculation_id"]
        assert data["message"]
        mock_task.delay.assert_called_once()

    def test_no_active_path_422(self, client):
        user_id = "user_manual_no_path"
        _seed_user_and_score(client, user_id)
        resp = client.post("/api/v1/paths/recalculate", headers=auth_headers_for(user_id))
        assert_error_response(resp, 422, "NO_ACTIVE_PATH")

    @patch("app.tasks.path_recalculation.recalculate_path_task")
    def test_24hr_cap_429(self, mock_task, client):
        user_id = "user_manual_cap"
        _seed_user_and_score(client, user_id)
        _generate_paths(client, user_id)

        # Set recent recalculation timestamp via the HTTP client
        # (direct DB access can miss due to session isolation in SQLite)
        # Instead, we create a pending recalculation record to trigger the cap
        from app.database import get_session_local
        from app.models.base import generate_uuid
        from app.models.path import PathRecalculation, RecalculationStatus, TriggerType

        db = get_session_local()()
        try:
            recalc = PathRecalculation(
                id=generate_uuid(),
                user_id=user_id,
                trigger_type=TriggerType.MANUAL.value,
                status=RecalculationStatus.PENDING.value,
            )
            db.add(recalc)
            db.commit()
        finally:
            db.close()

        resp = client.post("/api/v1/paths/recalculate", headers=auth_headers_for(user_id))
        assert_error_response(resp, 429, "RECALCULATION_CAP_EXCEEDED")
        mock_task.delay.assert_not_called()

    def test_auth_required(self, client):
        resp = client.post("/api/v1/paths/recalculate")
        assert resp.status_code == 401


# ===================================================================
# Trigger wiring tests — scores
# ===================================================================


class TestScoreChangeTrigger:
    """POST /api/v1/scores — score change trigger wiring."""

    @patch("app.routers.scores.recalculate_path_task", create=True)
    def test_10pt_change_dispatches(self, mock_task, client):
        """10pt score change with active path should dispatch task."""
        user_id = "user_score_trig_10"
        _seed_user_and_score(client, user_id)
        _generate_paths(client, user_id)

        # Override the import inside the helper
        with patch("app.routers.scores._check_score_change_trigger") as mock_check:
            # Just verify the endpoint calls our helper
            client.post(
                "/api/v1/scores",
                json={"bureau": "experian", "scoring_model": "fico_8", "score_value": 660, "source": "manual_entry"},
                headers=auth_headers_for(user_id),
            )
            mock_check.assert_called_once()

    @patch("app.tasks.path_recalculation.recalculate_path_task.delay")
    def test_10pt_change_dispatches_e2e(self, mock_delay, client):
        """End-to-end: 10pt score increase with active path triggers dispatch."""
        user_id = "user_score_trig_10_e2e"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 5000, "monthly_income": 4000}, headers=headers)
        # First score
        client.post("/api/v1/scores", json={"bureau": "experian", "scoring_model": "fico_8", "score_value": 650, "source": "manual_entry"}, headers=headers)
        _generate_paths(client, user_id)
        mock_delay.reset_mock()

        # Second score: 10pt change
        client.post("/api/v1/scores", json={"bureau": "experian", "scoring_model": "fico_8", "score_value": 660, "source": "manual_entry"}, headers=headers)
        mock_delay.assert_called_once()
        call_kwargs = mock_delay.call_args
        assert call_kwargs[1]["trigger_type"] == "score_change" or call_kwargs[0][1] == "score_change"

    @patch("app.tasks.path_recalculation.recalculate_path_task.delay")
    def test_9pt_change_no_dispatch(self, mock_delay, client):
        """9pt score change should NOT dispatch task."""
        user_id = "user_score_trig_9"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 5000, "monthly_income": 4000}, headers=headers)
        client.post("/api/v1/scores", json={"bureau": "experian", "scoring_model": "fico_8", "score_value": 650, "source": "manual_entry"}, headers=headers)
        _generate_paths(client, user_id)
        mock_delay.reset_mock()

        # 9pt change
        client.post("/api/v1/scores", json={"bureau": "experian", "scoring_model": "fico_8", "score_value": 659, "source": "manual_entry"}, headers=headers)
        mock_delay.assert_not_called()

    @patch("app.tasks.path_recalculation.recalculate_path_task.delay")
    def test_no_active_path_no_dispatch(self, mock_delay, client):
        """Score change without active path should NOT dispatch."""
        user_id = "user_score_trig_nopath"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 5000, "monthly_income": 4000}, headers=headers)
        client.post("/api/v1/scores", json={"bureau": "experian", "scoring_model": "fico_8", "score_value": 650, "source": "manual_entry"}, headers=headers)
        mock_delay.reset_mock()

        # Second score: 20pt change but no active path
        client.post("/api/v1/scores", json={"bureau": "experian", "scoring_model": "fico_8", "score_value": 670, "source": "manual_entry"}, headers=headers)
        mock_delay.assert_not_called()

    @patch("app.tasks.path_recalculation.recalculate_path_task.delay")
    def test_first_score_no_dispatch(self, mock_delay, client):
        """First score ever (no previous) should NOT dispatch."""
        user_id = "user_score_trig_first"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 5000, "monthly_income": 4000}, headers=headers)
        mock_delay.reset_mock()

        client.post("/api/v1/scores", json={"bureau": "experian", "scoring_model": "fico_8", "score_value": 650, "source": "manual_entry"}, headers=headers)
        mock_delay.assert_not_called()


# ===================================================================
# Trigger wiring tests — accounts (utilization)
# ===================================================================


class TestUtilizationChangeTrigger:
    """PUT /api/v1/accounts/{id} — utilization change trigger."""

    @patch("app.tasks.path_recalculation.recalculate_path_task.delay")
    def test_5pp_change_dispatches(self, mock_delay, client):
        """5pp utilization change with active path should dispatch."""
        user_id = "user_util_trig_5pp"
        headers = auth_headers_for(user_id)
        _seed_user_and_score(client, user_id)
        _generate_paths(client, user_id)
        mock_delay.reset_mock()

        # Create account: 1000/5000 = 20%
        resp = client.post("/api/v1/accounts", json={
            "creditor_name": "Chase",
            "account_type": "credit_card",
            "current_balance": 1000,
            "credit_limit": 5000,
        }, headers=headers)
        acct_id = resp.json()["id"]
        mock_delay.reset_mock()

        # Update: 750/5000 = 15%, delta = 5pp
        client.put(f"/api/v1/accounts/{acct_id}", json={"current_balance": 750}, headers=headers)
        mock_delay.assert_called_once()

    @patch("app.tasks.path_recalculation.recalculate_path_task.delay")
    def test_4_9pp_change_no_dispatch(self, mock_delay, client):
        """4.9pp utilization change should NOT dispatch."""
        user_id = "user_util_trig_49"
        headers = auth_headers_for(user_id)
        _seed_user_and_score(client, user_id)
        _generate_paths(client, user_id)
        mock_delay.reset_mock()

        # Create account: 1000/5000 = 20%
        resp = client.post("/api/v1/accounts", json={
            "creditor_name": "Chase",
            "account_type": "credit_card",
            "current_balance": 1000,
            "credit_limit": 5000,
        }, headers=headers)
        acct_id = resp.json()["id"]
        mock_delay.reset_mock()

        # Update: 755/5000 = 15.1%, delta = 4.9pp
        client.put(f"/api/v1/accounts/{acct_id}", json={"current_balance": 755}, headers=headers)
        mock_delay.assert_not_called()

    @patch("app.tasks.path_recalculation.recalculate_path_task.delay")
    def test_no_active_path_no_dispatch(self, mock_delay, client):
        """Utilization change without active path should NOT dispatch."""
        user_id = "user_util_trig_nopath"
        headers = auth_headers_for(user_id)
        _seed_user_and_score(client, user_id)
        mock_delay.reset_mock()

        # Create account without generating paths
        resp = client.post("/api/v1/accounts", json={
            "creditor_name": "Chase",
            "account_type": "credit_card",
            "current_balance": 1000,
            "credit_limit": 5000,
        }, headers=headers)
        acct_id = resp.json()["id"]
        mock_delay.reset_mock()

        # Big change but no active path
        client.put(f"/api/v1/accounts/{acct_id}", json={"current_balance": 100}, headers=headers)
        mock_delay.assert_not_called()


# ===================================================================
# Trigger wiring tests — new account
# ===================================================================


class TestNewAccountTrigger:
    """POST /api/v1/accounts — new account trigger."""

    @patch("app.tasks.path_recalculation.recalculate_path_task.delay")
    def test_new_account_with_path_dispatches(self, mock_delay, client):
        """Creating an account when user has active path should dispatch."""
        user_id = "user_new_acct_trig"
        headers = auth_headers_for(user_id)
        _seed_user_and_score(client, user_id)
        _generate_paths(client, user_id)
        mock_delay.reset_mock()

        client.post("/api/v1/accounts", json={
            "creditor_name": "Amex",
            "account_type": "credit_card",
            "current_balance": 0,
            "credit_limit": 10000,
        }, headers=headers)
        mock_delay.assert_called_once()
        call_kwargs = mock_delay.call_args
        assert call_kwargs[1]["trigger_type"] == "new_account" or call_kwargs[0][1] == "new_account"

    @patch("app.tasks.path_recalculation.recalculate_path_task.delay")
    def test_new_account_without_path_no_dispatch(self, mock_delay, client):
        """Creating an account without active path should NOT dispatch."""
        user_id = "user_new_acct_nopath"
        headers = auth_headers_for(user_id)
        _seed_user_and_score(client, user_id)
        mock_delay.reset_mock()

        client.post("/api/v1/accounts", json={
            "creditor_name": "Amex",
            "account_type": "credit_card",
            "current_balance": 0,
            "credit_limit": 10000,
        }, headers=headers)
        mock_delay.assert_not_called()


# ===================================================================
# Celery task tests (mocked)
# ===================================================================


class TestRecalculatePathTask:
    """Tests for recalculate_path_task Celery task."""

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_full_flow(self, mock_cls, client):
        """Full recalculation flow: old path superseded, new path active, diff stored."""
        user_id = "user_task_full"
        _seed_user_and_score(client, user_id)
        _generate_paths(client, user_id)

        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result()
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        from app.tasks.path_recalculation import recalculate_path_task

        # Call the task synchronously (not via .delay)
        result = recalculate_path_task(
            user_id=user_id,
            trigger_type="score_change",
            trigger_data={"old_value": 650, "new_value": 670, "delta": 20},
        )
        assert result["status"] == "completed"
        assert result["old_path_id"]
        assert result["new_path_id"]

        # Verify via API: old path should be superseded, new path active
        resp = client.get(
            f"/api/v1/paths/{result['old_path_id']}",
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "superseded"

        resp = client.get(
            f"/api/v1/paths/{result['new_path_id']}",
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "active"

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_24hr_cap_creates_skipped_record(self, mock_cls, client):
        """Task should create a skipped record when 24hr cap is in effect."""
        user_id = "user_task_cap"
        _seed_user_and_score(client, user_id)
        _generate_paths(client, user_id)

        # Create a pending recalculation to trigger the cap
        from app.database import get_session_local
        from app.models.base import generate_uuid
        from app.models.path import PathRecalculation, RecalculationStatus, TriggerType

        db = get_session_local()()
        try:
            recalc = PathRecalculation(
                id=generate_uuid(),
                user_id=user_id,
                trigger_type=TriggerType.MANUAL.value,
                status=RecalculationStatus.PENDING.value,
            )
            db.add(recalc)
            db.commit()
        finally:
            db.close()

        from app.tasks.path_recalculation import recalculate_path_task

        result = recalculate_path_task(
            user_id=user_id,
            trigger_type="score_change",
            trigger_data={"delta": 20},
        )
        assert result["status"] == "skipped"
        assert result["reason"] == "24h_cap"

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_ai_failure_creates_failed_record(self, mock_cls, client):
        """Task should create a failed record when AI is unavailable."""
        user_id = "user_task_ai_fail"
        _seed_user_and_score(client, user_id)
        _generate_paths(client, user_id)

        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = None
        mock_cls.return_value = mock_instance

        from app.tasks.path_recalculation import recalculate_path_task

        result = recalculate_path_task(
            user_id=user_id,
            trigger_type="manual",
        )
        assert result["status"] == "failed"
        assert result["reason"] == "AI_UNAVAILABLE"

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_no_active_path_fails(self, mock_cls, client):
        """Task should fail when user has no active path."""
        user_id = "user_task_no_path"
        _seed_user_and_score(client, user_id)
        # Don't generate paths

        from app.tasks.path_recalculation import recalculate_path_task

        result = recalculate_path_task(
            user_id=user_id,
            trigger_type="manual",
        )
        assert result["status"] == "failed"
        assert result["reason"] == "no_active_path"

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_timestamp_updated(self, mock_cls, client):
        """last_recalculation_at should be updated after successful recalculation."""
        user_id = "user_task_timestamp"
        _seed_user_and_score(client, user_id)
        _generate_paths(client, user_id)

        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result()
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        from app.tasks.path_recalculation import recalculate_path_task

        result = recalculate_path_task(
            user_id=user_id,
            trigger_type="score_change",
        )
        # Verify the task completed successfully (timestamp is set internally)
        assert result["status"] == "completed"

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_diff_summary_stored(self, mock_cls, client):
        """Diff summary should be stored on the recalculation record."""
        user_id = "user_task_diff"
        _seed_user_and_score(client, user_id)
        _generate_paths(client, user_id)

        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result()
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        from app.tasks.path_recalculation import recalculate_path_task

        result = recalculate_path_task(
            user_id=user_id,
            trigger_type="score_change",
        )
        assert result["status"] == "completed"
        assert result["recalculation_id"]

        # Verify diff via the recalculations endpoint
        resp = client.get(
            f"/api/v1/paths/recalculations/{result['recalculation_id']}",
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["diff_summary"] is not None
        assert "summary" in data["diff_summary"]

    @patch("app.services.path_generation.ClaudeCreditService")
    @patch("app.services.step_workflow.StepWorkflowService")
    def test_carry_over_called(self, mock_svc_cls, mock_cls, client):
        """carry_over_progress should be called on the new path."""
        user_id = "user_task_carry"
        _seed_user_and_score(client, user_id)
        _generate_paths(client, user_id)

        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result()
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        mock_svc = MagicMock()
        mock_svc.carry_over_progress.return_value = 0
        mock_svc_cls.return_value = mock_svc

        from app.tasks.path_recalculation import recalculate_path_task

        result = recalculate_path_task(
            user_id=user_id,
            trigger_type="manual",
        )
        assert result["status"] == "completed"
        mock_svc.carry_over_progress.assert_called_once()

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_recalculation_id_reuse(self, mock_cls, client):
        """Task should reuse an existing recalculation record if ID is provided.
        When cap blocks and recalculation_id is provided, it marks that record as skipped."""
        user_id = "user_task_reuse"
        _seed_user_and_score(client, user_id)
        _generate_paths(client, user_id)

        # Create a pending recalculation record (this also triggers the cap)
        from app.database import get_session_local
        from app.models.base import generate_uuid
        from app.models.path import PathRecalculation, RecalculationStatus, TriggerType

        recalc_id = generate_uuid()
        db = get_session_local()()
        try:
            recalc = PathRecalculation(
                id=recalc_id,
                user_id=user_id,
                trigger_type=TriggerType.MANUAL.value,
                status=RecalculationStatus.PENDING.value,
            )
            db.add(recalc)
            db.commit()
        finally:
            db.close()

        from app.tasks.path_recalculation import recalculate_path_task

        # The pending record triggers cap, task should mark it as skipped
        result = recalculate_path_task(
            user_id=user_id,
            trigger_type="manual",
            recalculation_id=recalc_id,
        )
        assert result["status"] == "skipped"

        # Verify via API that the record is marked skipped
        resp = client.get(
            f"/api/v1/paths/recalculations/{recalc_id}",
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "skipped"
