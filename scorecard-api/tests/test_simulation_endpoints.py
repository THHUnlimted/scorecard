"""Tests for simulation endpoints — /api/v1/simulation.

Tests full flow with mocked Claude, compliance gating, graceful degradation.
"""

import pytest
from unittest.mock import patch, MagicMock

from app.services.ai.claude_credit import AIGenerationResult
from tests.conftest import auth_headers_for


def _setup_user_with_data(client, user_id: str):
    """Helper: create a user profile, accounts, and scores."""
    headers = auth_headers_for(user_id)

    # Profile
    client.post(
        "/api/v1/users/profile",
        json={"display_name": "Sim User", "available_cash": 5000, "monthly_income": 6000},
        headers=headers,
    )

    # Account
    acct_resp = client.post(
        "/api/v1/accounts",
        json={
            "creditor_name": "Chase",
            "account_type": "credit_card",
            "current_balance": 4000.0,
            "credit_limit": 10000.0,
            "payment_status": "current",
            "date_opened": "2020-01-01",
        },
        headers=headers,
    )
    account_id = acct_resp.json()["id"]

    # Scores
    client.post(
        "/api/v1/scores",
        json={
            "bureau": "experian",
            "scoring_model": "fico_8",
            "score_value": 680,
            "source": "manual_entry",
        },
        headers=headers,
    )
    client.post(
        "/api/v1/scores",
        json={
            "bureau": "experian",
            "scoring_model": "fico_auto_8",
            "score_value": 670,
            "source": "manual_entry",
        },
        headers=headers,
    )

    return account_id


class TestSimulationEndpoints:
    def test_simulation_with_mocked_claude(self, client):
        """Full flow: simulate pay_down_balance with mocked Claude explanation."""
        user_id = "sim_user_full"
        account_id = _setup_user_with_data(client, user_id)
        headers = auth_headers_for(user_id)

        with patch(
            "app.routers.simulation.ClaudeCreditService"
        ) as MockClaude:
            mock_instance = MagicMock()
            mock_instance.explain_simulation.return_value = AIGenerationResult(
                data=(
                    "Paying down your balance could reduce your credit utilization, "
                    "which may positively impact your score."
                ),
                cost_estimate=0.001,
            )
            MockClaude.return_value = mock_instance

            resp = client.post(
                "/api/v1/simulation/estimate",
                json={
                    "action_type": "pay_down_balance",
                    "action_params": {
                        "account_id": account_id,
                        "amount": 3000,
                    },
                },
                headers=headers,
            )

        assert resp.status_code == 200
        data = resp.json()
        assert data["action_type"] == "pay_down_balance"
        assert data["compliance_status"] == "compliance_passed"
        assert data["disclaimer_text"]  # non-empty
        assert len(data["score_ranges"]) >= 1
        assert data["confidence_level"] in ("high", "medium", "low")
        assert "simulation_id" in data

    def test_simulation_graceful_degradation(self, client):
        """When Claude fails, simulation still returns numbers."""
        user_id = "sim_user_graceful"
        account_id = _setup_user_with_data(client, user_id)
        headers = auth_headers_for(user_id)

        with patch(
            "app.routers.simulation.ClaudeCreditService"
        ) as MockClaude:
            mock_instance = MagicMock()
            mock_instance.explain_simulation.return_value = None  # Claude failed
            MockClaude.return_value = mock_instance

            resp = client.post(
                "/api/v1/simulation/estimate",
                json={
                    "action_type": "pay_down_balance",
                    "action_params": {
                        "account_id": account_id,
                        "amount": 2000,
                    },
                },
                headers=headers,
            )

        assert resp.status_code == 200
        data = resp.json()
        assert data["explanation_text"] is None
        assert len(data["score_ranges"]) >= 1
        assert data["compliance_status"] == "compliance_passed"

    def test_simulation_compliance_failure(self, client):
        """When explanation fails compliance, return 422 (stored for audit)."""
        user_id = "sim_user_compliance_fail"
        account_id = _setup_user_with_data(client, user_id)
        headers = auth_headers_for(user_id)

        with patch(
            "app.routers.simulation.ClaudeCreditService"
        ) as MockClaude:
            mock_instance = MagicMock()
            # Return text that violates compliance
            mock_instance.explain_simulation.return_value = AIGenerationResult(
                data="Your score will increase by exactly 50 points. This is a guaranteed improvement.",
                cost_estimate=0.001,
            )
            MockClaude.return_value = mock_instance

            resp = client.post(
                "/api/v1/simulation/estimate",
                json={
                    "action_type": "pay_down_balance",
                    "action_params": {
                        "account_id": account_id,
                        "amount": 2000,
                    },
                },
                headers=headers,
            )

        assert resp.status_code == 422
        data = resp.json()
        # Error handler flattens HTTPException detail dict to top level
        assert data["error_code"] == "COMPLIANCE_FAILED"
        assert "simulation_id" in data  # stored for audit

    def test_simulation_no_scores(self, client):
        """Cannot run simulation without any scores."""
        user_id = "sim_user_no_scores"
        headers = auth_headers_for(user_id)

        resp = client.post(
            "/api/v1/simulation/estimate",
            json={
                "action_type": "pay_down_balance",
                "action_params": {"account_id": "x", "amount": 100},
            },
            headers=headers,
        )
        assert resp.status_code == 422
        assert resp.json()["error_code"] == "NO_SCORES"

    def test_simulation_invalid_action_type(self, client):
        headers = auth_headers_for("sim_user_invalid")
        resp = client.post(
            "/api/v1/simulation/estimate",
            json={
                "action_type": "fly_to_moon",
                "action_params": {},
            },
            headers=headers,
        )
        assert resp.status_code == 422

    def test_simulation_history(self, client):
        """Get simulation history after running a simulation."""
        user_id = "sim_user_history"
        account_id = _setup_user_with_data(client, user_id)
        headers = auth_headers_for(user_id)

        with patch(
            "app.routers.simulation.ClaudeCreditService"
        ) as MockClaude:
            mock_instance = MagicMock()
            mock_instance.explain_simulation.return_value = None
            MockClaude.return_value = mock_instance

            client.post(
                "/api/v1/simulation/estimate",
                json={
                    "action_type": "pay_down_balance",
                    "action_params": {"account_id": account_id, "amount": 1000},
                },
                headers=headers,
            )

        resp = client.get("/api/v1/simulation/history", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1
        sim = data["simulations"][0]
        assert sim["action_type"] == "pay_down_balance"
        assert sim["disclaimer_text"]

    def test_auth_required(self, client):
        resp = client.post(
            "/api/v1/simulation/estimate",
            json={"action_type": "pay_down_balance", "action_params": {}},
        )
        assert resp.status_code == 401

    def test_multi_model_results(self, client):
        """Simulation returns results for multiple scoring models."""
        user_id = "sim_user_multi"
        account_id = _setup_user_with_data(client, user_id)
        headers = auth_headers_for(user_id)

        with patch(
            "app.routers.simulation.ClaudeCreditService"
        ) as MockClaude:
            mock_instance = MagicMock()
            mock_instance.explain_simulation.return_value = None
            MockClaude.return_value = mock_instance

            resp = client.post(
                "/api/v1/simulation/estimate",
                json={
                    "action_type": "pay_down_balance",
                    "action_params": {"account_id": account_id, "amount": 3000},
                },
                headers=headers,
            )

        assert resp.status_code == 200
        data = resp.json()
        # Should have results for both fico_8 and fico_auto_8
        models = [sr["scoring_model"] for sr in data["score_ranges"]]
        assert "fico_8" in models
        assert "fico_auto_8" in models
