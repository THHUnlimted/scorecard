"""Full user journey integration tests — end-to-end lifecycle via HTTP client.

Uses SQLite TestClient (RLS verified separately in integration/ tests).
"""

from unittest.mock import MagicMock, patch

from tests.conftest import auth_headers_for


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
                "action_params": {"amount": 500, "account_reference": "acct_j1"},
                "estimated_duration_days": 30,
                "estimated_score_impact_low": 15,
                "estimated_score_impact_high": 30,
                "depends_on_step_orders": [],
                "verification_type": "self_reported",
            },
            {
                "step_order": 2,
                "title": "Dispute error",
                "description": "Review your report for errors.",
                "action_type": "dispute_error",
                "action_params": {"target_criteria": "remove"},
                "estimated_duration_days": 45,
                "estimated_score_impact_low": 10,
                "estimated_score_impact_high": 20,
                "depends_on_step_orders": [1],
                "verification_type": "self_reported",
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


def _generate_paths(client, user_id, paths=None):
    """Generate paths and return the response data."""
    with patch("app.services.path_generation.ClaudeCreditService") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result(paths)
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


class TestProfileToPathCompletion:
    """Full lifecycle: profile → score → simulation → paths → step workflow."""

    def test_full_lifecycle(self, client):
        user_id = "journey_full_lifecycle"
        headers = auth_headers_for(user_id)

        # 1. Create profile
        resp = client.post(
            "/api/v1/users/profile",
            json={"available_cash": 5000, "monthly_income": 4000},
            headers=headers,
        )
        assert resp.status_code in (200, 201)

        # 2. Submit score
        resp = client.post(
            "/api/v1/scores",
            json={
                "bureau": "experian",
                "scoring_model": "fico_8",
                "score_value": 650,
                "source": "manual_entry",
            },
            headers=headers,
        )
        assert resp.status_code == 201

        # 3. Generate paths
        gen_data = _generate_paths(client, user_id)
        paths = gen_data.get("paths", gen_data.get("data", []))
        assert len(paths) >= 1
        path_id = paths[0]["id"]

        # 4. List paths
        resp = client.get("/api/v1/paths", headers=headers)
        assert resp.status_code == 200

        # 5. Get path detail
        resp = client.get(f"/api/v1/paths/{path_id}", headers=headers)
        assert resp.status_code == 200
        path_data = resp.json()
        steps = path_data.get("steps", [])
        assert len(steps) >= 2

        # 6. Start step 1
        step_1_id = steps[0]["id"]
        resp = client.post(
            f"/api/v1/paths/{path_id}/steps/{step_1_id}/start",
            headers=headers,
        )
        assert resp.status_code == 200

        # 7. Complete step 1
        resp = client.post(
            f"/api/v1/paths/{path_id}/steps/{step_1_id}/complete",
            headers=headers,
        )
        assert resp.status_code == 200

        # 8. Verify dependency cascade: step 2 should now be available
        resp = client.get(f"/api/v1/paths/{path_id}", headers=headers)
        assert resp.status_code == 200
        updated_steps = resp.json()["steps"]

        step_2 = next(s for s in updated_steps if s["step_order"] == 2)
        assert step_2["status"] == "available", (
            f"Step 2 should be available after step 1 completed, got {step_2['status']}"
        )


class TestScoreChangeRecalculation:
    """Score change → recalculation task → path superseded → progress preserved."""

    @patch("app.tasks.path_recalculation.recalculate_path_task.delay")
    def test_score_change_triggers_recalculation(self, mock_delay, client):
        user_id = "journey_recalc"
        headers = auth_headers_for(user_id)

        # 1. Create profile + initial score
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

        # 2. Generate initial paths
        gen_data = _generate_paths(client, user_id)
        paths = gen_data.get("paths", gen_data.get("data", []))
        old_path_id = paths[0]["id"]
        mock_delay.reset_mock()

        # 3. Submit new score (+15 points → triggers recalculation)
        resp = client.post(
            "/api/v1/scores",
            json={
                "bureau": "experian",
                "scoring_model": "fico_8",
                "score_value": 665,
                "source": "manual_entry",
            },
            headers=headers,
        )
        assert resp.status_code == 201
        mock_delay.assert_called_once()

        # 4. Call recalculation task synchronously
        with patch("app.services.path_generation.ClaudeCreditService") as mock_cls:
            mock_instance = MagicMock()
            mock_instance.calculate_paths.return_value = _mock_ai_result()
            mock_instance._model = "test-model"
            mock_cls.return_value = mock_instance

            from app.tasks.path_recalculation import recalculate_path_task

            result = recalculate_path_task(
                user_id=user_id,
                trigger_type="score_change",
                trigger_data={"old_value": 650, "new_value": 665, "delta": 15},
            )

        assert result["status"] == "completed"
        assert result["old_path_id"] == old_path_id
        new_path_id = result["new_path_id"]

        # 5. Verify old path is superseded
        resp = client.get(f"/api/v1/paths/{old_path_id}", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["status"] == "superseded"

        # 6. Verify new path is active
        resp = client.get(f"/api/v1/paths/{new_path_id}", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["status"] == "active"

        # 7. Verify PathRecalculation record
        recalc_id = result["recalculation_id"]
        resp = client.get(
            f"/api/v1/paths/recalculations/{recalc_id}",
            headers=headers,
        )
        assert resp.status_code == 200
        recalc_data = resp.json()
        assert recalc_data["diff_summary"] is not None
        assert "summary" in recalc_data["diff_summary"]
