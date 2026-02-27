"""Unit tests for app.services.recalculation — change detection and diff computation.

Includes boundary tests for score/utilization thresholds, 24hr cap logic,
and diff computation edge cases.
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest

from app.services.recalculation import (
    check_recalculation_cap,
    compute_path_diff,
    detect_score_change,
    detect_utilization_change,
    get_user_active_path,
)
from tests.conftest import auth_headers_for


# ===================================================================
# Score change detection — boundary tests
# ===================================================================


class TestDetectScoreChange:
    """detect_score_change threshold boundary tests."""

    def test_9pt_change_no_trigger(self):
        """9pt change should NOT trigger (below default 10pt threshold)."""
        triggered, data = detect_score_change(650, 659)
        assert triggered is False
        assert data is None

    def test_10pt_change_triggers(self):
        """10pt change should trigger (at threshold)."""
        triggered, data = detect_score_change(650, 660)
        assert triggered is True
        assert data["delta"] == 10
        assert data["old_value"] == 650
        assert data["new_value"] == 660

    def test_11pt_change_triggers(self):
        """11pt change should trigger (above threshold)."""
        triggered, data = detect_score_change(650, 661)
        assert triggered is True
        assert data["delta"] == 11

    def test_negative_delta_triggers(self):
        """Score decrease of 10+ points should also trigger."""
        triggered, data = detect_score_change(660, 650)
        assert triggered is True
        assert data["delta"] == 10

    def test_negative_9pt_no_trigger(self):
        """9pt decrease should NOT trigger."""
        triggered, data = detect_score_change(660, 651)
        assert triggered is False

    def test_zero_change_no_trigger(self):
        """No change should not trigger."""
        triggered, data = detect_score_change(650, 650)
        assert triggered is False

    def test_custom_threshold(self):
        """Custom threshold should be respected."""
        triggered, data = detect_score_change(650, 655, threshold=5)
        assert triggered is True
        assert data["threshold"] == 5

    def test_custom_threshold_below(self):
        """Below custom threshold should not trigger."""
        triggered, data = detect_score_change(650, 654, threshold=5)
        assert triggered is False

    def test_large_change_triggers(self):
        """Very large change should trigger."""
        triggered, data = detect_score_change(500, 700)
        assert triggered is True
        assert data["delta"] == 200

    def test_trigger_data_contains_threshold(self):
        """Trigger data should include the threshold used."""
        triggered, data = detect_score_change(650, 670)
        assert data["threshold"] == 10


# ===================================================================
# Utilization change detection — boundary tests
# ===================================================================


class TestDetectUtilizationChange:
    """detect_utilization_change threshold boundary tests."""

    def test_4_9pp_no_trigger(self):
        """4.9pp change should NOT trigger (below default 5.0pp threshold)."""
        # Old: 1000/5000 = 20%, New: 755/5000 = 15.1%, delta = 4.9pp
        triggered, data = detect_utilization_change(1000, 5000, 755, 5000)
        assert triggered is False

    def test_5_0pp_triggers(self):
        """5.0pp change should trigger (at threshold)."""
        # Old: 1000/5000 = 20%, New: 750/5000 = 15%, delta = 5.0pp
        triggered, data = detect_utilization_change(1000, 5000, 750, 5000)
        assert triggered is True
        assert data["delta_pp"] == 5.0
        assert data["old_utilization_pct"] == 20.0
        assert data["new_utilization_pct"] == 15.0

    def test_5_1pp_triggers(self):
        """5.1pp change should trigger (above threshold)."""
        # Old: 1000/5000 = 20%, New: 745/5000 = 14.9%, delta = 5.1pp
        triggered, data = detect_utilization_change(1000, 5000, 745, 5000)
        assert triggered is True

    def test_utilization_increase_triggers(self):
        """Utilization increase of 5+pp should also trigger."""
        # Old: 750/5000 = 15%, New: 1000/5000 = 20%, delta = 5.0pp
        triggered, data = detect_utilization_change(750, 5000, 1000, 5000)
        assert triggered is True

    def test_zero_credit_limit_old(self):
        """Zero old credit limit should produce 0% utilization."""
        triggered, data = detect_utilization_change(500, 0, 500, 5000)
        # Old util = 0%, new util = 10%, delta = 10pp
        assert triggered is True
        assert data["old_utilization_pct"] == 0.0

    def test_zero_credit_limit_both(self):
        """Zero credit limit on both should not trigger (0% to 0%)."""
        triggered, data = detect_utilization_change(500, 0, 500, 0)
        assert triggered is False

    def test_zero_credit_limit_new(self):
        """Zero new credit limit (account closed) should produce 0% utilization."""
        triggered, data = detect_utilization_change(500, 5000, 500, 0)
        # Old util = 10%, new util = 0%, delta = 10pp
        assert triggered is True

    def test_custom_threshold(self):
        """Custom threshold_pp should be respected."""
        # Old: 1000/5000 = 20%, New: 850/5000 = 17%, delta = 3pp
        triggered, data = detect_utilization_change(1000, 5000, 850, 5000, threshold_pp=3.0)
        assert triggered is True
        assert data["threshold_pp"] == 3.0

    def test_custom_threshold_below(self):
        """Below custom threshold should not trigger."""
        # Old: 1000/5000 = 20%, New: 900/5000 = 18%, delta = 2pp
        triggered, data = detect_utilization_change(1000, 5000, 900, 5000, threshold_pp=3.0)
        assert triggered is False

    def test_no_change_no_trigger(self):
        """No change in utilization should not trigger."""
        triggered, data = detect_utilization_change(1000, 5000, 1000, 5000)
        assert triggered is False

    def test_trigger_data_has_all_fields(self):
        """Trigger data should include all expected fields."""
        triggered, data = detect_utilization_change(1000, 5000, 500, 5000)
        assert "old_utilization_pct" in data
        assert "new_utilization_pct" in data
        assert "delta_pp" in data
        assert "threshold_pp" in data


# ===================================================================
# Diff computation
# ===================================================================


def _mock_step(step_order, action_type, title="Step", action_params=None,
               status="available", duration=30, impact_low=10, impact_high=20):
    """Create a mock PathStep for diff testing."""
    step = MagicMock()
    step.step_order = step_order
    step.title = title
    step.action_type = action_type
    step.action_params = action_params or {}
    step.status = status
    step.estimated_duration_days = duration
    step.estimated_score_impact_low = impact_low
    step.estimated_score_impact_high = impact_high
    return step


class TestComputePathDiff:
    """compute_path_diff tests."""

    def test_empty_diff(self):
        """Identical steps should produce no changes."""
        old = [_mock_step(1, "pay_down_balance", "Pay")]
        new = [_mock_step(1, "pay_down_balance", "Pay")]
        diff = compute_path_diff(old, new)
        assert diff["added"] == []
        assert diff["removed"] == []
        assert diff["reordered"] == []
        assert diff["modified"] == []
        assert diff["summary"] == "No changes detected"

    def test_added_steps(self):
        """New steps should appear in 'added'."""
        old = [_mock_step(1, "pay_down_balance")]
        new = [
            _mock_step(1, "pay_down_balance"),
            _mock_step(2, "set_up_autopay", title="Autopay"),
        ]
        diff = compute_path_diff(old, new)
        assert len(diff["added"]) == 1
        assert diff["added"][0]["action_type"] == "set_up_autopay"

    def test_removed_steps(self):
        """Steps in old but not new should appear in 'removed'."""
        old = [
            _mock_step(1, "pay_down_balance"),
            _mock_step(2, "set_up_autopay"),
        ]
        new = [_mock_step(1, "pay_down_balance")]
        diff = compute_path_diff(old, new)
        assert len(diff["removed"]) == 1
        assert diff["removed"][0]["action_type"] == "set_up_autopay"

    def test_reordered_steps(self):
        """Steps with changed order should appear in 'reordered'."""
        old = [
            _mock_step(1, "pay_down_balance"),
            _mock_step(2, "set_up_autopay"),
        ]
        new = [
            _mock_step(2, "pay_down_balance"),  # was 1, now 2
            _mock_step(1, "set_up_autopay"),    # was 2, now 1
        ]
        diff = compute_path_diff(old, new)
        assert len(diff["reordered"]) == 2

    def test_modified_steps(self):
        """Steps with changed duration/impact should appear in 'modified'."""
        old = [_mock_step(1, "pay_down_balance", duration=30, impact_low=10, impact_high=20)]
        new = [_mock_step(1, "pay_down_balance", duration=45, impact_low=15, impact_high=30)]
        diff = compute_path_diff(old, new)
        assert len(diff["modified"]) == 1
        changes = diff["modified"][0]["changes"]
        assert changes["duration"]["old"] == 30
        assert changes["duration"]["new"] == 45

    def test_completed_preservation(self):
        """Completed steps that match should be counted as preserved."""
        old = [
            _mock_step(1, "pay_down_balance", status="completed"),
            _mock_step(2, "set_up_autopay", status="in_progress"),
        ]
        new = [
            _mock_step(1, "pay_down_balance"),
            _mock_step(2, "set_up_autopay"),
        ]
        diff = compute_path_diff(old, new)
        assert diff["preserved_completed"] == 1

    def test_both_empty(self):
        """Both empty step lists should produce no changes."""
        diff = compute_path_diff([], [])
        assert diff["summary"] == "No changes detected"

    def test_summary_format(self):
        """Summary should describe changes in readable format."""
        old = [_mock_step(1, "pay_down_balance")]
        new = [_mock_step(1, "set_up_autopay")]
        diff = compute_path_diff(old, new)
        assert "added" in diff["summary"]
        assert "removed" in diff["summary"]

    def test_identity_matching_uses_action_params(self):
        """Identity matching should consider account_reference from action_params."""
        old = [
            _mock_step(1, "pay_down_balance", action_params={"account_reference": "chase-123"}),
        ]
        new = [
            _mock_step(1, "pay_down_balance", action_params={"account_reference": "amex-456"}),
        ]
        diff = compute_path_diff(old, new)
        # Different account_reference = different identity → 1 added, 1 removed
        assert len(diff["added"]) == 1
        assert len(diff["removed"]) == 1


# ===================================================================
# get_user_active_path
# ===================================================================


class TestGetUserActivePath:
    """Tests for get_user_active_path using the test client."""

    @patch("app.services.path_generation.ClaudeCreditService")
    def test_returns_active_path(self, mock_cls, client):
        """Should return the user's active path."""
        user_id = "user_active_path"
        headers = auth_headers_for(user_id)
        # Seed user + score
        client.post("/api/v1/users/profile", json={"available_cash": 5000, "monthly_income": 4000}, headers=headers)
        client.post("/api/v1/scores", json={"bureau": "experian", "scoring_model": "fico_8", "score_value": 650, "source": "manual_entry"}, headers=headers)
        # Generate paths
        mock_instance = MagicMock()
        mock_instance.calculate_paths.return_value = MagicMock(
            data=[{
                "strategy": "recommended",
                "title": "Test path",
                "description": "Test.",
                "estimated_timeline_days": 90,
                "estimated_score_impact_low": 20,
                "estimated_score_impact_high": 40,
                "steps": [],
            }],
            cost_estimate=0.01,
            input_tokens=100,
            output_tokens=50,
        )
        mock_instance._model = "test"
        mock_cls.return_value = mock_instance

        client.post(
            "/api/v1/paths/generate",
            json={"goal_type": "general_improvement", "financial_constraints": {"available_cash": 5000, "monthly_income": 4000, "max_monthly_payment": 500}},
            headers=headers,
        )

        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = get_user_active_path(user_id, db)
            assert path is not None
            assert path.user_id == user_id
            assert path.status == "active"
        finally:
            db.close()

    def test_returns_none_when_no_path(self, client):
        """Should return None when user has no paths."""
        from app.database import get_session_local

        db = get_session_local()()
        try:
            path = get_user_active_path("user_no_paths_at_all", db)
            assert path is None
        finally:
            db.close()


# ===================================================================
# check_recalculation_cap
# ===================================================================


class TestCheckRecalculationCap:
    """Tests for check_recalculation_cap — 24hr cooldown logic."""

    def test_no_prior_recalculation_allowed(self, client):
        """Should return False (allowed) when user has no prior recalculation."""
        user_id = "user_no_recalc"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 5000, "monthly_income": 4000}, headers=headers)

        from app.database import get_session_local

        db = get_session_local()()
        try:
            blocked = check_recalculation_cap(user_id, db)
            assert blocked is False
        finally:
            db.close()

    def test_recent_recalculation_blocked(self, client):
        """Should return True (blocked) when last recalculation was within 24h."""
        user_id = "user_recalc_recent"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 5000, "monthly_income": 4000}, headers=headers)

        from app.database import get_session_local
        from app.models.user import User

        db = get_session_local()()
        try:
            user = db.query(User).filter(User.user_id == user_id).first()
            user.last_recalculation_at = datetime.now(timezone.utc) - timedelta(hours=23, minutes=59)
            db.commit()

            blocked = check_recalculation_cap(user_id, db)
            assert blocked is True
        finally:
            db.close()

    def test_old_recalculation_allowed(self, client):
        """Should return False (allowed) when last recalculation was >24h ago."""
        user_id = "user_recalc_old"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 5000, "monthly_income": 4000}, headers=headers)

        from app.database import get_session_local
        from app.models.user import User

        db = get_session_local()()
        try:
            user = db.query(User).filter(User.user_id == user_id).first()
            user.last_recalculation_at = datetime.now(timezone.utc) - timedelta(hours=24, minutes=1)
            db.commit()

            blocked = check_recalculation_cap(user_id, db)
            assert blocked is False
        finally:
            db.close()

    def test_pending_recalculation_blocked(self, client):
        """Should return True (blocked) when there's a pending recalculation."""
        user_id = "user_recalc_pending"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 5000, "monthly_income": 4000}, headers=headers)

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

            blocked = check_recalculation_cap(user_id, db)
            assert blocked is True
        finally:
            db.close()

    def test_completed_recalculation_not_blocking(self, client):
        """Completed recalculations should not block (only pending does)."""
        user_id = "user_recalc_completed_ok"
        headers = auth_headers_for(user_id)
        client.post("/api/v1/users/profile", json={"available_cash": 5000, "monthly_income": 4000}, headers=headers)

        from app.database import get_session_local
        from app.models.base import generate_uuid
        from app.models.path import PathRecalculation, RecalculationStatus, TriggerType

        db = get_session_local()()
        try:
            recalc = PathRecalculation(
                id=generate_uuid(),
                user_id=user_id,
                trigger_type=TriggerType.MANUAL.value,
                status=RecalculationStatus.COMPLETED.value,
            )
            db.add(recalc)
            db.commit()

            blocked = check_recalculation_cap(user_id, db)
            assert blocked is False
        finally:
            db.close()
