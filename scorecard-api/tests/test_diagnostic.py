"""Tests for the CreditDiagnosticService (5-factor FICO breakdown engine).

Covers:
- Individual factor assessors (payment history, utilization, credit age, credit mix, inquiries)
- Full diagnostic generation
- Caching + staleness detection
- Products contextualization
- Endpoint tests (GET /diagnostic, GET /diagnostic/history, POST /diagnostic/refresh)

Target: 60+ tests
"""

import uuid
from datetime import date, datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest

from tests.conftest import auth_headers_for

USER_HEADERS = auth_headers_for("diag_user_1")
USER_B_HEADERS = auth_headers_for("diag_user_2")


# ---------------------------------------------------------------------------
# Helpers — create mock Account / Score objects
# ---------------------------------------------------------------------------

def _make_account(
    account_type="credit_card",
    creditor_name="Test Card",
    current_balance=500.0,
    credit_limit=5000.0,
    late_payments_30=0,
    late_payments_60=0,
    late_payments_90=0,
    date_opened=None,
    date_closed=None,
    last_payment_date=None,
    is_authorized_user=False,
    account_id=None,
):
    """Create a mock Account object for pure-function assessor tests."""
    acct = MagicMock()
    acct.id = account_id or str(uuid.uuid4())
    acct.account_type = account_type
    acct.creditor_name = creditor_name
    acct.current_balance = current_balance
    acct.credit_limit = credit_limit
    acct.late_payments_30 = late_payments_30
    acct.late_payments_60 = late_payments_60
    acct.late_payments_90 = late_payments_90
    acct.date_opened = date_opened or date.today() - timedelta(days=365 * 5)
    acct.date_closed = date_closed
    acct.last_payment_date = last_payment_date
    acct.is_authorized_user = is_authorized_user
    acct.payment_status = "current"
    return acct


def _make_score(score_value=720, bureau="experian", scoring_model="fico_8"):
    """Create a mock Score object."""
    score = MagicMock()
    score.id = str(uuid.uuid4())
    score.score_value = score_value
    score.bureau = bureau
    score.scoring_model = scoring_model
    score.created_at = datetime.now(timezone.utc)
    return score


def _make_product(
    product_name="Test Card",
    issuer="Test Bank",
    min_fico_score=700,
    max_utilization=0.25,
    is_active=True,
):
    """Create a mock Product object."""
    product = MagicMock()
    product.id = str(uuid.uuid4())
    product.product_name = product_name
    product.issuer = issuer
    product.min_fico_score = min_fico_score
    product.max_utilization = max_utilization
    product.is_active = is_active
    return product


# ---------------------------------------------------------------------------
# Payment History assessor
# ---------------------------------------------------------------------------

class TestAssessPaymentHistory:
    """Test payment history factor assessment (~8 tests)."""

    def test_no_late_payments_good(self):
        from app.services.credit_diagnostic import assess_payment_history

        accounts = [_make_account(), _make_account(creditor_name="Card 2")]
        scores = [_make_score()]
        result = assess_payment_history(accounts, scores)
        assert result.factor_name == "payment_history"
        assert result.status == "good"
        assert result.weight == 0.35
        assert result.remediation_estimate_high == 0

    def test_single_30day_late_needs_attention(self):
        from app.services.credit_diagnostic import assess_payment_history

        accounts = [_make_account(late_payments_30=1)]
        scores = [_make_score()]
        result = assess_payment_history(accounts, scores)
        assert result.status == "needs_attention"
        assert result.remediation_estimate_high > 0

    def test_90day_late_critical(self):
        from app.services.credit_diagnostic import assess_payment_history

        accounts = [_make_account(late_payments_90=1)]
        scores = [_make_score()]
        result = assess_payment_history(accounts, scores)
        assert result.status == "critical"

    def test_collections_critical(self):
        from app.services.credit_diagnostic import assess_payment_history

        accounts = [
            _make_account(),
            _make_account(account_type="collection", creditor_name="Collection Agency"),
        ]
        scores = [_make_score()]
        result = assess_payment_history(accounts, scores)
        assert result.status == "critical"
        # Collection specific item should exist
        collection_items = [
            i for i in result.specific_items
            if "Collection" in i.description or "Collection" in i.creditor_name
        ]
        assert len(collection_items) >= 1

    def test_old_lates_reduced_impact(self):
        from app.services.credit_diagnostic import assess_payment_history

        # Recent late
        recent = _make_account(
            late_payments_30=1,
            date_opened=date.today() - timedelta(days=180),
            creditor_name="Recent Card",
        )
        # Old late (>48 months)
        old = _make_account(
            late_payments_30=1,
            date_opened=date.today() - timedelta(days=365 * 5),
            creditor_name="Old Card",
        )
        scores = [_make_score()]

        result_recent = assess_payment_history([recent], scores)
        result_old = assess_payment_history([old], scores)

        # Old late should have lower remediation than recent
        assert result_old.remediation_estimate_high <= result_recent.remediation_estimate_high

    def test_no_accounts_graceful(self):
        from app.services.credit_diagnostic import assess_payment_history

        result = assess_payment_history([], [])
        assert result.status == "good"
        assert result.remediation_estimate_high == 0

    def test_multiple_severities(self):
        from app.services.credit_diagnostic import assess_payment_history

        accounts = [
            _make_account(late_payments_30=2, late_payments_60=1, late_payments_90=1),
        ]
        scores = [_make_score()]
        result = assess_payment_history(accounts, scores)
        assert result.status == "critical"
        assert len(result.specific_items) >= 1

    def test_statistical_framing_present(self):
        from app.services.credit_diagnostic import assess_payment_history

        result = assess_payment_history([_make_account()], [_make_score()])
        assert result.statistical_framing != ""
        assert result.data_source == "community_data"


# ---------------------------------------------------------------------------
# Utilization assessor
# ---------------------------------------------------------------------------

class TestAssessUtilization:
    """Test utilization factor assessment (~8 tests)."""

    def test_low_utilization_good(self):
        from app.services.credit_diagnostic import assess_utilization

        accounts = [_make_account(current_balance=100, credit_limit=5000)]
        result = assess_utilization(accounts)
        assert result.factor_name == "utilization"
        assert result.status == "good"
        assert result.weight == 0.30

    def test_high_utilization_critical(self):
        from app.services.credit_diagnostic import assess_utilization

        accounts = [_make_account(current_balance=4000, credit_limit=5000)]
        result = assess_utilization(accounts)
        assert result.status == "critical"
        assert result.remediation_estimate_high > 0

    def test_worst_offender_identified(self):
        from app.services.credit_diagnostic import assess_utilization

        accounts = [
            _make_account(current_balance=100, credit_limit=5000, creditor_name="Good Card"),
            _make_account(current_balance=4500, credit_limit=5000, creditor_name="Bad Card"),
        ]
        result = assess_utilization(accounts)
        # Worst offender should be referenced
        offender_items = [i for i in result.specific_items if "Bad Card" in i.description or "Bad Card" in i.creditor_name]
        assert len(offender_items) >= 1

    def test_aggregate_over_50_critical(self):
        from app.services.credit_diagnostic import assess_utilization

        accounts = [
            _make_account(current_balance=3000, credit_limit=5000),
            _make_account(current_balance=3000, credit_limit=5000, creditor_name="Card 2"),
        ]
        result = assess_utilization(accounts)
        # 6000/10000 = 60%
        assert result.status == "critical"

    def test_zero_limit_excluded(self):
        from app.services.credit_diagnostic import assess_utilization

        accounts = [
            _make_account(current_balance=500, credit_limit=0),
            _make_account(current_balance=100, credit_limit=2000, creditor_name="Real Card"),
        ]
        result = assess_utilization(accounts)
        # Zero-limit card should be excluded, only Real Card counts
        assert result.status == "good"  # 100/2000 = 5%

    def test_no_credit_cards_graceful(self):
        from app.services.credit_diagnostic import assess_utilization

        accounts = [_make_account(account_type="auto_loan")]
        result = assess_utilization(accounts)
        assert result.status == "good"
        assert "not available" in result.statistical_framing.lower() or "no open revolving" in result.statistical_framing.lower()

    def test_utilization_bands_reuse(self):
        """Verify UTILIZATION_BANDS is imported from score_simulation (not redefined)."""
        from app.services.credit_diagnostic import UTILIZATION_BANDS as diag_bands
        from app.services.score_simulation import UTILIZATION_BANDS as sim_bands

        assert diag_bands is sim_bands

    def test_moderate_utilization_needs_attention(self):
        from app.services.credit_diagnostic import assess_utilization

        accounts = [_make_account(current_balance=1800, credit_limit=5000)]
        result = assess_utilization(accounts)
        # 36% = needs_attention
        assert result.status == "needs_attention"


# ---------------------------------------------------------------------------
# Credit Age assessor
# ---------------------------------------------------------------------------

class TestAssessCreditAge:
    """Test credit age factor assessment (~6 tests)."""

    def test_long_history_good(self):
        from app.services.credit_diagnostic import assess_credit_age

        accounts = [
            _make_account(date_opened=date.today() - timedelta(days=365 * 10)),
        ]
        result = assess_credit_age(accounts)
        assert result.factor_name == "credit_age"
        assert result.status == "good"
        assert result.weight == 0.15

    def test_medium_history_needs_attention(self):
        from app.services.credit_diagnostic import assess_credit_age

        accounts = [
            _make_account(date_opened=date.today() - timedelta(days=365 * 5)),
        ]
        result = assess_credit_age(accounts)
        assert result.status == "needs_attention"

    def test_short_history_critical(self):
        from app.services.credit_diagnostic import assess_credit_age

        accounts = [
            _make_account(date_opened=date.today() - timedelta(days=365 * 1)),
        ]
        result = assess_credit_age(accounts)
        assert result.status == "critical"

    def test_thin_file_detected(self):
        from app.services.credit_diagnostic import assess_credit_age

        accounts = [
            _make_account(date_opened=date.today() - timedelta(days=365)),
        ]
        result = assess_credit_age(accounts)
        # Only 1 account = thin file
        thin_items = [i for i in result.specific_items if "thin" in i.description.lower() or "Thin" in i.description]
        assert len(thin_items) >= 1

    def test_authorized_user_excluded(self):
        from app.services.credit_diagnostic import assess_credit_age

        accounts = [
            _make_account(
                date_opened=date.today() - timedelta(days=365 * 20),
                is_authorized_user=True,
            ),
            _make_account(date_opened=date.today() - timedelta(days=365 * 2)),
        ]
        result = assess_credit_age(accounts)
        # AU account excluded, only 2yr account counts
        assert result.status == "critical"

    def test_closed_accounts_excluded(self):
        from app.services.credit_diagnostic import assess_credit_age

        accounts = [
            _make_account(
                date_opened=date.today() - timedelta(days=365 * 15),
                date_closed=date.today() - timedelta(days=365),
            ),
            _make_account(date_opened=date.today() - timedelta(days=365 * 2)),
        ]
        result = assess_credit_age(accounts)
        # Closed account excluded
        assert result.status == "critical"

    def test_no_accounts_graceful(self):
        from app.services.credit_diagnostic import assess_credit_age

        result = assess_credit_age([])
        assert result.status == "critical"
        assert result.remediation_estimate_high > 0


# ---------------------------------------------------------------------------
# Credit Mix assessor
# ---------------------------------------------------------------------------

class TestAssessCreditMix:
    """Test credit mix factor assessment (~5 tests)."""

    def test_both_types_three_plus_good(self):
        from app.services.credit_diagnostic import assess_credit_mix

        accounts = [
            _make_account(account_type="credit_card"),
            _make_account(account_type="auto_loan", creditor_name="Auto"),
            _make_account(account_type="mortgage", creditor_name="Mortgage"),
        ]
        result = assess_credit_mix(accounts)
        assert result.factor_name == "credit_mix"
        assert result.status == "good"
        assert result.weight == 0.10

    def test_only_cards_needs_attention(self):
        from app.services.credit_diagnostic import assess_credit_mix

        accounts = [
            _make_account(account_type="credit_card"),
            _make_account(account_type="credit_card", creditor_name="Card 2"),
        ]
        result = assess_credit_mix(accounts)
        assert result.status == "needs_attention"

    def test_single_type_needs_attention(self):
        from app.services.credit_diagnostic import assess_credit_mix

        accounts = [
            _make_account(account_type="auto_loan"),
        ]
        result = assess_credit_mix(accounts)
        assert result.status == "needs_attention"

    def test_collection_and_other_ignored(self):
        from app.services.credit_diagnostic import assess_credit_mix

        accounts = [
            _make_account(account_type="credit_card"),
            _make_account(account_type="collection", creditor_name="Collector"),
            _make_account(account_type="other", creditor_name="Other"),
            _make_account(account_type="auto_loan", creditor_name="Auto"),
            _make_account(account_type="mortgage", creditor_name="Mortgage"),
        ]
        result = assess_credit_mix(accounts)
        # Collection + other ignored, still has card + auto + mortgage = good
        assert result.status == "good"

    def test_no_qualifying_accounts_critical(self):
        from app.services.credit_diagnostic import assess_credit_mix

        accounts = [
            _make_account(account_type="collection", creditor_name="Collector"),
        ]
        result = assess_credit_mix(accounts)
        assert result.status == "critical"


# ---------------------------------------------------------------------------
# Inquiries assessor
# ---------------------------------------------------------------------------

class TestAssessInquiries:
    """Test inquiries factor assessment (~5 tests)."""

    def test_few_inquiries_good(self):
        from app.services.credit_diagnostic import assess_inquiries

        accounts = [
            _make_account(date_opened=date.today() - timedelta(days=200)),
        ]
        result = assess_inquiries(accounts, [])
        assert result.factor_name == "inquiries"
        assert result.status == "good"
        assert result.weight == 0.10

    def test_moderate_inquiries_needs_attention(self):
        from app.services.credit_diagnostic import assess_inquiries

        accounts = [
            _make_account(date_opened=date.today() - timedelta(days=i * 90), creditor_name=f"Card {i}")
            for i in range(1, 5)  # 4 recent accounts
        ]
        result = assess_inquiries(accounts, [])
        assert result.status == "needs_attention"

    def test_many_inquiries_critical(self):
        from app.services.credit_diagnostic import assess_inquiries

        accounts = [
            _make_account(date_opened=date.today() - timedelta(days=i * 30), creditor_name=f"Card {i}")
            for i in range(1, 8)  # 7 recent accounts
        ]
        result = assess_inquiries(accounts, [])
        assert result.status == "critical"

    def test_rate_shopping_detection(self):
        from app.services.credit_diagnostic import assess_inquiries

        # 3 auto loans within 14 days should count as 1
        base_date = date.today() - timedelta(days=60)
        accounts = [
            _make_account(account_type="auto_loan", date_opened=base_date, creditor_name="Dealer 1"),
            _make_account(account_type="auto_loan", date_opened=base_date + timedelta(days=3), creditor_name="Dealer 2"),
            _make_account(account_type="auto_loan", date_opened=base_date + timedelta(days=7), creditor_name="Dealer 3"),
        ]
        result = assess_inquiries(accounts, [])
        # Should count as only 1 inquiry equivalent due to rate shopping
        assert result.status == "good"

    def test_no_new_accounts_good(self):
        from app.services.credit_diagnostic import assess_inquiries

        accounts = [
            _make_account(date_opened=date.today() - timedelta(days=365 * 3)),
        ]
        result = assess_inquiries(accounts, [])
        assert result.status == "good"


# ---------------------------------------------------------------------------
# Full diagnostic generation
# ---------------------------------------------------------------------------

class TestFullDiagnostic:
    """Test the complete diagnostic generation pipeline (~4 tests)."""

    def test_generates_five_factors(self):
        from app.services.credit_diagnostic import (
            assess_credit_age,
            assess_credit_mix,
            assess_inquiries,
            assess_payment_history,
            assess_utilization,
            rank_remediation_actions,
            calculate_score_potential,
        )

        accounts = [
            _make_account(current_balance=2500, credit_limit=5000, late_payments_30=1),
            _make_account(account_type="auto_loan", creditor_name="Auto", current_balance=15000, credit_limit=None),
        ]
        scores = [_make_score(680)]

        factors = [
            assess_payment_history(accounts, scores),
            assess_utilization(accounts),
            assess_credit_age(accounts),
            assess_credit_mix(accounts),
            assess_inquiries(accounts, scores),
        ]
        assert len(factors) == 5
        factor_names = {f.factor_name for f in factors}
        assert factor_names == {"payment_history", "utilization", "credit_age", "credit_mix", "inquiries"}

    def test_rank_remediation_actions_correct(self):
        from app.services.credit_diagnostic import rank_remediation_actions, FactorAssessment

        factors = [
            FactorAssessment(
                factor_name="payment_history", weight=0.35, status="critical",
                contribution_estimate_low=-50, contribution_estimate_high=-20,
                remediation_estimate_low=20, remediation_estimate_high=50,
                recommended_action="Fix payment history",
            ),
            FactorAssessment(
                factor_name="utilization", weight=0.30, status="needs_attention",
                contribution_estimate_low=-20, contribution_estimate_high=-10,
                remediation_estimate_low=10, remediation_estimate_high=20,
                recommended_action="Fix utilization",
            ),
        ]
        ranked = rank_remediation_actions(factors)
        assert ranked[0] == "Fix payment history"  # Higher remediation
        assert ranked[1] == "Fix utilization"

    def test_primary_drag_factor_correct(self):
        from app.services.credit_diagnostic import FactorAssessment

        factors = [
            FactorAssessment(
                factor_name="payment_history", weight=0.35, status="good",
                contribution_estimate_low=0, contribution_estimate_high=0,
                remediation_estimate_low=0, remediation_estimate_high=5,
            ),
            FactorAssessment(
                factor_name="utilization", weight=0.30, status="critical",
                contribution_estimate_low=-60, contribution_estimate_high=-30,
                remediation_estimate_low=30, remediation_estimate_high=60,
            ),
        ]
        primary = max(factors, key=lambda f: f.remediation_estimate_high)
        assert primary.factor_name == "utilization"

    def test_score_potential_calculated(self):
        from app.services.credit_diagnostic import calculate_score_potential, FactorAssessment

        factors = [
            FactorAssessment(
                factor_name="payment_history", weight=0.35, status="critical",
                contribution_estimate_low=-50, contribution_estimate_high=-20,
                remediation_estimate_low=20, remediation_estimate_high=50,
            ),
            FactorAssessment(
                factor_name="utilization", weight=0.30, status="needs_attention",
                contribution_estimate_low=-20, contribution_estimate_high=-10,
                remediation_estimate_low=10, remediation_estimate_high=30,
            ),
        ]
        potential = calculate_score_potential(680, factors)
        assert potential == 680 + 50 + 30  # 760
        assert potential <= 850

    def test_score_potential_capped_at_850(self):
        from app.services.credit_diagnostic import calculate_score_potential, FactorAssessment

        factors = [
            FactorAssessment(
                factor_name="payment_history", weight=0.35, status="critical",
                contribution_estimate_low=-200, contribution_estimate_high=-100,
                remediation_estimate_low=100, remediation_estimate_high=200,
            ),
        ]
        potential = calculate_score_potential(750, factors)
        assert potential == 850


# ---------------------------------------------------------------------------
# Products contextualization
# ---------------------------------------------------------------------------

class TestProductsContextualization:
    """Test product threshold contextualization (~3 tests)."""

    def test_score_threshold_reference(self):
        from app.services.credit_diagnostic import contextualize_with_products, FactorAssessment

        factors = [
            FactorAssessment(
                factor_name="payment_history", weight=0.35, status="needs_attention",
                contribution_estimate_low=-30, contribution_estimate_high=-10,
            ),
        ]
        products = [_make_product(min_fico_score=700, product_name="Chase Sapphire")]
        contextualize_with_products(factors, products, current_score=680, aggregate_utilization=0.05)

        # Should have added a product threshold reference
        product_items = [i for i in factors[0].specific_items if "Chase Sapphire" in i.description]
        assert len(product_items) >= 1
        assert "20 points below" in product_items[0].description

    def test_utilization_threshold_reference(self):
        from app.services.credit_diagnostic import contextualize_with_products, FactorAssessment

        factors = [
            FactorAssessment(
                factor_name="utilization", weight=0.30, status="critical",
                contribution_estimate_low=-40, contribution_estimate_high=-20,
            ),
        ]
        products = [_make_product(max_utilization=0.25, product_name="Capital One Venture")]
        contextualize_with_products(factors, products, current_score=720, aggregate_utilization=0.45)

        # Should reference utilization threshold
        util_items = [i for i in factors[0].specific_items if "Capital One Venture" in i.description]
        assert len(util_items) >= 1
        assert "exceeds" in util_items[0].description.lower()

    def test_no_products_graceful(self):
        from app.services.credit_diagnostic import contextualize_with_products, FactorAssessment

        factors = [
            FactorAssessment(
                factor_name="payment_history", weight=0.35, status="good",
                contribution_estimate_low=0, contribution_estimate_high=0,
            ),
        ]
        # Should not raise
        contextualize_with_products(factors, [], current_score=720, aggregate_utilization=0.05)
        assert len(factors[0].specific_items) == 0

    def test_multiple_product_thresholds(self):
        from app.services.credit_diagnostic import contextualize_with_products, FactorAssessment

        factors = [
            FactorAssessment(
                factor_name="payment_history", weight=0.35, status="needs_attention",
                contribution_estimate_low=-30, contribution_estimate_high=-10,
            ),
        ]
        products = [
            _make_product(min_fico_score=700, product_name="Card A", issuer="Bank A"),
            _make_product(min_fico_score=750, product_name="Card B", issuer="Bank B"),
        ]
        contextualize_with_products(factors, products, current_score=680, aggregate_utilization=0.05)

        product_items = [i for i in factors[0].specific_items if "Card" in i.description]
        assert len(product_items) >= 2


# ---------------------------------------------------------------------------
# Caching + staleness
# ---------------------------------------------------------------------------

class TestCachingStaleness:
    """Test caching and staleness detection (~6 tests)."""

    def test_fresh_report_not_stale(self):
        from app.services.credit_diagnostic import is_stale

        # 3 credit cards: total balance=1500, total limit=15000 → util=0.10
        record = MagicMock()
        record.report_data = {
            "snapshot_score": 720,
            "snapshot_utilization": 0.10,
            "snapshot_account_count": 3,
        }
        accounts = [
            _make_account(current_balance=500, credit_limit=5000),
            _make_account(creditor_name="Card 2", current_balance=500, credit_limit=5000),
            _make_account(creditor_name="Card 3", current_balance=500, credit_limit=5000),
        ]
        scores = [_make_score(720)]

        stale, trigger = is_stale(record, accounts, scores)
        assert stale is False
        assert trigger is None

    def test_score_change_triggers_stale(self):
        from app.services.credit_diagnostic import is_stale

        record = MagicMock()
        record.report_data = {
            "snapshot_score": 720,
            "snapshot_utilization": 0.30,
            "snapshot_account_count": 1,
        }
        accounts = [_make_account()]
        scores = [_make_score(740)]  # +20pt change

        stale, trigger = is_stale(record, accounts, scores)
        assert stale is True
        assert trigger == "score_change"

    def test_utilization_change_triggers_stale(self):
        from app.services.credit_diagnostic import is_stale

        record = MagicMock()
        record.report_data = {
            "snapshot_score": 720,
            "snapshot_utilization": 0.30,
            "snapshot_account_count": 1,
        }
        accounts = [_make_account(current_balance=100, credit_limit=5000)]  # 2% util
        scores = [_make_score(720)]

        stale, trigger = is_stale(record, accounts, scores)
        assert stale is True
        assert trigger == "utilization_change"

    def test_new_account_triggers_stale(self):
        from app.services.credit_diagnostic import is_stale

        # Snapshot: 2 accounts with util=0.10
        # Current: 3 accounts (added auto_loan) with same credit cards → util=0.10
        record = MagicMock()
        record.report_data = {
            "snapshot_score": 720,
            "snapshot_utilization": 0.10,
            "snapshot_account_count": 2,
        }
        accounts = [
            _make_account(current_balance=500, credit_limit=5000),
            _make_account(creditor_name="Card 2", current_balance=500, credit_limit=5000),
            _make_account(creditor_name="NEW Auto", account_type="auto_loan"),
        ]
        scores = [_make_score(720)]

        stale, trigger = is_stale(record, accounts, scores)
        assert stale is True
        assert trigger == "new_account"

    def test_small_score_change_not_stale(self):
        from app.services.credit_diagnostic import is_stale

        record = MagicMock()
        record.report_data = {
            "snapshot_score": 720,
            "snapshot_utilization": 0.10,  # matches 500/5000
            "snapshot_account_count": 1,
        }
        accounts = [_make_account(current_balance=500, credit_limit=5000)]
        scores = [_make_score(725)]  # Only +5pt

        stale, trigger = is_stale(record, accounts, scores)
        assert stale is False

    def test_missing_snapshot_data_handles_gracefully(self):
        from app.services.credit_diagnostic import is_stale

        record = MagicMock()
        record.report_data = {}  # No snapshot data
        accounts = [_make_account()]
        scores = [_make_score()]

        stale, trigger = is_stale(record, accounts, scores)
        # No snapshot data = account count mismatch triggers stale
        assert stale is True
        assert trigger == "new_account"


# ---------------------------------------------------------------------------
# Serialization round-trip
# ---------------------------------------------------------------------------

class TestSerialization:
    """Test report serialization/deserialization."""

    def test_report_round_trip(self):
        from app.services.credit_diagnostic import (
            DiagnosticReport,
            FactorAssessment,
            SpecificItem,
            _report_to_dict,
            _dict_to_report,
        )

        report = DiagnosticReport(
            user_id="test_user",
            factors=[
                FactorAssessment(
                    factor_name="payment_history",
                    weight=0.35,
                    status="good",
                    contribution_estimate_low=0,
                    contribution_estimate_high=0,
                    specific_items=[
                        SpecificItem(
                            account_id="acc1",
                            creditor_name="Chase",
                            description="Test",
                            impact_estimate_low=5,
                            impact_estimate_high=10,
                            recommended_action="Do stuff",
                        )
                    ],
                    remediation_estimate_low=5,
                    remediation_estimate_high=10,
                    recommended_action="Do stuff",
                    statistical_framing="Stats here",
                ),
            ],
            primary_drag_factor="payment_history",
            overall_score_potential=750,
            ranked_actions=["Do stuff"],
            generated_at=datetime(2026, 3, 4, 12, 0, 0, tzinfo=timezone.utc),
            expires_at=datetime(2026, 3, 5, 12, 0, 0, tzinfo=timezone.utc),
            snapshot_score=720,
            snapshot_utilization=0.25,
            snapshot_account_count=3,
        )

        data = _report_to_dict(report)
        restored = _dict_to_report(data, "test_user")

        assert restored.user_id == "test_user"
        assert len(restored.factors) == 1
        assert restored.factors[0].factor_name == "payment_history"
        assert len(restored.factors[0].specific_items) == 1
        assert restored.primary_drag_factor == "payment_history"
        assert restored.overall_score_potential == 750


# ---------------------------------------------------------------------------
# Endpoint tests
# ---------------------------------------------------------------------------

class TestDiagnosticEndpoints:
    """Test the 3 diagnostic endpoints (~8 tests)."""

    def _seed_user_data(self, client, user_id, headers):
        """Seed accounts + scores for a user."""
        # Create account
        client.post(
            "/api/v1/accounts",
            json={
                "creditor_name": "Test Card",
                "account_type": "credit_card",
                "current_balance": 1500,
                "credit_limit": 5000,
                "date_opened": "2020-01-01",
            },
            headers=headers,
        )
        # Create score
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

    def test_get_diagnostic_returns_200(self, client):
        headers = auth_headers_for("diag_endpoint_user_1")
        self._seed_user_data(client, "diag_endpoint_user_1", headers)
        resp = client.get("/api/v1/diagnostic", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["factors"]) == 5
        assert data["primary_drag_factor"] in [
            "payment_history", "utilization", "credit_age", "credit_mix", "inquiries"
        ]
        assert data["overall_score_potential"] > 0

    def test_get_diagnostic_422_no_data(self, client):
        headers = auth_headers_for("diag_empty_user")
        resp = client.get("/api/v1/diagnostic", headers=headers)
        assert resp.status_code == 422
        data = resp.json()
        assert data.get("error_code") == "INSUFFICIENT_DATA"

    def test_get_diagnostic_cached_on_second_call(self, client):
        headers = auth_headers_for("diag_cache_user")
        self._seed_user_data(client, "diag_cache_user", headers)

        resp1 = client.get("/api/v1/diagnostic", headers=headers)
        assert resp1.status_code == 200

        resp2 = client.get("/api/v1/diagnostic", headers=headers)
        assert resp2.status_code == 200
        # Should return same generated_at (cached)
        assert resp1.json()["generated_at"] == resp2.json()["generated_at"]

    def test_get_diagnostic_requires_auth(self, client):
        resp = client.get("/api/v1/diagnostic")
        assert resp.status_code == 401

    def test_history_returns_list(self, client):
        headers = auth_headers_for("diag_history_user")
        self._seed_user_data(client, "diag_history_user", headers)
        # Generate a diagnostic
        client.get("/api/v1/diagnostic", headers=headers)
        # Get history
        resp = client.get("/api/v1/diagnostic/history", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        assert "primary_drag_factor" in data[0]
        assert "factor_statuses" in data[0]

    def test_history_empty_for_new_user(self, client):
        headers = auth_headers_for("diag_history_empty_user")
        resp = client.get("/api/v1/diagnostic/history", headers=headers)
        assert resp.status_code == 200
        assert resp.json() == []

    def test_history_pagination(self, client):
        headers = auth_headers_for("diag_history_user")
        resp = client.get("/api/v1/diagnostic/history?limit=1&offset=0", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) <= 1

    def test_refresh_returns_new_diagnostic(self, client):
        headers = auth_headers_for("diag_refresh_user")
        self._seed_user_data(client, "diag_refresh_user", headers)
        resp = client.post("/api/v1/diagnostic/refresh", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["factors"]) == 5

    def test_refresh_rate_limited(self, client):
        headers = auth_headers_for("diag_rate_limit_user")
        self._seed_user_data(client, "diag_rate_limit_user", headers)
        # First refresh
        resp1 = client.post("/api/v1/diagnostic/refresh", headers=headers)
        assert resp1.status_code == 200
        # Second refresh within 1 hour
        resp2 = client.post("/api/v1/diagnostic/refresh", headers=headers)
        assert resp2.status_code == 429
        data = resp2.json()
        assert data.get("error_code") == "REFRESH_RATE_LIMITED"

    def test_refresh_422_no_data(self, client):
        headers = auth_headers_for("diag_refresh_empty_user")
        resp = client.post("/api/v1/diagnostic/refresh", headers=headers)
        assert resp.status_code == 422

    def test_rls_two_user_isolation(self, client):
        """User A's diagnostic should not be visible to User B."""
        headers_a = auth_headers_for("diag_rls_user_a")
        headers_b = auth_headers_for("diag_rls_user_b")

        self._seed_user_data(client, "diag_rls_user_a", headers_a)
        # Generate diagnostic for user A
        resp_a = client.get("/api/v1/diagnostic", headers=headers_a)
        assert resp_a.status_code == 200

        # User B should get 422 (no data) or empty history
        resp_b_history = client.get("/api/v1/diagnostic/history", headers=headers_b)
        assert resp_b_history.status_code == 200
        assert resp_b_history.json() == []
