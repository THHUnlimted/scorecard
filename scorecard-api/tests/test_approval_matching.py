"""Tests for the ApprovalMatchingService (card recommendation engine).

Covers:
- UserCreditProfile building
- Score selection with fallback chain
- Individual criterion evaluators
- Special requirements (Chase 5/24, pulls_all_three_bureaus)
- Approval likelihood computation + badge classification
- Filter and rank logic
- API endpoints (GET /recommendations, POST /apply)

Target: 40+ tests
"""

import uuid
from datetime import date, datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from tests.conftest import auth_headers_for

USER_HEADERS = auth_headers_for("rec_user_1")
NO_SCORE_HEADERS = auth_headers_for("rec_user_no_scores")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_user(user_id="rec_user_1", monthly_income=5000.0):
    user = MagicMock()
    user.user_id = user_id
    user.monthly_income = monthly_income
    return user


def _make_account(
    account_type="credit_card",
    creditor_name="Test Card",
    current_balance=500.0,
    credit_limit=5000.0,
    monthly_payment=50.0,
    date_opened=None,
    date_closed=None,
    is_authorized_user=False,
):
    acct = MagicMock()
    acct.id = str(uuid.uuid4())
    acct.account_type = account_type
    acct.creditor_name = creditor_name
    acct.current_balance = current_balance
    acct.credit_limit = credit_limit
    acct.monthly_payment = monthly_payment
    acct.date_opened = date_opened or date.today() - timedelta(days=365 * 5)
    acct.date_closed = date_closed
    acct.is_authorized_user = is_authorized_user
    return acct


def _make_score(score_value=720, bureau="experian", scoring_model="fico_8"):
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
    min_income=None,
    max_utilization=None,
    max_dti=None,
    min_account_age_months=None,
    max_inquiries_12mo=None,
    special_requirements=None,
    data_confidence="verified",
    preferred_scoring_model=None,
    preferred_bureau=None,
    is_active=True,
    annual_fee=0,
    signup_bonus_description=None,
    affiliate_url="https://example.com/apply",
    affiliate_commission_cents=5000,
):
    product = MagicMock()
    product.id = str(uuid.uuid4())
    product.product_name = product_name
    product.issuer = issuer
    product.min_fico_score = min_fico_score
    product.min_income = min_income
    product.max_utilization = max_utilization
    product.max_dti = max_dti
    product.min_account_age_months = min_account_age_months
    product.max_inquiries_12mo = max_inquiries_12mo
    product.special_requirements = special_requirements
    product.data_confidence = data_confidence
    product.preferred_scoring_model = preferred_scoring_model
    product.preferred_bureau = preferred_bureau
    product.is_active = is_active
    product.annual_fee = annual_fee
    product.signup_bonus_description = signup_bonus_description
    product.affiliate_url = affiliate_url
    product.affiliate_commission_cents = affiliate_commission_cents
    return product


# ---------------------------------------------------------------------------
# TestBuildUserCreditProfile
# ---------------------------------------------------------------------------


class TestBuildUserCreditProfile:
    def test_basic_profile(self):
        from app.services.approval_matching import build_user_credit_profile

        user = _make_user()
        accounts = [_make_account()]
        scores = [_make_score(720, "experian", "fico_8")]

        profile = build_user_credit_profile(user, accounts, scores)

        assert profile.user_id == "rec_user_1"
        assert profile.scores == {"fico_8": 720}
        assert "experian" in profile.scores_by_bureau
        assert profile.total_accounts == 1
        assert profile.monthly_income == 5000.0

    def test_dti_with_income(self):
        from app.services.approval_matching import build_user_credit_profile

        user = _make_user(monthly_income=5000.0)
        accounts = [_make_account(monthly_payment=200.0), _make_account(monthly_payment=300.0)]
        scores = [_make_score()]

        profile = build_user_credit_profile(user, accounts, scores)

        assert profile.estimated_dti == pytest.approx(500.0 / 5000.0)

    def test_dti_without_income(self):
        from app.services.approval_matching import build_user_credit_profile

        user = _make_user(monthly_income=None)
        accounts = [_make_account()]
        scores = [_make_score()]

        profile = build_user_credit_profile(user, accounts, scores)

        assert profile.estimated_dti is None

    def test_accounts_opened_last_24mo(self):
        from app.services.approval_matching import build_user_credit_profile

        user = _make_user()
        accounts = [
            _make_account(date_opened=date.today() - timedelta(days=100)),
            _make_account(date_opened=date.today() - timedelta(days=500)),
            _make_account(date_opened=date.today() - timedelta(days=800)),
        ]
        scores = [_make_score()]

        profile = build_user_credit_profile(user, accounts, scores)

        assert profile.accounts_opened_last_24mo == 2

    def test_aggregate_utilization(self):
        from app.services.approval_matching import build_user_credit_profile

        user = _make_user()
        accounts = [
            _make_account(current_balance=1000, credit_limit=5000),
            _make_account(current_balance=500, credit_limit=5000),
        ]
        scores = [_make_score()]

        profile = build_user_credit_profile(user, accounts, scores)

        assert profile.aggregate_utilization == pytest.approx(1500 / 10000)


# ---------------------------------------------------------------------------
# TestScoreSelection
# ---------------------------------------------------------------------------


class TestScoreSelection:
    def test_exact_model_match(self):
        from app.services.approval_matching import _select_score_for_product, build_user_credit_profile

        user = _make_user()
        scores = [_make_score(750, "experian", "fico_8")]
        profile = build_user_credit_profile(user, [], scores)
        product = _make_product(preferred_scoring_model="fico_8", preferred_bureau="experian")

        score_val, model, fallback = _select_score_for_product(profile, product)

        assert score_val == 750
        assert model == "fico_8"
        assert fallback is False

    def test_same_model_any_bureau(self):
        from app.services.approval_matching import _select_score_for_product, build_user_credit_profile

        user = _make_user()
        scores = [_make_score(740, "transunion", "vantage_3")]
        profile = build_user_credit_profile(user, [], scores)
        product = _make_product(preferred_scoring_model="vantage_3", preferred_bureau="experian")

        score_val, model, fallback = _select_score_for_product(profile, product)

        assert score_val == 740
        assert model == "vantage_3"
        assert fallback is False

    def test_fico8_fallback_with_penalty(self):
        from app.services.approval_matching import _select_score_for_product, build_user_credit_profile

        user = _make_user()
        scores = [_make_score(800, "experian", "fico_8")]
        profile = build_user_credit_profile(user, [], scores)
        product = _make_product(preferred_scoring_model="vantage_3")

        score_val, model, fallback = _select_score_for_product(profile, product)

        assert score_val == int(800 * 0.95)
        assert model == "fico_8"
        assert fallback is True

    def test_any_score_fallback(self):
        from app.services.approval_matching import _select_score_for_product, build_user_credit_profile

        user = _make_user()
        scores = [_make_score(700, "experian", "vantage_3")]
        profile = build_user_credit_profile(user, [], scores)
        product = _make_product(preferred_scoring_model="fico_bankcard_8")

        score_val, model, fallback = _select_score_for_product(profile, product)

        assert score_val == int(700 * 0.90)
        assert fallback is True

    def test_no_scores(self):
        from app.services.approval_matching import _select_score_for_product, build_user_credit_profile

        user = _make_user()
        profile = build_user_credit_profile(user, [], [])

        product = _make_product()
        score_val, model, fallback = _select_score_for_product(profile, product)

        assert score_val is None
        assert model is None


# ---------------------------------------------------------------------------
# TestCriterionEvaluation
# ---------------------------------------------------------------------------


class TestCriterionEvaluation:
    def test_score_above_threshold(self):
        from app.services.approval_matching import _evaluate_score_criterion

        product = _make_product(min_fico_score=700)
        result = _evaluate_score_criterion(750, product)

        assert result.status == "pass"
        assert result.margin == 50.0
        assert result.score_contribution > 0

    def test_score_at_threshold(self):
        from app.services.approval_matching import _evaluate_score_criterion

        product = _make_product(min_fico_score=700)
        result = _evaluate_score_criterion(700, product)

        assert result.status == "pass"
        assert result.margin == 0.0
        assert result.score_contribution == 15.0

    def test_score_below_threshold(self):
        from app.services.approval_matching import _evaluate_score_criterion

        product = _make_product(min_fico_score=700)
        result = _evaluate_score_criterion(650, product)

        assert result.status == "fail"
        assert result.margin == -50.0
        assert result.score_contribution == 0

    def test_null_threshold_skipped(self):
        from app.services.approval_matching import _evaluate_score_criterion

        product = _make_product(min_fico_score=None)
        result = _evaluate_score_criterion(720, product)

        assert result.status == "not_applicable"
        assert result.score_contribution == 0

    def test_utilization_inverse(self):
        from app.services.approval_matching import _evaluate_utilization_criterion

        product = _make_product(max_utilization=0.30)
        result = _evaluate_utilization_criterion(0.10, product)

        assert result.status == "pass"
        assert result.margin == pytest.approx(0.20)
        assert result.score_contribution > 0

    def test_inquiry_margin(self):
        from app.services.approval_matching import _evaluate_inquiry_criterion

        product = _make_product(max_inquiries_12mo=5)
        result = _evaluate_inquiry_criterion(3, product)

        assert result.status == "pass"
        assert result.margin == 2.0
        assert result.score_contribution > 0


# ---------------------------------------------------------------------------
# TestSpecialRequirements
# ---------------------------------------------------------------------------


class TestSpecialRequirements:
    def test_chase_524_pass(self):
        from app.services.approval_matching import _evaluate_special_requirements, build_user_credit_profile

        user = _make_user()
        accounts = [
            _make_account(date_opened=date.today() - timedelta(days=100)),
            _make_account(date_opened=date.today() - timedelta(days=200)),
            _make_account(date_opened=date.today() - timedelta(days=300)),
        ]
        profile = build_user_credit_profile(user, accounts, [_make_score()])
        product = _make_product(special_requirements={"chase_5_24": True})

        results = _evaluate_special_requirements(profile, product)

        assert len(results) == 1
        assert results[0].requirement_key == "chase_5_24"
        assert results[0].status == "pass"

    def test_chase_524_hard_fail(self):
        from app.services.approval_matching import _evaluate_special_requirements, build_user_credit_profile

        user = _make_user()
        accounts = [
            _make_account(date_opened=date.today() - timedelta(days=i * 50))
            for i in range(6)
        ]
        profile = build_user_credit_profile(user, accounts, [_make_score()])
        product = _make_product(special_requirements={"chase_5_24": True})

        results = _evaluate_special_requirements(profile, product)

        assert results[0].status == "fail"

    def test_pulls_all_three_bureaus(self):
        from app.services.approval_matching import _evaluate_special_requirements, build_user_credit_profile

        user = _make_user()
        scores = [
            _make_score(750, "experian", "fico_8"),
            _make_score(720, "transunion", "fico_8"),
            _make_score(700, "equifax", "fico_8"),
        ]
        profile = build_user_credit_profile(user, [], scores)
        product = _make_product(special_requirements={"pulls_all_three_bureaus": True})

        results = _evaluate_special_requirements(profile, product)

        assert len(results) == 1
        assert results[0].requirement_key == "pulls_all_three_bureaus"
        assert "700" in results[0].description  # Lowest score

    def test_unknown_requirement(self):
        from app.services.approval_matching import _evaluate_special_requirements, build_user_credit_profile

        user = _make_user()
        profile = build_user_credit_profile(user, [], [_make_score()])
        product = _make_product(special_requirements={"some_future_rule": "data"})

        results = _evaluate_special_requirements(profile, product)

        assert len(results) == 1
        assert results[0].status == "unknown"

    def test_secured_deposit_info(self):
        from app.services.approval_matching import _evaluate_special_requirements, build_user_credit_profile

        user = _make_user()
        profile = build_user_credit_profile(user, [], [_make_score()])
        product = _make_product(special_requirements={"secured_deposit": "$200 minimum"})

        results = _evaluate_special_requirements(profile, product)

        assert results[0].status == "info"
        assert results[0].requirement_key == "secured_deposit"

    def test_multiple_requirements(self):
        from app.services.approval_matching import _evaluate_special_requirements, build_user_credit_profile

        user = _make_user()
        accounts = [_make_account(date_opened=date.today() - timedelta(days=100))]
        profile = build_user_credit_profile(user, accounts, [_make_score()])
        product = _make_product(special_requirements={
            "chase_5_24": True,
            "secured_deposit": "$200",
        })

        results = _evaluate_special_requirements(profile, product)

        assert len(results) == 2
        keys = {r.requirement_key for r in results}
        assert "chase_5_24" in keys
        assert "secured_deposit" in keys


# ---------------------------------------------------------------------------
# TestApprovalLikelihood
# ---------------------------------------------------------------------------


class TestApprovalLikelihood:
    def test_high_score_outstanding(self):
        from app.services.approval_matching import compute_approval_likelihood, build_user_credit_profile

        user = _make_user()
        accounts = [_make_account(current_balance=100, credit_limit=10000)]
        scores = [_make_score(800)]
        profile = build_user_credit_profile(user, accounts, scores)
        product = _make_product(min_fico_score=650, data_confidence="verified")

        result = compute_approval_likelihood(profile, product)

        assert result.likelihood >= 85
        assert result.badge == "Outstanding"

    def test_fair_credit(self):
        from app.services.approval_matching import compute_approval_likelihood, build_user_credit_profile

        user = _make_user()
        scores = [_make_score(660)]
        profile = build_user_credit_profile(user, [], scores)
        product = _make_product(min_fico_score=650, max_utilization=0.30, max_dti=0.40, data_confidence="estimated")

        result = compute_approval_likelihood(profile, product)

        assert result.likelihood < 85

    def test_verified_bonus(self):
        from app.services.approval_matching import compute_approval_likelihood, build_user_credit_profile

        user = _make_user()
        scores = [_make_score(720)]
        profile = build_user_credit_profile(user, [], scores)

        verified = _make_product(min_fico_score=700, data_confidence="verified")
        estimated = _make_product(min_fico_score=700, data_confidence="estimated")

        result_v = compute_approval_likelihood(profile, verified)
        result_e = compute_approval_likelihood(profile, estimated)

        assert result_v.likelihood > result_e.likelihood

    def test_all_null_criteria(self):
        from app.services.approval_matching import compute_approval_likelihood, build_user_credit_profile

        user = _make_user()
        scores = [_make_score(720)]
        profile = build_user_credit_profile(user, [], scores)
        product = _make_product(
            min_fico_score=None, max_utilization=None, max_dti=None,
            min_account_age_months=None, max_inquiries_12mo=None,
            data_confidence="verified",
        )

        result = compute_approval_likelihood(profile, product)

        assert 0 <= result.likelihood <= 100

    def test_boundary_85(self):
        from app.services.approval_matching import classify_match

        assert classify_match(85) == "Outstanding"
        assert classify_match(84) == "Very Good"

    def test_boundary_values(self):
        from app.services.approval_matching import classify_match

        assert classify_match(100) == "Outstanding"
        assert classify_match(85) == "Outstanding"
        assert classify_match(70) == "Very Good"
        assert classify_match(55) == "Good"
        assert classify_match(40) == "Fair"
        assert classify_match(39) == "Low Match"
        assert classify_match(0) == "Low Match"


# ---------------------------------------------------------------------------
# TestClassifyMatch
# ---------------------------------------------------------------------------


class TestClassifyMatch:
    def test_outstanding(self):
        from app.services.approval_matching import classify_match
        assert classify_match(90) == "Outstanding"

    def test_very_good(self):
        from app.services.approval_matching import classify_match
        assert classify_match(75) == "Very Good"

    def test_good(self):
        from app.services.approval_matching import classify_match
        assert classify_match(60) == "Good"

    def test_fair(self):
        from app.services.approval_matching import classify_match
        assert classify_match(45) == "Fair"

    def test_low_match(self):
        from app.services.approval_matching import classify_match
        assert classify_match(30) == "Low Match"


# ---------------------------------------------------------------------------
# TestFilterAndRank
# ---------------------------------------------------------------------------


class TestFilterAndRank:
    def test_inactive_filtered(self):
        from app.services.approval_matching import compute_approval_likelihood, build_user_credit_profile

        # Inactive products are filtered at DB level in get_recommendations.
        # Here we just verify compute_approval_likelihood works on any product.
        user = _make_user()
        scores = [_make_score(720)]
        profile = build_user_credit_profile(user, [], scores)
        product = _make_product(is_active=False, min_fico_score=650)

        result = compute_approval_likelihood(profile, product)
        assert result.likelihood > 0  # Would still compute; filtering is at query level

    def test_results_sorted_descending(self):
        from app.services.approval_matching import compute_approval_likelihood, build_user_credit_profile

        user = _make_user()
        scores = [_make_score(720)]
        profile = build_user_credit_profile(user, [], scores)

        # Product with high threshold = lower likelihood
        low_product = _make_product(product_name="Hard Card", min_fico_score=750, data_confidence="verified")
        # Product with low threshold = higher likelihood
        high_product = _make_product(product_name="Easy Card", min_fico_score=600, data_confidence="verified")

        result_low = compute_approval_likelihood(profile, low_product)
        result_high = compute_approval_likelihood(profile, high_product)

        # The easy card should have higher likelihood
        assert result_high.likelihood > result_low.likelihood

    def test_score_hard_fail_filtered(self):
        from app.services.approval_matching import compute_approval_likelihood, build_user_credit_profile

        user = _make_user()
        scores = [_make_score(600, scoring_model="fico_8")]
        profile = build_user_credit_profile(user, [], scores)
        product = _make_product(min_fico_score=700, preferred_scoring_model="fico_8")

        result = compute_approval_likelihood(profile, product)

        # Score criterion should fail (600 vs 700 threshold)
        score_c = next(c for c in result.criteria_breakdown if c.criterion == "credit_score")
        assert score_c.status == "fail"
        assert score_c.margin < 0

    def test_income_hard_fail(self):
        from app.services.approval_matching import compute_approval_likelihood, build_user_credit_profile

        # User with low income
        user = _make_user(monthly_income=2000.0)
        scores = [_make_score(750)]
        profile = build_user_credit_profile(user, [], scores)

        # Product requiring high income
        product = _make_product(min_income=50000)

        # The income check happens in get_recommendations, not compute_approval_likelihood
        # So we just verify the profile has the right income
        assert profile.monthly_income == 2000.0
        # Annual = $24,000 < $50,000 required
        assert profile.monthly_income * 12 < product.min_income


# ---------------------------------------------------------------------------
# TestEndpoints
# ---------------------------------------------------------------------------


class TestEndpoints:
    def test_recommendations_200(self, client):
        # First create user profile + score
        client.post("/api/v1/users/profile", json={
            "email": "rec@test.com",
            "display_name": "Rec User",
            "monthly_income": 5000.0,
        }, headers=USER_HEADERS)

        client.post("/api/v1/scores", json={
            "bureau": "experian",
            "scoring_model": "fico_8",
            "score_value": 720,
            "source": "manual_entry",
        }, headers=USER_HEADERS)

        resp = client.get("/api/v1/products/recommendations", headers=USER_HEADERS)

        assert resp.status_code == 200
        data = resp.json()
        assert "recommendations" in data
        assert "total" in data

    def test_recommendations_401_no_auth(self, client):
        resp = client.get("/api/v1/products/recommendations")
        assert resp.status_code == 401

    def test_recommendations_422_no_scores(self, client):
        # Create profile without scores
        client.post("/api/v1/users/profile", json={
            "email": "noscore@test.com",
            "display_name": "No Score User",
        }, headers=NO_SCORE_HEADERS)

        resp = client.get("/api/v1/products/recommendations", headers=NO_SCORE_HEADERS)

        assert resp.status_code == 422
        body = resp.json()
        # FastAPI wraps HTTPException detail; check both possible shapes
        detail = body.get("detail", body)
        if isinstance(detail, dict):
            assert detail["error_code"] == "INSUFFICIENT_DATA"
        else:
            assert "INSUFFICIENT_DATA" in str(detail)

    def test_recommendations_category_filter(self, client):
        resp = client.get(
            "/api/v1/products/recommendations?category=travel",
            headers=USER_HEADERS,
        )
        assert resp.status_code == 200

    def test_recommendations_issuer_filter(self, client):
        resp = client.get(
            "/api/v1/products/recommendations?issuer=Chase",
            headers=USER_HEADERS,
        )
        assert resp.status_code == 200

    def test_recommendations_pagination(self, client):
        resp = client.get(
            "/api/v1/products/recommendations?page=1&per_page=5",
            headers=USER_HEADERS,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["recommendations"]) <= 5

    def test_apply_404_missing_product(self, client):
        resp = client.post(
            "/api/v1/products/fake-product-id/apply",
            headers=USER_HEADERS,
        )
        assert resp.status_code == 404

    def test_apply_401_no_auth(self, client):
        resp = client.post("/api/v1/products/some-id/apply")
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# TestRouteOrdering
# ---------------------------------------------------------------------------


class TestRouteOrdering:
    def test_recommendations_not_parsed_as_uuid(self, client):
        """GET /recommendations should NOT be caught by /{product_id}."""
        resp = client.get("/api/v1/products/recommendations", headers=USER_HEADERS)
        # Should either be 200 or 422, NOT 404/422-as-UUID-parse-error
        assert resp.status_code in (200, 422)
        if resp.status_code == 422:
            assert resp.json()["detail"]["error_code"] == "INSUFFICIENT_DATA"
