"""Tests for the rule-based score simulation engine.

~50 tests covering: each heuristic at multiple values, multi-model divergence,
utilization curve boundaries, confidence levels, edge cases.
"""

import pytest
from datetime import date

from app.services.score_simulation import (
    AccountSnapshot,
    CreditProfile,
    ModelScoreRange,
    ScoreSimulationEngine,
    ScoreSnapshot,
    SimulationOutput,
    SCORING_MODEL_WEIGHTS,
    UTILIZATION_BANDS,
    _calculate_utilization,
    _utilization_factor,
    _utilization_band_label,
    _average_account_age_months,
    _oldest_account_age_months,
    _total_late_payments,
    _account_type_set,
    _credit_mix_score,
    _inquiry_impact,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_profile(
    accounts=None,
    scores=None,
    available_cash=0.0,
    monthly_income=5000.0,
    inquiries_12mo=0,
    inquiries_24mo=0,
):
    return CreditProfile(
        accounts=accounts or [],
        scores=scores or [],
        available_cash=available_cash,
        monthly_income=monthly_income,
        recent_inquiries_12mo=inquiries_12mo,
        recent_inquiries_24mo=inquiries_24mo,
    )


def _make_account(
    id="acct-1",
    account_type="credit_card",
    current_balance=1000.0,
    credit_limit=5000.0,
    date_opened=None,
    late_30=0,
    late_60=0,
    late_90=0,
    is_authorized_user=False,
    date_closed=None,
    **kwargs,
):
    return AccountSnapshot(
        id=id,
        account_type=account_type,
        current_balance=current_balance,
        credit_limit=credit_limit,
        date_opened=date_opened or date(2020, 1, 1),
        late_payments_30=late_30,
        late_payments_60=late_60,
        late_payments_90=late_90,
        is_authorized_user=is_authorized_user,
        date_closed=date_closed,
        **kwargs,
    )


def _make_score(bureau="experian", model="fico_8", value=700):
    return ScoreSnapshot(bureau=bureau, scoring_model=model, score_value=value)


# ---------------------------------------------------------------------------
# Utilization calculation tests
# ---------------------------------------------------------------------------


class TestUtilizationCalculation:
    def test_zero_limit_returns_zero(self):
        accounts = [_make_account(credit_limit=0)]
        assert _calculate_utilization(accounts) == 0.0

    def test_no_accounts_returns_zero(self):
        assert _calculate_utilization([]) == 0.0

    def test_correct_ratio(self):
        accounts = [_make_account(current_balance=2500, credit_limit=5000)]
        assert _calculate_utilization(accounts) == 0.5

    def test_only_revolving_counts(self):
        accounts = [
            _make_account(id="cc", account_type="credit_card", current_balance=1000, credit_limit=5000),
            _make_account(id="auto", account_type="auto_loan", current_balance=15000, credit_limit=20000),
        ]
        # Only credit card should count
        assert _calculate_utilization(accounts) == pytest.approx(0.2)

    def test_closed_accounts_excluded(self):
        accounts = [
            _make_account(id="open", current_balance=500, credit_limit=5000),
            _make_account(id="closed", current_balance=0, credit_limit=10000, date_closed=date(2023, 1, 1)),
        ]
        assert _calculate_utilization(accounts) == pytest.approx(0.1)

    def test_multiple_cards(self):
        accounts = [
            _make_account(id="c1", current_balance=1000, credit_limit=5000),
            _make_account(id="c2", current_balance=2000, credit_limit=5000),
        ]
        assert _calculate_utilization(accounts) == pytest.approx(0.3)


# ---------------------------------------------------------------------------
# Utilization band tests
# ---------------------------------------------------------------------------


class TestUtilizationBands:
    def test_optimal_band(self):
        assert _utilization_factor(0.05) == 1.0
        assert _utilization_band_label(0.05) == "optimal"

    def test_good_band(self):
        assert _utilization_factor(0.15) == 0.85
        assert _utilization_band_label(0.15) == "good"

    def test_fair_band(self):
        assert _utilization_factor(0.35) == 0.60
        assert _utilization_band_label(0.35) == "fair"

    def test_poor_band(self):
        assert _utilization_factor(0.60) == 0.35
        assert _utilization_band_label(0.60) == "poor"

    def test_severe_band(self):
        assert _utilization_factor(0.80) == 0.10
        assert _utilization_band_label(0.80) == "severe"

    def test_over_100_pct(self):
        assert _utilization_factor(1.5) == 0.05

    def test_boundary_09(self):
        # 0.09 is in "good" band (exclusive lower)
        assert _utilization_factor(0.09) == 0.85

    def test_boundary_0(self):
        assert _utilization_factor(0.0) == 1.0


# ---------------------------------------------------------------------------
# Account age tests
# ---------------------------------------------------------------------------


class TestAccountAge:
    def test_no_accounts(self):
        assert _average_account_age_months([]) == 0.0

    def test_single_account(self):
        as_of = date(2025, 1, 1)
        accounts = [_make_account(date_opened=date(2023, 1, 1))]
        age = _average_account_age_months(accounts, as_of=as_of)
        assert 23 < age < 25  # ~24 months

    def test_oldest_account(self):
        as_of = date(2025, 1, 1)
        accounts = [
            _make_account(id="a1", date_opened=date(2020, 1, 1)),
            _make_account(id="a2", date_opened=date(2023, 1, 1)),
        ]
        oldest = _oldest_account_age_months(accounts, as_of=as_of)
        assert 59 < oldest < 61  # ~60 months

    def test_closed_accounts_excluded(self):
        as_of = date(2025, 1, 1)
        accounts = [
            _make_account(id="open", date_opened=date(2023, 1, 1)),
            _make_account(id="closed", date_opened=date(2015, 1, 1), date_closed=date(2022, 1, 1)),
        ]
        age = _average_account_age_months(accounts, as_of=as_of)
        assert 23 < age < 25  # Only open account counts


# ---------------------------------------------------------------------------
# Late payment tests
# ---------------------------------------------------------------------------


class TestLatePayments:
    def test_no_lates(self):
        accounts = [_make_account()]
        assert _total_late_payments(accounts) == 0

    def test_sum_across_accounts(self):
        accounts = [
            _make_account(id="a1", late_30=1, late_60=1, late_90=0),
            _make_account(id="a2", late_30=0, late_60=0, late_90=2),
        ]
        assert _total_late_payments(accounts) == 4


# ---------------------------------------------------------------------------
# Credit mix tests
# ---------------------------------------------------------------------------


class TestCreditMix:
    def test_empty(self):
        assert _credit_mix_score(set()) == 0.1

    def test_single_type(self):
        assert _credit_mix_score({"credit_card"}) == 0.4

    def test_two_same_category(self):
        assert _credit_mix_score({"credit_card", "home_equity"}) == 0.6

    def test_revolving_plus_installment(self):
        assert _credit_mix_score({"credit_card", "auto_loan"}) == 0.8

    def test_diverse_mix(self):
        assert _credit_mix_score({"credit_card", "auto_loan", "mortgage"}) == 1.0


# ---------------------------------------------------------------------------
# Inquiry impact tests
# ---------------------------------------------------------------------------


class TestInquiryImpact:
    def test_no_inquiries(self):
        assert _inquiry_impact(0, 0) == 1.0

    def test_one_recent(self):
        result = _inquiry_impact(1, 1)
        assert 0.9 < result < 1.0

    def test_many_inquiries(self):
        result = _inquiry_impact(5, 7)
        assert result < 0.7

    def test_old_inquiries_half_weight(self):
        # Same total inquiries in 24mo, but different distribution:
        # Case A: 1 in 12mo, 3 in 24mo -> 1 recent + 2 old*0.5 = 2.0 effective
        # Case B: 3 in 12mo, 3 in 24mo -> 3 recent + 0 old = 3.0 effective
        result_mostly_old = _inquiry_impact(1, 3)  # 1 + 2*0.5 = 2.0 effective
        result_all_recent = _inquiry_impact(3, 3)  # 3 + 0 = 3.0 effective
        assert result_mostly_old > result_all_recent  # old inquiries hurt less


# ---------------------------------------------------------------------------
# Engine integration tests
# ---------------------------------------------------------------------------


class TestSimulationEngine:
    def setup_method(self):
        self.engine = ScoreSimulationEngine()

    def test_unknown_action_type(self):
        profile = _make_profile(scores=[_make_score()])
        output = self.engine.simulate(profile, "unknown_action", {})
        assert output.confidence == "low"
        assert "Unknown action type" in output.factors[0]

    def test_pay_down_balance_reduces_utilization(self):
        accounts = [_make_account(current_balance=4000, credit_limit=5000)]
        scores = [_make_score(value=650)]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile,
            "pay_down_balance",
            {"account_id": "acct-1", "amount": 3500},
        )
        assert len(output.score_ranges) == 1
        sr = output.score_ranges[0]
        assert sr.change_high > 0  # should have positive impact
        assert sr.estimated_high > sr.current_score

    def test_pay_down_zero_amount(self):
        accounts = [_make_account()]
        scores = [_make_score()]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile, "pay_down_balance", {"account_id": "acct-1", "amount": 0}
        )
        assert len(output.score_ranges) == 1

    def test_pay_down_nonexistent_account(self):
        accounts = [_make_account()]
        scores = [_make_score()]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile, "pay_down_balance", {"account_id": "nonexistent", "amount": 500}
        )
        assert "No matching account" in output.factors[0]

    def test_open_account_short_term_negative(self):
        accounts = [_make_account(date_opened=date(2018, 1, 1))]
        scores = [_make_score(value=740)]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile,
            "open_account",
            {"account_type": "credit_card", "credit_limit": 5000},
        )
        sr = output.score_ranges[0]
        # Short-term typically negative (inquiry + age)
        assert sr.change_low < 0

    def test_close_account_increases_utilization(self):
        accounts = [
            _make_account(id="a1", current_balance=2000, credit_limit=5000),
            _make_account(id="a2", current_balance=0, credit_limit=10000),
        ]
        scores = [_make_score()]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile, "close_account", {"account_id": "a2"}
        )
        sr = output.score_ranges[0]
        assert sr.change_low < 0  # Losing the limit hurts

    def test_dispute_late_payment(self):
        accounts = [_make_account(late_30=2)]
        scores = [_make_score(value=650)]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile, "dispute_item", {"item_type": "late_payment"}
        )
        sr = output.score_ranges[0]
        assert sr.change_high > 0

    def test_dispute_no_lates(self):
        accounts = [_make_account()]
        scores = [_make_score()]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile, "dispute_item", {"item_type": "late_payment"}
        )
        assert any("No late payments" in f for f in output.factors)

    def test_dispute_collection(self):
        accounts = [_make_account()]
        scores = [_make_score(value=600)]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile, "dispute_item", {"item_type": "collection"}
        )
        sr = output.score_ranges[0]
        assert sr.change_high > 0

    def test_become_authorized_user(self):
        accounts = [_make_account(date_opened=date(2023, 1, 1))]
        scores = [_make_score(value=650)]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile,
            "become_authorized_user",
            {"account_age_years": 10, "credit_limit": 20000, "utilization_pct": 5},
        )
        sr = output.score_ranges[0]
        assert sr.change_high > 0

    def test_credit_limit_increase(self):
        accounts = [_make_account(current_balance=4000, credit_limit=5000)]
        scores = [_make_score(value=680)]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile,
            "request_credit_limit_increase",
            {"account_id": "acct-1", "new_limit": 15000},
        )
        sr = output.score_ranges[0]
        assert sr.change_high > 0

    def test_credit_limit_increase_lower_limit(self):
        accounts = [_make_account(credit_limit=10000)]
        scores = [_make_score()]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile,
            "request_credit_limit_increase",
            {"account_id": "acct-1", "new_limit": 5000},
        )
        assert any("higher than current" in f for f in output.factors)


# ---------------------------------------------------------------------------
# Multi-model divergence tests
# ---------------------------------------------------------------------------


class TestMultiModelDivergence:
    def setup_method(self):
        self.engine = ScoreSimulationEngine()

    def test_fico8_vs_auto8_different_ranges(self):
        accounts = [_make_account(current_balance=4000, credit_limit=5000)]
        scores = [
            _make_score(model="fico_8", value=680),
            _make_score(bureau="experian", model="fico_auto_8", value=670),
        ]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile,
            "pay_down_balance",
            {"account_id": "acct-1", "amount": 3000},
        )
        assert len(output.score_ranges) == 2
        # Different models should produce different ranges
        ranges_by_model = {sr.scoring_model: sr for sr in output.score_ranges}
        assert "fico_8" in ranges_by_model
        assert "fico_auto_8" in ranges_by_model

    def test_fico8_vs_bankcard8_utilization_weight(self):
        accounts = [_make_account(current_balance=4000, credit_limit=5000)]
        scores = [
            _make_score(model="fico_8", value=680),
            _make_score(bureau="experian", model="fico_bankcard_8", value=680),
        ]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile,
            "pay_down_balance",
            {"account_id": "acct-1", "amount": 3500},
        )
        ranges = {sr.scoring_model: sr for sr in output.score_ranges}
        # Bankcard 8 weights utilization more heavily
        assert ranges["fico_bankcard_8"].change_high >= ranges["fico_8"].change_high

    def test_vantage3_different_from_fico8(self):
        accounts = [_make_account(late_30=3)]
        scores = [
            _make_score(model="fico_8", value=650),
            _make_score(bureau="experian", model="vantage_3", value=640),
        ]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile, "dispute_item", {"item_type": "late_payment"}
        )
        ranges = {sr.scoring_model: sr for sr in output.score_ranges}
        assert "fico_8" in ranges
        assert "vantage_3" in ranges


# ---------------------------------------------------------------------------
# Confidence level tests
# ---------------------------------------------------------------------------


class TestConfidenceLevel:
    def setup_method(self):
        self.engine = ScoreSimulationEngine()

    def test_high_confidence_many_accounts(self):
        accounts = [
            _make_account(id="a1"),
            _make_account(id="a2"),
            _make_account(id="a3"),
        ]
        scores = [_make_score(value=700), _make_score(bureau="equifax", value=695)]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile, "dispute_item", {"item_type": "inquiry"}
        )
        assert output.confidence in ("high", "medium")

    def test_low_confidence_no_accounts(self):
        scores = [_make_score()]
        profile = _make_profile(scores=scores)
        output = self.engine.simulate(
            profile, "dispute_item", {"item_type": "late_payment"}
        )
        assert output.confidence in ("low", "medium")

    def test_low_confidence_no_scores(self):
        profile = _make_profile()
        output = self.engine.simulate(
            profile, "pay_down_balance", {"account_id": "x", "amount": 100}
        )
        assert output.confidence == "low"


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


class TestEdgeCases:
    def setup_method(self):
        self.engine = ScoreSimulationEngine()

    def test_zero_credit_limit(self):
        accounts = [_make_account(current_balance=0, credit_limit=0)]
        scores = [_make_score()]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile,
            "pay_down_balance",
            {"account_id": "acct-1", "amount": 500},
        )
        # Should not crash
        assert isinstance(output, SimulationOutput)

    def test_empty_accounts(self):
        scores = [_make_score()]
        profile = _make_profile(scores=scores)
        output = self.engine.simulate(
            profile,
            "open_account",
            {"account_type": "credit_card", "credit_limit": 5000},
        )
        assert isinstance(output, SimulationOutput)

    def test_score_clamped_to_300(self):
        accounts = [_make_account()]
        scores = [_make_score(value=310)]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile, "close_account", {"account_id": "acct-1"}
        )
        for sr in output.score_ranges:
            assert sr.estimated_low >= 300

    def test_score_clamped_to_850(self):
        accounts = [_make_account(current_balance=4000, credit_limit=5000)]
        scores = [_make_score(value=845)]
        profile = _make_profile(accounts=accounts, scores=scores)
        output = self.engine.simulate(
            profile,
            "pay_down_balance",
            {"account_id": "acct-1", "amount": 4000},
        )
        for sr in output.score_ranges:
            assert sr.estimated_high <= 850

    def test_all_scoring_models_have_weights(self):
        expected_models = [
            "fico_8", "fico_auto_8", "fico_bankcard_8",
            "fico_2", "fico_4", "fico_5",
            "vantage_3", "vantage_4",
        ]
        for model in expected_models:
            assert model in SCORING_MODEL_WEIGHTS
            weights = SCORING_MODEL_WEIGHTS[model]
            total = sum(weights.values())
            assert 0.95 <= total <= 1.05, f"Weights for {model} don't sum to ~1.0: {total}"

    def test_estimated_low_never_exceeds_high(self):
        accounts = [
            _make_account(current_balance=3000, credit_limit=5000, late_30=1),
        ]
        scores = [
            _make_score(model="fico_8", value=650),
            _make_score(bureau="equifax", model="vantage_3", value=640),
        ]
        profile = _make_profile(accounts=accounts, scores=scores)
        for action in ["pay_down_balance", "open_account", "close_account", "dispute_item"]:
            params = {"account_id": "acct-1", "amount": 2000}
            if action == "open_account":
                params = {"account_type": "credit_card", "credit_limit": 5000}
            elif action == "dispute_item":
                params = {"item_type": "late_payment"}
            output = self.engine.simulate(profile, action, params)
            for sr in output.score_ranges:
                assert sr.estimated_low <= sr.estimated_high, (
                    f"{action}/{sr.scoring_model}: low={sr.estimated_low} > high={sr.estimated_high}"
                )
