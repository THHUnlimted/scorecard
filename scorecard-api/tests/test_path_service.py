"""Unit tests for path_service — DAG validation, financial constraints, step ordering."""

from app.services.path_service import (
    validate_financial_constraints,
    validate_step_dependencies,
    validate_step_order,
)


class TestValidateStepDependencies:
    """Test DAG validation via Kahn's algorithm."""

    def test_valid_chain(self):
        """Steps 1 -> 2 -> 3 is a valid chain."""
        steps = [
            {"step_order": 1, "depends_on": []},
            {"step_order": 2, "depends_on": [1]},
            {"step_order": 3, "depends_on": [2]},
        ]
        valid, err = validate_step_dependencies(steps)
        assert valid is True
        assert err == ""

    def test_no_dependencies(self):
        """All independent steps should be valid."""
        steps = [
            {"step_order": 1, "depends_on": []},
            {"step_order": 2, "depends_on": []},
            {"step_order": 3, "depends_on": []},
        ]
        valid, err = validate_step_dependencies(steps)
        assert valid is True

    def test_cycle_detection(self):
        """A -> B -> C -> A should be detected as a cycle."""
        steps = [
            {"step_order": 1, "depends_on": [3]},
            {"step_order": 2, "depends_on": [1]},
            {"step_order": 3, "depends_on": [2]},
        ]
        valid, err = validate_step_dependencies(steps)
        assert valid is False
        assert "Cycle" in err

    def test_self_reference(self):
        """A step depending on itself should fail."""
        steps = [
            {"step_order": 1, "depends_on": [1]},
        ]
        valid, err = validate_step_dependencies(steps)
        assert valid is False
        assert "depends on itself" in err

    def test_unknown_step(self):
        """Depending on a non-existent step should fail."""
        steps = [
            {"step_order": 1, "depends_on": []},
            {"step_order": 2, "depends_on": [99]},
        ]
        valid, err = validate_step_dependencies(steps)
        assert valid is False
        assert "unknown step" in err

    def test_diamond_dependency(self):
        """Diamond: 1 -> {2, 3} -> 4 should be valid."""
        steps = [
            {"step_order": 1, "depends_on": []},
            {"step_order": 2, "depends_on": [1]},
            {"step_order": 3, "depends_on": [1]},
            {"step_order": 4, "depends_on": [2, 3]},
        ]
        valid, err = validate_step_dependencies(steps)
        assert valid is True

    def test_none_depends_on(self):
        """None in depends_on should be treated as empty."""
        steps = [
            {"step_order": 1, "depends_on": None},
            {"step_order": 2, "depends_on": None},
        ]
        valid, err = validate_step_dependencies(steps)
        assert valid is True

    def test_empty_steps(self):
        """Empty step list should be valid."""
        valid, err = validate_step_dependencies([])
        assert valid is True


class TestValidateFinancialConstraints:
    """Test financial constraint validation."""

    def test_within_budget(self):
        steps = [
            {"step_order": 1, "action_params": {"amount": 500}},
            {"step_order": 2, "action_params": {"amount": 300}},
        ]
        constraints = {"available_cash": 1000}
        valid, err = validate_financial_constraints(steps, constraints)
        assert valid is True

    def test_exceeds_budget(self):
        steps = [
            {"step_order": 1, "action_params": {"amount": 1500}},
        ]
        constraints = {"available_cash": 1000}
        valid, err = validate_financial_constraints(steps, constraints)
        assert valid is False
        assert "$1500.00" in err
        assert "$1000.00" in err

    def test_no_amount_in_params(self):
        steps = [
            {"step_order": 1, "action_params": {"account_id": "abc"}},
        ]
        constraints = {"available_cash": 100}
        valid, err = validate_financial_constraints(steps, constraints)
        assert valid is True

    def test_none_action_params(self):
        steps = [
            {"step_order": 1, "action_params": None},
        ]
        constraints = {"available_cash": 100}
        valid, err = validate_financial_constraints(steps, constraints)
        assert valid is True

    def test_zero_available_cash(self):
        steps = [
            {"step_order": 1, "action_params": {"amount": 1}},
        ]
        constraints = {"available_cash": 0}
        valid, err = validate_financial_constraints(steps, constraints)
        assert valid is False


class TestValidateStepOrder:
    """Test step_order contiguity validation."""

    def test_contiguous(self):
        steps = [
            {"step_order": 1},
            {"step_order": 2},
            {"step_order": 3},
        ]
        valid, err = validate_step_order(steps)
        assert valid is True

    def test_out_of_order_but_contiguous(self):
        """Steps provided in wrong order but values are contiguous."""
        steps = [
            {"step_order": 3},
            {"step_order": 1},
            {"step_order": 2},
        ]
        valid, err = validate_step_order(steps)
        assert valid is True

    def test_gap(self):
        steps = [
            {"step_order": 1},
            {"step_order": 3},
        ]
        valid, err = validate_step_order(steps)
        assert valid is False
        assert "Gap" in err or "expected" in err

    def test_duplicates(self):
        steps = [
            {"step_order": 1},
            {"step_order": 1},
            {"step_order": 2},
        ]
        valid, err = validate_step_order(steps)
        assert valid is False
        assert "Duplicate" in err

    def test_starts_at_zero(self):
        steps = [
            {"step_order": 0},
            {"step_order": 1},
        ]
        valid, err = validate_step_order(steps)
        assert valid is False
        assert "start at 1" in err

    def test_empty_steps(self):
        valid, err = validate_step_order([])
        assert valid is True
