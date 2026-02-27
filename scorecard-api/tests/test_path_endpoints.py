"""Unit tests for credit path endpoints — /api/v1/paths."""

from unittest.mock import MagicMock, patch

import pytest

from app.services.ai.claude_credit import AIGenerationResult
from tests.conftest import auth_headers_for
from tests.helpers import assert_error_response


def _mock_ai_result(paths):
    """Create a mock AIGenerationResult wrapping the given paths list."""
    return AIGenerationResult(data=paths, cost_estimate=0.05, input_tokens=1000, output_tokens=500)

# Standard mock response from Claude — 3 paths with steps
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
        "description": "This faster path could yield quicker results with higher commitment.",
        "estimated_timeline_days": 90,
        "estimated_score_impact_low": 40,
        "estimated_score_impact_high": 80,
        "tradeoffs": "Requires more financial commitment up front.",
        "steps": [
            {
                "step_order": 1,
                "title": "Pay down all balances",
                "description": "Aggressive paydown could significantly reduce utilization.",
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
        "tradeoffs": "Uncertain outcomes. New accounts could temporarily lower score.",
        "steps": [
            {
                "step_order": 1,
                "title": "Become authorized user",
                "description": "Being added to a seasoned account could help your score.",
                "action_type": "become_authorized_user",
                "action_params": {},
                "estimated_duration_days": 30,
                "estimated_score_impact_low": 10,
                "estimated_score_impact_high": 50,
                "depends_on_step_orders": [],
                "verification_type": "score_check",
            },
        ],
    },
]

USER_ID = "user_paths_test"


def _seed_user_and_score(client, user_id=USER_ID):
    """Create a user profile and score so path generation can proceed."""
    headers = auth_headers_for(user_id)
    # Create user
    client.post(
        "/api/v1/users/profile",
        json={"available_cash": 5000, "monthly_income": 4000},
        headers=headers,
    )
    # Create score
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


class TestGeneratePaths:
    """POST /api/v1/paths/generate"""

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_generate_success(self, mock_cls, client):
        _seed_user_and_score(client)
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
            headers=auth_headers_for(USER_ID),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["total"] == 3
        assert len(data["paths"]) == 3
        assert data["generation_group_id"]

        strategies = {p["strategy"] for p in data["paths"]}
        assert strategies == {"recommended", "faster", "risky"}

        # Check steps are present
        rec_path = next(p for p in data["paths"] if p["strategy"] == "recommended")
        assert len(rec_path["steps"]) == 2
        assert rec_path["steps"][0]["step_order"] == 1

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_generate_503_on_ai_failure(self, mock_cls, client):
        _seed_user_and_score(client)
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = None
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
            headers=auth_headers_for(USER_ID),
        )
        assert_error_response(resp, 503, "AI_UNAVAILABLE")

    def test_invalid_goal_type(self, client):
        _seed_user_and_score(client)
        resp = client.post(
            "/api/v1/paths/generate",
            json={
                "goal_type": "invalid_goal",
                "financial_constraints": {
                    "available_cash": 5000,
                    "monthly_income": 4000,
                    "max_monthly_payment": 500,
                },
            },
            headers=auth_headers_for(USER_ID),
        )
        assert_error_response(resp, 422, "INVALID_GOAL_TYPE")

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_no_scores_422(self, mock_cls, client):
        """User with no scores should get 422."""
        user_id = "user_no_scores_path"
        headers = auth_headers_for(user_id)
        # Create user but no scores
        client.post(
            "/api/v1/users/profile",
            json={"available_cash": 5000, "monthly_income": 4000},
            headers=headers,
        )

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
        assert_error_response(resp, 422, "NO_SCORES")

    def test_auth_required(self, client):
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
        )
        assert resp.status_code == 401


class TestListPaths:
    """GET /api/v1/paths"""

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_list_paths(self, mock_cls, client):
        user_id = "user_list_paths"
        _seed_user_and_score(client, user_id)
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result(MOCK_CLAUDE_PATHS)
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        # Generate paths first
        client.post(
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

        # List paths
        resp = client.get("/api/v1/paths", headers=auth_headers_for(user_id))
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 3

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_list_paths_filter_by_status(self, mock_cls, client):
        user_id = "user_list_paths_filter"
        _seed_user_and_score(client, user_id)
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result(MOCK_CLAUDE_PATHS)
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        client.post(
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

        resp = client.get("/api/v1/paths?status=active", headers=auth_headers_for(user_id))
        assert resp.status_code == 200
        for p in resp.json()["paths"]:
            assert p["status"] == "active"

    def test_list_paths_auth_required(self, client):
        resp = client.get("/api/v1/paths")
        assert resp.status_code == 401

    def test_cross_user_isolation(self, client):
        """User B should not see User A's paths."""
        resp = client.get(
            "/api/v1/paths",
            headers=auth_headers_for("user_isolation_b"),
        )
        assert resp.status_code == 200
        # User B should see 0 paths (no paths created for this user)
        assert resp.json()["total"] == 0


class TestGetPath:
    """GET /api/v1/paths/{path_id}"""

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_get_path_detail(self, mock_cls, client):
        user_id = "user_get_path"
        _seed_user_and_score(client, user_id)
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result(MOCK_CLAUDE_PATHS)
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        gen_resp = client.post(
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
        path_id = gen_resp.json()["paths"][0]["id"]

        resp = client.get(
            f"/api/v1/paths/{path_id}",
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == path_id
        assert len(data["steps"]) > 0

    def test_get_path_not_found(self, client):
        resp = client.get(
            "/api/v1/paths/nonexistent-id",
            headers=auth_headers_for("user_get_path_404"),
        )
        assert_error_response(resp, 404, "PATH_NOT_FOUND")


class TestUpdateStepStatus:
    """PATCH /api/v1/paths/{path_id}/steps/{step_id}"""

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_step_status_update(self, mock_cls, client):
        user_id = "user_step_update"
        _seed_user_and_score(client, user_id)
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result(MOCK_CLAUDE_PATHS)
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        gen_resp = client.post(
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
        # Get the recommended path (has 2 steps with dependency)
        rec_path = next(
            p for p in gen_resp.json()["paths"] if p["strategy"] == "recommended"
        )
        step1 = rec_path["steps"][0]

        # Step1 has no deps, so should start as 'available'
        assert step1["status"] == "available"

        # Transition: available -> in_progress
        resp = client.patch(
            f"/api/v1/paths/{rec_path['id']}/steps/{step1['id']}",
            json={"status": "in_progress"},
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "in_progress"

        # Transition: in_progress -> completed
        resp = client.patch(
            f"/api/v1/paths/{rec_path['id']}/steps/{step1['id']}",
            json={"status": "completed", "verification_notes": "Done!"},
            headers=auth_headers_for(user_id),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"
        assert resp.json()["completed_at"] is not None
        assert resp.json()["verification_notes"] == "Done!"

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_invalid_status_transition(self, mock_cls, client):
        user_id = "user_step_invalid"
        _seed_user_and_score(client, user_id)
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result(MOCK_CLAUDE_PATHS)
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        gen_resp = client.post(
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
        rec_path = next(
            p for p in gen_resp.json()["paths"] if p["strategy"] == "recommended"
        )
        step1 = rec_path["steps"][0]

        # Try available -> completed (invalid — must go through in_progress)
        resp = client.patch(
            f"/api/v1/paths/{rec_path['id']}/steps/{step1['id']}",
            json={"status": "completed"},
            headers=auth_headers_for(user_id),
        )
        assert_error_response(resp, 422, "INVALID_STATUS_TRANSITION")

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_dependency_blocking(self, mock_cls, client):
        """Step 2 depends on step 1 — can't start step 2 while step 1 is pending."""
        user_id = "user_step_deps"
        _seed_user_and_score(client, user_id)
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result(MOCK_CLAUDE_PATHS)
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        gen_resp = client.post(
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
        rec_path = next(
            p for p in gen_resp.json()["paths"] if p["strategy"] == "recommended"
        )
        step2 = rec_path["steps"][1]  # depends on step 1

        # Step2 depends on step1 — starts as 'locked', can't transition to in_progress
        assert step2["status"] == "locked"
        resp = client.patch(
            f"/api/v1/paths/{rec_path['id']}/steps/{step2['id']}",
            json={"status": "in_progress"},
            headers=auth_headers_for(user_id),
        )
        assert_error_response(resp, 422, "INVALID_STATUS_TRANSITION")

    def test_step_not_found(self, client):
        resp = client.patch(
            "/api/v1/paths/nonexistent/steps/nonexistent",
            json={"status": "in_progress"},
            headers=auth_headers_for("user_step_404"),
        )
        assert_error_response(resp, 404, "STEP_NOT_FOUND")

    def test_step_update_auth_required(self, client):
        resp = client.patch(
            "/api/v1/paths/some-id/steps/some-step",
            json={"status": "in_progress"},
        )
        assert resp.status_code == 401
