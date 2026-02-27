"""Tests for step workflow API endpoints — start, complete, fail, progress, contingency."""

from unittest.mock import MagicMock, patch

import pytest

from app.services.ai.claude_credit import AIGenerationResult
from tests.conftest import auth_headers_for
from tests.helpers import assert_error_response

# Reuse mock data from test_path_endpoints
MOCK_CLAUDE_PATHS = [
    {
        "strategy": "recommended",
        "title": "Balanced credit improvement path",
        "description": "This path could help improve your score through steady actions.",
        "estimated_timeline_days": 180,
        "estimated_score_impact_low": 30,
        "estimated_score_impact_high": 60,
        "tradeoffs": "May take longer but involves lower risk.",
        "steps": [
            {
                "step_order": 1,
                "title": "Pay down Chase balance",
                "description": "Reducing utilization could improve your score.",
                "action_type": "pay_down_balance",
                "action_params": {"amount": 500, "account_name": "Chase"},
                "estimated_duration_days": 30,
                "estimated_score_impact_low": 15,
                "estimated_score_impact_high": 30,
                "depends_on_step_orders": [],
                "verification_type": "account_update",
            },
            {
                "step_order": 2,
                "title": "Set up autopay",
                "description": "Autopay may help maintain on-time payments.",
                "action_type": "set_up_autopay",
                "action_params": {},
                "estimated_duration_days": 7,
                "estimated_score_impact_low": 5,
                "estimated_score_impact_high": 10,
                "depends_on_step_orders": [1],
                "verification_type": "self_reported",
            },
        ],
    },
    {
        "strategy": "faster",
        "title": "Aggressive score improvement",
        "description": "This faster path could yield quicker results.",
        "estimated_timeline_days": 90,
        "estimated_score_impact_low": 40,
        "estimated_score_impact_high": 80,
        "tradeoffs": "Requires more commitment.",
        "steps": [
            {
                "step_order": 1,
                "title": "Pay down all balances",
                "description": "Aggressive paydown could reduce utilization.",
                "action_type": "pay_down_balance",
                "action_params": {"amount": 800},
                "estimated_duration_days": 14,
                "estimated_score_impact_low": 25,
                "estimated_score_impact_high": 50,
                "depends_on_step_orders": [],
                "verification_type": "account_update",
            },
        ],
    },
    {
        "strategy": "risky",
        "title": "High-risk high-reward approach",
        "description": "This path involves more risk but could yield higher improvements.",
        "estimated_timeline_days": 120,
        "estimated_score_impact_low": 20,
        "estimated_score_impact_high": 100,
        "tradeoffs": "Uncertain outcomes.",
        "steps": [
            {
                "step_order": 1,
                "title": "Become authorized user",
                "description": "Being added to a seasoned account could help.",
                "action_type": "become_authorized_user",
                "action_params": {
                    "contingency": [
                        {"id": "alt1", "title": "Try secured card", "description": "Open a secured credit card instead"},
                    ],
                },
                "estimated_duration_days": 30,
                "estimated_score_impact_low": 10,
                "estimated_score_impact_high": 50,
                "depends_on_step_orders": [],
                "verification_type": "score_check",
            },
        ],
    },
]


def _mock_ai_result(paths):
    return AIGenerationResult(data=paths, cost_estimate=0.05, input_tokens=1000, output_tokens=500)


def _seed_and_generate(client, user_id):
    """Create user, score, and generate paths. Returns the generation response data."""
    headers = auth_headers_for(user_id)
    client.post(
        "/api/v1/users/profile",
        json={"display_name": "Step Test", "available_cash": 5000, "monthly_income": 4000},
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

    with patch("app.services.path_generation.ClaudeCreditService") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result(MOCK_CLAUDE_PATHS)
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
            headers=headers,
        )
        assert resp.status_code == 201
        return resp.json()


class TestStartStep:
    """POST /api/v1/paths/{path_id}/steps/{step_id}/start"""

    def test_start_available_step(self, client):
        user_id = "step_start_ok"
        data = _seed_and_generate(client, user_id)
        rec_path = next(p for p in data["paths"] if p["strategy"] == "recommended")
        step1 = rec_path["steps"][0]
        assert step1["status"] == "available"

        resp = client.post(
            f"/api/v1/paths/{rec_path['id']}/steps/{step1['id']}/start",
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "in_progress"

    def test_start_locked_step_fails(self, client):
        user_id = "step_start_locked"
        data = _seed_and_generate(client, user_id)
        rec_path = next(p for p in data["paths"] if p["strategy"] == "recommended")
        step2 = rec_path["steps"][1]
        assert step2["status"] == "locked"

        resp = client.post(
            f"/api/v1/paths/{rec_path['id']}/steps/{step2['id']}/start",
            headers=auth_headers_for(user_id),
        )
        assert_error_response(resp, 422, "INVALID_TRANSITION")


class TestCompleteStep:
    """POST /api/v1/paths/{path_id}/steps/{step_id}/complete"""

    def test_complete_in_progress_step(self, client):
        user_id = "step_complete_ok"
        data = _seed_and_generate(client, user_id)
        rec_path = next(p for p in data["paths"] if p["strategy"] == "recommended")
        step1 = rec_path["steps"][0]

        # Start first
        client.post(
            f"/api/v1/paths/{rec_path['id']}/steps/{step1['id']}/start",
            headers=auth_headers_for(user_id),
        )

        # Complete
        resp = client.post(
            f"/api/v1/paths/{rec_path['id']}/steps/{step1['id']}/complete",
            json={"verification_notes": "All done"},
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"
        assert resp.json()["completed_at"] is not None
        assert resp.json()["verification_notes"] == "All done"

    def test_complete_available_step_fails(self, client):
        user_id = "step_complete_fail"
        data = _seed_and_generate(client, user_id)
        rec_path = next(p for p in data["paths"] if p["strategy"] == "recommended")
        step1 = rec_path["steps"][0]

        resp = client.post(
            f"/api/v1/paths/{rec_path['id']}/steps/{step1['id']}/complete",
            headers=auth_headers_for(user_id),
        )
        assert_error_response(resp, 422, "INVALID_TRANSITION")


class TestFailStep:
    """POST /api/v1/paths/{path_id}/steps/{step_id}/fail"""

    def test_fail_in_progress_step(self, client):
        user_id = "step_fail_ok"
        data = _seed_and_generate(client, user_id)
        # Use the risky path which has contingency options
        risky_path = next(p for p in data["paths"] if p["strategy"] == "risky")
        step1 = risky_path["steps"][0]

        # Start first
        client.post(
            f"/api/v1/paths/{risky_path['id']}/steps/{step1['id']}/start",
            headers=auth_headers_for(user_id),
        )

        # Fail
        resp = client.post(
            f"/api/v1/paths/{risky_path['id']}/steps/{step1['id']}/fail",
            json={"reason": "Could not find authorized user opportunity"},
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["step"]["status"] == "failed"
        # Should have contingency options
        assert body["contingencies"] is not None
        assert len(body["contingencies"]) == 1
        assert body["contingencies"][0]["id"] == "alt1"

    def test_fail_without_contingencies(self, client):
        user_id = "step_fail_no_cont"
        data = _seed_and_generate(client, user_id)
        rec_path = next(p for p in data["paths"] if p["strategy"] == "recommended")
        step1 = rec_path["steps"][0]

        # Start and fail
        client.post(
            f"/api/v1/paths/{rec_path['id']}/steps/{step1['id']}/start",
            headers=auth_headers_for(user_id),
        )
        resp = client.post(
            f"/api/v1/paths/{rec_path['id']}/steps/{step1['id']}/fail",
            json={"reason": "test"},
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        assert resp.json()["contingencies"] is None


class TestPathProgress:
    """GET /api/v1/paths/{path_id}/progress"""

    def test_progress_response(self, client):
        user_id = "step_progress"
        data = _seed_and_generate(client, user_id)
        rec_path = next(p for p in data["paths"] if p["strategy"] == "recommended")

        resp = client.get(
            f"/api/v1/paths/{rec_path['id']}/progress",
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["total_steps"] == 2
        assert body["available"] == 1
        assert body["locked"] == 1
        assert body["percent_complete"] == 0.0

    def test_progress_not_found(self, client):
        resp = client.get(
            "/api/v1/paths/nonexistent-id/progress",
            headers=auth_headers_for("step_progress_404"),
        )
        assert_error_response(resp, 404, "PATH_NOT_FOUND")


class TestContingencyEndpoint:
    """POST /api/v1/paths/{path_id}/steps/{step_id}/contingency"""

    def test_contingency_on_non_failed_step(self, client):
        user_id = "step_cont_not_failed"
        data = _seed_and_generate(client, user_id)
        rec_path = next(p for p in data["paths"] if p["strategy"] == "recommended")
        step1 = rec_path["steps"][0]

        resp = client.post(
            f"/api/v1/paths/{rec_path['id']}/steps/{step1['id']}/contingency",
            json={"contingency_id": "alt1"},
            headers=auth_headers_for(user_id),
        )
        assert_error_response(resp, 422, "STEP_NOT_FAILED")


class TestInitialStepStatus:
    """Verify that generate endpoint sets correct initial statuses."""

    def test_steps_start_with_correct_status(self, client):
        user_id = "step_init_status"
        data = _seed_and_generate(client, user_id)
        rec_path = next(p for p in data["paths"] if p["strategy"] == "recommended")

        # Step 1 has no deps -> available
        assert rec_path["steps"][0]["status"] == "available"
        # Step 2 depends on step 1 -> locked
        assert rec_path["steps"][1]["status"] == "locked"
