"""Unit tests for app.services.path_generation — extracted path generation service."""

from unittest.mock import MagicMock, patch

import pytest

from app.services.ai.claude_credit import AIGenerationResult
from app.services.path_generation import (
    PathGenerationError,
    PathGenerationResult,
    generate_paths_for_user,
)
from tests.conftest import auth_headers_for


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
        ],
    },
    {
        "strategy": "faster",
        "title": "Fast path",
        "description": "This faster path could yield quicker results.",
        "estimated_timeline_days": 90,
        "estimated_score_impact_low": 40,
        "estimated_score_impact_high": 80,
        "steps": [
            {
                "step_order": 1,
                "title": "Pay all balances",
                "description": "Aggressive paydown could help.",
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
        "title": "High-risk path",
        "description": "This path involves more risk but could help.",
        "estimated_timeline_days": 120,
        "estimated_score_impact_low": 20,
        "estimated_score_impact_high": 100,
        "steps": [
            {
                "step_order": 1,
                "title": "Become authorized user",
                "description": "Being added to a seasoned account could help.",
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

USER_ID = "user_pathgen_svc"


def _mock_ai_result(paths):
    return AIGenerationResult(data=paths, cost_estimate=0.05, input_tokens=1000, output_tokens=500)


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


class TestPathGenerationService:
    """Tests for generate_paths_for_user()."""

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_returns_path_generation_result(self, mock_cls, client):
        """Service should return a PathGenerationResult with paths and group ID."""
        _seed_user_and_score(client)
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result(MOCK_CLAUDE_PATHS)
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        # Get a DB session via the app's dependency
        from app.database import get_session_local

        db = get_session_local()()
        try:
            result = generate_paths_for_user(
                user_id=USER_ID,
                goal_type="general_improvement",
                financial_constraints={
                    "available_cash": 5000,
                    "monthly_income": 4000,
                    "max_monthly_payment": 500,
                },
                db=db,
            )
            assert isinstance(result, PathGenerationResult)
            assert len(result.paths) == 3
            assert result.generation_group_id
        finally:
            db.close()

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_paths_have_correct_strategies(self, mock_cls, client):
        """Should return one path per strategy."""
        _seed_user_and_score(client, "user_pathgen_strategies")
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result(MOCK_CLAUDE_PATHS)
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        from app.database import get_session_local

        db = get_session_local()()
        try:
            result = generate_paths_for_user(
                user_id="user_pathgen_strategies",
                goal_type="general_improvement",
                financial_constraints={
                    "available_cash": 5000,
                    "monthly_income": 4000,
                    "max_monthly_payment": 500,
                },
                db=db,
            )
            strategies = {p.strategy for p in result.paths}
            assert "recommended" in strategies
            assert "faster" in strategies
            assert "risky" in strategies
        finally:
            db.close()

    def test_raises_no_scores_error(self, client):
        """Should raise PathGenerationError if user has no scores."""
        user_id = "user_pathgen_noscores"
        headers = auth_headers_for(user_id)
        client.post(
            "/api/v1/users/profile",
            json={"available_cash": 5000, "monthly_income": 4000},
            headers=headers,
        )

        from app.database import get_session_local

        db = get_session_local()()
        try:
            with pytest.raises(PathGenerationError) as exc_info:
                generate_paths_for_user(
                    user_id=user_id,
                    goal_type="general_improvement",
                    financial_constraints={"available_cash": 5000, "monthly_income": 4000, "max_monthly_payment": 500},
                    db=db,
                )
            assert exc_info.value.error_code == "NO_SCORES"
        finally:
            db.close()

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_raises_ai_unavailable(self, mock_cls, client):
        """Should raise PathGenerationError when AI returns None."""
        _seed_user_and_score(client, "user_pathgen_ai_fail")
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = None
        mock_cls.return_value = mock_instance

        from app.database import get_session_local

        db = get_session_local()()
        try:
            with pytest.raises(PathGenerationError) as exc_info:
                generate_paths_for_user(
                    user_id="user_pathgen_ai_fail",
                    goal_type="general_improvement",
                    financial_constraints={"available_cash": 5000, "monthly_income": 4000, "max_monthly_payment": 500},
                    db=db,
                )
            assert exc_info.value.error_code == "AI_UNAVAILABLE"
        finally:
            db.close()

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_raises_ai_unavailable_on_exception(self, mock_cls, client):
        """Should raise PathGenerationError when AI throws exception."""
        _seed_user_and_score(client, "user_pathgen_ai_exc")
        mock_instance = MagicMock()
        mock_instance.calculate_paths.side_effect = RuntimeError("API error")
        mock_cls.return_value = mock_instance

        from app.database import get_session_local

        db = get_session_local()()
        try:
            with pytest.raises(PathGenerationError) as exc_info:
                generate_paths_for_user(
                    user_id="user_pathgen_ai_exc",
                    goal_type="general_improvement",
                    financial_constraints={"available_cash": 5000, "monthly_income": 4000, "max_monthly_payment": 500},
                    db=db,
                )
            assert exc_info.value.error_code == "AI_UNAVAILABLE"
        finally:
            db.close()

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_accepts_custom_claude_service(self, mock_cls, client):
        """Should use a provided claude_service instead of creating one."""
        _seed_user_and_score(client, "user_pathgen_custom")
        custom_service = MagicMock()
        custom_service.calculate_paths.return_value = _mock_ai_result(MOCK_CLAUDE_PATHS)
        custom_service._model = "custom-model"

        from app.database import get_session_local

        db = get_session_local()()
        try:
            result = generate_paths_for_user(
                user_id="user_pathgen_custom",
                goal_type="general_improvement",
                financial_constraints={"available_cash": 5000, "monthly_income": 4000, "max_monthly_payment": 500},
                db=db,
                claude_service=custom_service,
            )
            assert len(result.paths) == 3
            # Should NOT have created a new ClaudeCreditService
            mock_cls.assert_not_called()
            custom_service.calculate_paths.assert_called_once()
        finally:
            db.close()

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_paths_persisted_to_db(self, mock_cls, client):
        """Generated paths should be committed to the database."""
        _seed_user_and_score(client, "user_pathgen_persist")
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result(MOCK_CLAUDE_PATHS)
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        from app.database import get_session_local

        db = get_session_local()()
        try:
            result = generate_paths_for_user(
                user_id="user_pathgen_persist",
                goal_type="general_improvement",
                financial_constraints={"available_cash": 5000, "monthly_income": 4000, "max_monthly_payment": 500},
                db=db,
            )
            # Query the DB directly to verify persistence
            from app.models.path import CreditPath

            count = db.query(CreditPath).filter(
                CreditPath.user_id == "user_pathgen_persist",
                CreditPath.generation_group_id == result.generation_group_id,
            ).count()
            assert count == 3
        finally:
            db.close()

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_steps_have_correct_status(self, mock_cls, client):
        """Steps without deps should be 'available', with deps should be 'locked'."""
        two_step_paths = [
            {
                "strategy": "recommended",
                "title": "Test path",
                "description": "Test description.",
                "estimated_timeline_days": 90,
                "estimated_score_impact_low": 20,
                "estimated_score_impact_high": 40,
                "steps": [
                    {
                        "step_order": 1,
                        "title": "Step 1",
                        "description": "First step.",
                        "action_type": "pay_down_balance",
                        "action_params": {},
                        "estimated_duration_days": 30,
                        "estimated_score_impact_low": 10,
                        "estimated_score_impact_high": 20,
                        "depends_on_step_orders": [],
                        "verification_type": "self_reported",
                    },
                    {
                        "step_order": 2,
                        "title": "Step 2",
                        "description": "Second step.",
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
        ]
        _seed_user_and_score(client, "user_pathgen_steps")
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = _mock_ai_result(two_step_paths)
        mock_instance._model = "test-model"
        mock_cls.return_value = mock_instance

        from app.database import get_session_local

        db = get_session_local()()
        try:
            result = generate_paths_for_user(
                user_id="user_pathgen_steps",
                goal_type="general_improvement",
                financial_constraints={"available_cash": 5000, "monthly_income": 4000, "max_monthly_payment": 500},
                db=db,
            )
            path = result.paths[0]
            steps = sorted(path.steps, key=lambda s: s.step_order)
            assert steps[0].status == "available"
            assert steps[1].status == "locked"
        finally:
            db.close()
