"""Unit tests for AI path generation in ClaudeCreditService."""

from unittest.mock import MagicMock, patch

import pytest

from app.services.ai.claude_credit import (
    PATHS_TOOL,
    ClaudeCreditService,
)


class TestPathsToolSchema:
    """Validate the PATHS_TOOL JSON schema."""

    def test_tool_name(self):
        assert PATHS_TOOL["name"] == "submit_credit_paths"

    def test_requires_paths_array(self):
        schema = PATHS_TOOL["input_schema"]
        assert "paths" in schema["properties"]
        assert schema["properties"]["paths"]["type"] == "array"
        assert schema["properties"]["paths"]["minItems"] == 3
        assert schema["properties"]["paths"]["maxItems"] == 3

    def test_path_has_required_fields(self):
        path_schema = PATHS_TOOL["input_schema"]["properties"]["paths"]["items"]
        required = path_schema["required"]
        assert "strategy" in required
        assert "title" in required
        assert "description" in required
        assert "steps" in required
        assert "estimated_timeline_days" in required

    def test_step_has_required_fields(self):
        step_schema = (
            PATHS_TOOL["input_schema"]["properties"]["paths"]["items"]
            ["properties"]["steps"]["items"]
        )
        required = step_schema["required"]
        assert "step_order" in required
        assert "title" in required
        assert "action_type" in required
        assert "verification_type" in required

    def test_strategy_enum(self):
        strategy = (
            PATHS_TOOL["input_schema"]["properties"]["paths"]["items"]
            ["properties"]["strategy"]
        )
        assert set(strategy["enum"]) == {"recommended", "faster", "risky"}


class TestCalculatePaths:
    """Test ClaudeCreditService.calculate_paths()."""

    def _make_service(self, **kwargs):
        with patch("app.services.ai.claude_credit.anthropic.Anthropic"):
            return ClaudeCreditService(api_key="test-key", **kwargs)

    def _mock_response(self, paths_data):
        """Build a mock Anthropic response with tool_use block."""
        tool_block = MagicMock()
        tool_block.type = "tool_use"
        tool_block.input = {"paths": paths_data}

        usage = MagicMock()
        usage.input_tokens = 100
        usage.output_tokens = 200

        response = MagicMock()
        response.content = [tool_block]
        response.usage = usage
        return response

    def test_success_returns_3_paths(self):
        service = self._make_service()
        mock_paths = [
            {"strategy": "recommended", "title": "Path 1"},
            {"strategy": "faster", "title": "Path 2"},
            {"strategy": "risky", "title": "Path 3"},
        ]
        service._client.messages.create.return_value = self._mock_response(mock_paths)

        result = service.calculate_paths(
            credit_profile={"scores": [], "accounts": []},
            goal_type="general_improvement",
            financial_constraints={"available_cash": 1000},
        )
        assert result is not None
        assert len(result.data) == 3
        assert result.cost_estimate is not None
        assert result.input_tokens == 100
        assert result.output_tokens == 200

    def test_returns_none_on_timeout(self):
        import anthropic
        service = self._make_service(max_retries=0)
        service._client.messages.create.side_effect = anthropic.APITimeoutError(request=MagicMock())

        result = service.calculate_paths(
            credit_profile={"scores": [], "accounts": []},
            goal_type="general_improvement",
            financial_constraints={"available_cash": 1000},
        )
        assert result is None

    def test_returns_none_on_api_error(self):
        import anthropic
        service = self._make_service(max_retries=0)
        service._client.messages.create.side_effect = anthropic.APIError(
            message="test error",
            request=MagicMock(),
            body=None,
        )

        result = service.calculate_paths(
            credit_profile={"scores": [], "accounts": []},
            goal_type="general_improvement",
            financial_constraints={"available_cash": 1000},
        )
        assert result is None

    def test_retry_on_no_tool_use_block(self):
        service = self._make_service(max_retries=1)

        # First call: no tool_use block; second call: valid
        bad_response = MagicMock()
        bad_response.content = []
        bad_response.usage = MagicMock(input_tokens=50, output_tokens=50)

        good_paths = [
            {"strategy": "recommended"},
            {"strategy": "faster"},
            {"strategy": "risky"},
        ]
        good_response = self._mock_response(good_paths)

        service._client.messages.create.side_effect = [bad_response, good_response]

        result = service.calculate_paths(
            credit_profile={"scores": [], "accounts": []},
            goal_type="general_improvement",
            financial_constraints={"available_cash": 1000},
        )
        assert result is not None
        assert len(result.data) == 3
        assert service._client.messages.create.call_count == 2

    def test_returns_none_when_paths_count_wrong(self):
        service = self._make_service(max_retries=0)
        # Only 2 paths instead of 3
        service._client.messages.create.return_value = self._mock_response([
            {"strategy": "recommended"},
            {"strategy": "faster"},
        ])

        result = service.calculate_paths(
            credit_profile={"scores": [], "accounts": []},
            goal_type="general_improvement",
            financial_constraints={"available_cash": 1000},
        )
        assert result is None

    def test_token_logging(self):
        """Verify token usage is logged."""
        service = self._make_service()
        mock_paths = [
            {"strategy": "recommended"},
            {"strategy": "faster"},
            {"strategy": "risky"},
        ]
        service._client.messages.create.return_value = self._mock_response(mock_paths)

        with patch("app.services.ai.claude_credit.logger") as mock_logger:
            service.calculate_paths(
                credit_profile={"scores": [], "accounts": []},
                goal_type="general_improvement",
                financial_constraints={"available_cash": 1000},
            )
            # Should log AI usage
            mock_logger.info.assert_called()
            log_call = mock_logger.info.call_args
            assert "path_generation" in log_call[0][0]
