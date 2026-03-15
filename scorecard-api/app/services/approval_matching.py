"""ApprovalMatchingService — personalized card recommendation engine.

Pure-function pattern: DB reads happen once in the entry point; all matching
logic receives data as parameters.  Scores products against the user's credit
profile to produce an approval likelihood (0-100) with criteria breakdown.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.models.account import Account, AccountType
from app.models.product import Product, DataConfidence
from app.models.score import Score
from app.models.user import User
from app.utils import enum_val

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass
class UserCreditProfile:
    """Assembled from User + Accounts + Scores."""

    user_id: str
    scores: dict[str, int]  # scoring_model -> best score
    scores_by_bureau: dict[str, dict[str, int]]  # bureau -> {scoring_model: score}
    aggregate_utilization: float | None
    monthly_income: float | None
    total_accounts: int
    accounts_opened_last_24mo: int
    average_account_age_months: float
    estimated_dti: float | None
    account_types: set[str]


@dataclass
class CriterionResult:
    """Result of evaluating a single underwriting criterion."""

    criterion: str
    product_threshold: float | None
    user_value: float | None
    status: str  # pass, fail, unknown, not_applicable
    margin: float | None
    score_contribution: float


@dataclass
class SpecialRequirementResult:
    """Result of evaluating a special requirement (e.g., Chase 5/24)."""

    requirement_key: str
    status: str  # pass, fail, unknown, info
    description: str
    detail: str | None = None


@dataclass
class ApprovalResult:
    """Full approval analysis for one product."""

    likelihood: int  # 0-100
    badge: str
    score_used: int | None
    scoring_model_used: str | None
    was_fallback: bool
    criteria_breakdown: list[CriterionResult] = field(default_factory=list)
    special_requirements: list[SpecialRequirementResult] = field(default_factory=list)
    disqualifying_factors: list[str] = field(default_factory=list)


@dataclass
class ProductRecommendation:
    """A product paired with its approval analysis."""

    product: Product
    approval: ApprovalResult


# ---------------------------------------------------------------------------
# Profile builder
# ---------------------------------------------------------------------------


def build_user_credit_profile(
    user: User, accounts: list[Account], scores: list[Score]
) -> UserCreditProfile:
    """Assemble a UserCreditProfile from ORM objects."""
    today = date.today()
    cutoff_24mo = today - timedelta(days=730)

    # Best score per scoring model
    best_scores: dict[str, int] = {}
    scores_by_bureau: dict[str, dict[str, int]] = {}
    for s in scores:
        model = enum_val(s.scoring_model)
        bureau = s.bureau.lower() if s.bureau else "unknown"
        val = s.score_value
        if model not in best_scores or val > best_scores[model]:
            best_scores[model] = val
        scores_by_bureau.setdefault(bureau, {})
        if model not in scores_by_bureau[bureau] or val > scores_by_bureau[bureau][model]:
            scores_by_bureau[bureau][model] = val

    # Open accounts
    open_accounts = [a for a in accounts if a.date_closed is None]

    # Aggregate utilization from open credit accounts
    credit_cards = [
        a for a in open_accounts
        if (a.account_type == AccountType.CREDIT_CARD.value or a.account_type == AccountType.CREDIT_CARD)
        and a.credit_limit and a.credit_limit > 0
    ]
    aggregate_util: float | None = None
    if credit_cards:
        total_balance = sum(a.current_balance or 0 for a in credit_cards)
        total_limit = sum(a.credit_limit for a in credit_cards)
        aggregate_util = total_balance / total_limit if total_limit > 0 else 0.0

    # Accounts opened in last 24 months
    opened_24mo = sum(
        1 for a in accounts
        if a.date_opened and a.date_opened >= cutoff_24mo
    )

    # Average account age
    open_with_date = [
        a for a in open_accounts
        if a.date_opened is not None and not a.is_authorized_user
    ]
    if open_with_date:
        total_months = sum(
            max(0, (today - a.date_opened).days) / 30.44
            for a in open_with_date
        )
        avg_age = total_months / len(open_with_date)
    else:
        avg_age = 0.0

    # DTI
    estimated_dti: float | None = None
    if user.monthly_income and user.monthly_income > 0:
        total_monthly = sum(a.monthly_payment or 0 for a in open_accounts)
        estimated_dti = total_monthly / user.monthly_income

    # Account types
    account_types = set()
    for a in open_accounts:
        t = enum_val(a.account_type)
        account_types.add(t)

    return UserCreditProfile(
        user_id=user.user_id,
        scores=best_scores,
        scores_by_bureau=scores_by_bureau,
        aggregate_utilization=aggregate_util,
        monthly_income=user.monthly_income,
        total_accounts=len(accounts),
        accounts_opened_last_24mo=opened_24mo,
        average_account_age_months=avg_age,
        estimated_dti=estimated_dti,
        account_types=account_types,
    )


# ---------------------------------------------------------------------------
# Score selection
# ---------------------------------------------------------------------------


def _select_score_for_product(
    profile: UserCreditProfile, product: Product
) -> tuple[int | None, str | None, bool]:
    """Select the best score for evaluating a product.

    Fallback chain:
    1. Exact model + bureau match
    2. Same model, any bureau
    3. FICO 8, any bureau (5% penalty)
    4. Any available score (10% penalty)

    Returns (score_value, model_used, was_fallback).
    """
    pref_model = enum_val(product.preferred_scoring_model) if product.preferred_scoring_model else None

    pref_bureau = product.preferred_bureau
    if pref_bureau:
        pref_bureau = pref_bureau.lower()

    # 1. Exact match: preferred model + preferred bureau
    if pref_model and pref_bureau:
        bureau_scores = profile.scores_by_bureau.get(pref_bureau, {})
        if pref_model in bureau_scores:
            return bureau_scores[pref_model], pref_model, False

    # 2. Same model, any bureau
    if pref_model and pref_model in profile.scores:
        return profile.scores[pref_model], pref_model, False

    # 3. FICO 8 fallback with 5% penalty
    if "fico_8" in profile.scores and pref_model != "fico_8":
        raw = profile.scores["fico_8"]
        penalized = int(raw * 0.95)
        return penalized, "fico_8", True

    # 4. Any available score with 10% penalty
    if profile.scores:
        best_model = max(profile.scores, key=lambda m: profile.scores[m])
        raw = profile.scores[best_model]
        penalized = int(raw * 0.90)
        return penalized, best_model, True

    return None, None, False


# ---------------------------------------------------------------------------
# Criterion evaluators (pure functions)
# ---------------------------------------------------------------------------


def _evaluate_score_criterion(
    user_score: int | None, product: Product
) -> CriterionResult:
    """0-30 points, margin-based."""
    if product.min_fico_score is None:
        return CriterionResult(
            criterion="credit_score",
            product_threshold=None,
            user_value=float(user_score) if user_score else None,
            status="not_applicable",
            margin=None,
            score_contribution=0,
        )
    if user_score is None:
        return CriterionResult(
            criterion="credit_score",
            product_threshold=float(product.min_fico_score),
            user_value=None,
            status="unknown",
            margin=None,
            score_contribution=0,
        )

    margin = user_score - product.min_fico_score
    if margin >= 0:
        # Scale: 0 margin = 15pts, 50+ margin = 30pts
        pts = min(30, 15 + margin * 0.3)
        return CriterionResult(
            criterion="credit_score",
            product_threshold=float(product.min_fico_score),
            user_value=float(user_score),
            status="pass",
            margin=float(margin),
            score_contribution=pts,
        )
    else:
        return CriterionResult(
            criterion="credit_score",
            product_threshold=float(product.min_fico_score),
            user_value=float(user_score),
            status="fail",
            margin=float(margin),
            score_contribution=0,
        )


def _evaluate_utilization_criterion(
    user_util: float | None, product: Product
) -> CriterionResult:
    """0-15 points, inverse (lower is better)."""
    if product.max_utilization is None:
        return CriterionResult(
            criterion="utilization",
            product_threshold=None,
            user_value=user_util,
            status="not_applicable",
            margin=None,
            score_contribution=0,
        )
    if user_util is None:
        return CriterionResult(
            criterion="utilization",
            product_threshold=product.max_utilization,
            user_value=None,
            status="unknown",
            margin=None,
            score_contribution=0,
        )

    margin = product.max_utilization - user_util  # positive = good
    if margin >= 0:
        pts = min(15, 8 + margin * 30)
        return CriterionResult(
            criterion="utilization",
            product_threshold=product.max_utilization,
            user_value=user_util,
            status="pass",
            margin=margin,
            score_contribution=pts,
        )
    else:
        return CriterionResult(
            criterion="utilization",
            product_threshold=product.max_utilization,
            user_value=user_util,
            status="fail",
            margin=margin,
            score_contribution=0,
        )


def _evaluate_dti_criterion(
    user_dti: float | None, product: Product
) -> CriterionResult:
    """0-15 points, inverse (lower is better)."""
    if product.max_dti is None:
        return CriterionResult(
            criterion="dti",
            product_threshold=None,
            user_value=user_dti,
            status="not_applicable",
            margin=None,
            score_contribution=0,
        )
    if user_dti is None:
        return CriterionResult(
            criterion="dti",
            product_threshold=product.max_dti,
            user_value=None,
            status="not_applicable",
            margin=None,
            score_contribution=0,
        )

    margin = product.max_dti - user_dti  # positive = good
    if margin >= 0:
        pts = min(15, 8 + margin * 30)
        return CriterionResult(
            criterion="dti",
            product_threshold=product.max_dti,
            user_value=user_dti,
            status="pass",
            margin=margin,
            score_contribution=pts,
        )
    else:
        return CriterionResult(
            criterion="dti",
            product_threshold=product.max_dti,
            user_value=user_dti,
            status="fail",
            margin=margin,
            score_contribution=0,
        )


def _evaluate_account_age_criterion(
    avg_age_months: float, product: Product
) -> CriterionResult:
    """0-10 points."""
    if product.min_account_age_months is None:
        return CriterionResult(
            criterion="account_age",
            product_threshold=None,
            user_value=avg_age_months,
            status="not_applicable",
            margin=None,
            score_contribution=0,
        )

    margin = avg_age_months - product.min_account_age_months
    if margin >= 0:
        pts = min(10, 5 + margin * 0.1)
        return CriterionResult(
            criterion="account_age",
            product_threshold=float(product.min_account_age_months),
            user_value=avg_age_months,
            status="pass",
            margin=margin,
            score_contribution=pts,
        )
    else:
        return CriterionResult(
            criterion="account_age",
            product_threshold=float(product.min_account_age_months),
            user_value=avg_age_months,
            status="fail",
            margin=margin,
            score_contribution=0,
        )


def _evaluate_inquiry_criterion(
    accounts_opened_24mo: int, product: Product
) -> CriterionResult:
    """0-10 points."""
    if product.max_inquiries_12mo is None:
        return CriterionResult(
            criterion="inquiries",
            product_threshold=None,
            user_value=float(accounts_opened_24mo),
            status="not_applicable",
            margin=None,
            score_contribution=0,
        )

    margin = product.max_inquiries_12mo - accounts_opened_24mo
    if margin >= 0:
        pts = min(10, 5 + margin * 1.5)
        return CriterionResult(
            criterion="inquiries",
            product_threshold=float(product.max_inquiries_12mo),
            user_value=float(accounts_opened_24mo),
            status="pass",
            margin=float(margin),
            score_contribution=pts,
        )
    else:
        return CriterionResult(
            criterion="inquiries",
            product_threshold=float(product.max_inquiries_12mo),
            user_value=float(accounts_opened_24mo),
            status="fail",
            margin=float(margin),
            score_contribution=0,
        )


# ---------------------------------------------------------------------------
# Special requirements
# ---------------------------------------------------------------------------


def _format_requirement_key(key: str) -> str:
    """Convert a snake_case requirement key to a human-readable label."""
    return key.replace("_", " ").title()


# Keys that are metadata / configuration, not user-facing requirements
_SKIP_KEYS = frozenset({
    "description",
    "deposit_range_cents",
    "credit_limit_cents",
    "min_credit_limit",
})

# Human-readable descriptions for known requirement keys
_REQUIREMENT_DISPLAY: dict[str, tuple[str, str]] = {
    # (description, detail)
    "charge_card": (
        "Charge card — no pre-set spending limit",
        "Pay-in-full expected each month; no revolving balance",
    ),
    "existing_amex_soft_pull": (
        "Existing Amex cardholders may get a soft pull",
        "Amex typically does a soft pull for current cardholders",
    ),
    "amex_apply_with_confidence": (
        "Apply With Confidence pre-check available",
        "Check your approval odds without a hard inquiry",
    ),
    "once_per_lifetime_bonus": (
        "One sign-up bonus per card per lifetime",
        "You cannot receive the welcome bonus if you've had it before",
    ),
    "one_card_per_5_days": (
        "Max one approval per 5 days",
        "Amex limits approvals to one card every 5 days",
    ),
    "two_cards_per_90_days": (
        "Max two approvals per 90 days",
        "Amex limits approvals to two cards every 90 days",
    ),
    "one_app_per_6mo": (
        "One application per 6 months",
        "This issuer limits applications to once every 6 months",
    ),
    "no_sapphire_bonus_48mo": (
        "No Sapphire bonus in past 48 months",
        "Cannot have received a Sapphire sign-up bonus in the last 4 years",
    ),
    "no_current_sapphire": (
        "Cannot hold another Sapphire card",
        "You must not currently hold a Sapphire Preferred or Reserve",
    ),
    "no_bonus_48mo": (
        "No bonus on this card family in past 48 months",
        "Bonus restricted if you received one on the same card family recently",
    ),
    "no_bonus_24mo": (
        "No bonus on this card in past 24 months",
        "Bonus restricted if you received one on the same card recently",
    ),
    "citi_48mo_bonus_rule": (
        "Citi 48-month bonus restriction",
        "No bonus if you received one on the same card family in past 48 months",
    ),
    "secured_deposit_required": (
        "Security deposit required",
        "A refundable deposit is needed to open this card",
    ),
    "requires_bank_account": (
        "Bank account required",
        "You need a checking or savings account to apply",
    ),
    "no_pending_bankruptcy": (
        "No pending bankruptcy",
        "Applications are declined if you have a pending bankruptcy",
    ),
    "student_status_required": (
        "Student status required",
        "This card is designed for current students",
    ),
    "good_grade_bonus": (
        "GPA bonus available",
        "$20 statement credit each year your GPA is 3.0 or higher",
    ),
    "auto_review_6mo": (
        "Automatic upgrade review after 6 months",
        "Your account is reviewed for a credit line increase after 6 months",
    ),
    "auto_review_7mo": (
        "Automatic upgrade review after 7 months",
        "Your account is reviewed monthly for unsecured upgrade starting at 7 months",
    ),
}


def _evaluate_special_requirements(
    profile: UserCreditProfile, product: Product
) -> list[SpecialRequirementResult]:
    """Evaluate product-specific requirements like Chase 5/24."""
    reqs = product.special_requirements
    if not reqs:
        return []

    results: list[SpecialRequirementResult] = []

    for key, value in reqs.items():
        # Skip metadata keys that aren't user-facing requirements
        if key in _SKIP_KEYS:
            continue

        if key == "chase_5_24":
            count = profile.accounts_opened_last_24mo
            if count < 5:
                results.append(SpecialRequirementResult(
                    requirement_key="chase_5_24",
                    status="pass",
                    description=f"5/24 rule: {count}/5 new accounts in 24 months",
                    detail=f"You have {count} new accounts, under the 5-account limit",
                ))
            else:
                results.append(SpecialRequirementResult(
                    requirement_key="chase_5_24",
                    status="fail",
                    description=f"5/24 rule: {count}/5 new accounts in 24 months",
                    detail=f"Chase will auto-decline applications with 5+ new accounts in 24 months",
                ))

        elif key == "pulls_all_three_bureaus":
            all_scores = []
            for bureau_scores in profile.scores_by_bureau.values():
                all_scores.extend(bureau_scores.values())
            if all_scores:
                lowest = min(all_scores)
                results.append(SpecialRequirementResult(
                    requirement_key="pulls_all_three_bureaus",
                    status="info",
                    description=f"Pulls all three bureaus. Lowest bureau score: {lowest}",
                    detail="This issuer checks all three credit bureaus",
                ))
            else:
                results.append(SpecialRequirementResult(
                    requirement_key="pulls_all_three_bureaus",
                    status="unknown",
                    description="Pulls all three bureaus — no bureau scores available",
                ))

        elif key == "secured_deposit":
            results.append(SpecialRequirementResult(
                requirement_key="secured_deposit",
                status="info",
                description=f"Requires security deposit: {value}",
                detail=str(value) if value else None,
            ))

        elif key.startswith("max_") and key.endswith("_cards"):
            # Issuer card limits: max_amex_credit_cards, max_capital_one_cards, etc.
            issuer_part = key.replace("max_", "").replace("_cards", "").replace("_credit", "")
            issuer_name = _format_requirement_key(issuer_part)
            max_count = int(value) if isinstance(value, (int, float)) else value
            results.append(SpecialRequirementResult(
                requirement_key=key,
                status="info",
                description=f"Max {max_count} {issuer_name} cards",
                detail=f"This issuer limits you to {max_count} personal cards",
            ))

        elif key == "max_new_accounts_24mo":
            max_count = int(value) if isinstance(value, (int, float)) else value
            count = profile.accounts_opened_last_24mo
            results.append(SpecialRequirementResult(
                requirement_key=key,
                status="pass" if count < max_count else "fail",
                description=f"Max {max_count} new accounts in 24 months ({count} currently)",
                detail=f"This issuer strongly weights low recent account openings",
            ))

        elif key == "credit_tier":
            tier_label = str(value).title() if value else "Fair"
            results.append(SpecialRequirementResult(
                requirement_key=key,
                status="info",
                description=f"Designed for {tier_label} credit",
                detail=f"This card targets applicants with {tier_label.lower()} credit profiles",
            ))

        elif key in _REQUIREMENT_DISPLAY:
            desc, detail = _REQUIREMENT_DISPLAY[key]
            results.append(SpecialRequirementResult(
                requirement_key=key,
                status="info",
                description=desc,
                detail=detail,
            ))

        else:
            # Fallback: format the key nicely
            results.append(SpecialRequirementResult(
                requirement_key=key,
                status="info",
                description=_format_requirement_key(key),
                detail=str(value) if value and value is not True else None,
            ))

    return results


# ---------------------------------------------------------------------------
# Likelihood computation
# ---------------------------------------------------------------------------


def compute_approval_likelihood(
    profile: UserCreditProfile, product: Product
) -> ApprovalResult:
    """Run all criteria and produce an overall approval likelihood."""
    score_val, model_used, was_fallback = _select_score_for_product(profile, product)

    criteria = [
        _evaluate_score_criterion(score_val, product),
        _evaluate_utilization_criterion(profile.aggregate_utilization, product),
        _evaluate_dti_criterion(profile.estimated_dti, product),
        _evaluate_account_age_criterion(profile.average_account_age_months, product),
        _evaluate_inquiry_criterion(profile.accounts_opened_last_24mo, product),
    ]

    special_reqs = _evaluate_special_requirements(profile, product)

    # Calculate points
    max_points_map = {
        "credit_score": 30,
        "utilization": 15,
        "dti": 15,
        "account_age": 10,
        "inquiries": 10,
    }

    total_points = 0.0
    max_achievable = 0.0
    disqualifying: list[str] = []

    for c in criteria:
        if c.status == "not_applicable":
            continue
        max_achievable += max_points_map.get(c.criterion, 0)
        total_points += c.score_contribution
        if c.status == "fail" and c.criterion == "credit_score" and c.margin is not None and c.margin < -50:
            disqualifying.append(f"Credit score {int(c.user_value or 0)} is {int(abs(c.margin))} points below minimum {int(c.product_threshold or 0)}")

    # Data confidence bonus
    confidence = enum_val(product.data_confidence)
    if confidence == DataConfidence.VERIFIED.value:
        total_points += 5
        max_achievable += 5
    elif confidence == DataConfidence.COMMUNITY.value:
        max_achievable += 5
    elif confidence == DataConfidence.ESTIMATED.value:
        total_points -= 5
        max_achievable += 5

    # Special requirements bonus
    for req in special_reqs:
        if req.status == "pass":
            total_points += 10
            max_achievable += 10
        elif req.status == "fail":
            total_points -= 5
            max_achievable += 10
            disqualifying.append(f"Failed: {req.description}")
        elif req.status == "unknown":
            max_achievable += 10
        # info: no adjustment

    # Normalize to 0-100
    if max_achievable > 0:
        likelihood = int(max(0, min(100, (total_points / max_achievable) * 100)))
    else:
        likelihood = 50  # No criteria to evaluate = neutral

    badge = classify_match(likelihood)

    return ApprovalResult(
        likelihood=likelihood,
        badge=badge,
        score_used=score_val,
        scoring_model_used=model_used,
        was_fallback=was_fallback,
        criteria_breakdown=criteria,
        special_requirements=special_reqs,
        disqualifying_factors=disqualifying,
    )


def classify_match(likelihood: int) -> str:
    """Classify likelihood into a badge level."""
    if likelihood >= 85:
        return "Outstanding"
    elif likelihood >= 70:
        return "Very Good"
    elif likelihood >= 55:
        return "Good"
    elif likelihood >= 40:
        return "Fair"
    else:
        return "Low Match"


# ---------------------------------------------------------------------------
# Entry point — single DB read
# ---------------------------------------------------------------------------


def get_recommendations(
    user_id: str,
    db: Session,
    category: str | None = None,
    issuer: str | None = None,
) -> list[ProductRecommendation] | None:
    """Load data, build profile, score all products, filter and rank.

    Returns None if the user has no scores (caller should raise 422).
    Returns [] if scores exist but no products match.

    Uses get_authed_db() session which has RLS set. Products table has no
    RLS so querying it on the same session works fine.
    """
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        return None

    accounts = db.query(Account).filter(Account.user_id == user_id).all()
    scores = db.query(Score).filter(Score.user_id == user_id).all()

    if not scores:
        return None

    # Products (shared data, no RLS)
    product_query = db.query(Product).filter(Product.is_active.is_(True))
    if category:
        product_query = product_query.filter(Product.category == category)
    if issuer:
        product_query = product_query.filter(Product.issuer == issuer)
    products = product_query.all()

    profile = build_user_credit_profile(user, accounts, scores)

    recommendations: list[ProductRecommendation] = []
    for product in products:
        result = compute_approval_likelihood(profile, product)

        # Filter out hard-fail products
        has_hard_fail = False

        # Score hard-fail: more than 50 points below minimum
        score_criterion = next((c for c in result.criteria_breakdown if c.criterion == "credit_score"), None)
        if score_criterion and score_criterion.status == "fail" and score_criterion.margin is not None and score_criterion.margin < -50:
            has_hard_fail = True

        # Income hard-fail
        if product.min_income is not None and profile.monthly_income is not None:
            annual = profile.monthly_income * 12
            if annual < product.min_income:
                has_hard_fail = True
                result.disqualifying_factors.append(
                    f"Annual income ${annual:,.0f} below minimum ${product.min_income:,}"
                )

        # Chase 5/24 hard-fail
        chase_req = next((r for r in result.special_requirements if r.requirement_key == "chase_5_24" and r.status == "fail"), None)
        if chase_req:
            has_hard_fail = True

        if has_hard_fail:
            continue

        recommendations.append(ProductRecommendation(product=product, approval=result))

    # Sort descending by likelihood
    recommendations.sort(key=lambda r: r.approval.likelihood, reverse=True)

    return recommendations
