"""CreditDiagnosticService — 5-factor FICO breakdown engine.

Pure rule-based analysis of a user's credit profile.  Each of the five
FICO factors is assessed by an independent pure function receiving data
lists (no DB calls inside assessors).  The service handles caching,
staleness detection, and products contextualization.

Reuses UTILIZATION_BANDS from score_simulation (LOCKED — do not redefine).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field, asdict
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.account import Account, AccountType
from app.models.diagnostic import DiagnosticResult, FactorStatus, StalenessTrigger
from app.models.product import Product
from app.models.score import Score
from app.services.compliance.base import ComplianceResult, ContentType
from app.services.compliance.validator import CROAComplianceValidator
from app.services.score_simulation import UTILIZATION_BANDS

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# FICO factor weights (FICO 8 standard)
# ---------------------------------------------------------------------------
FACTOR_WEIGHTS = {
    "payment_history": 0.35,
    "utilization": 0.30,
    "credit_age": 0.15,
    "credit_mix": 0.10,
    "inquiries": 0.10,
}

# Maximum possible FICO score
MAX_SCORE = 850

# Compliance validator singleton
_compliance_validator: CROAComplianceValidator | None = None


def _get_compliance_validator() -> CROAComplianceValidator:
    global _compliance_validator
    if _compliance_validator is None:
        _compliance_validator = CROAComplianceValidator()
    return _compliance_validator


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------

@dataclass
class SpecificItem:
    """A specific account or condition contributing to a factor assessment."""

    account_id: str | None
    creditor_name: str
    description: str
    impact_estimate_low: int
    impact_estimate_high: int
    recommended_action: str


@dataclass
class FactorAssessment:
    """Assessment of a single FICO factor."""

    factor_name: str
    weight: float
    status: str  # FactorStatus value
    contribution_estimate_low: int
    contribution_estimate_high: int
    specific_items: list[SpecificItem] = field(default_factory=list)
    remediation_estimate_low: int = 0
    remediation_estimate_high: int = 0
    recommended_action: str = ""
    statistical_framing: str = ""
    data_source: str = "community_data"


@dataclass
class DiagnosticReport:
    """Complete 5-factor diagnostic report."""

    user_id: str
    factors: list[FactorAssessment]
    primary_drag_factor: str
    overall_score_potential: int
    ranked_actions: list[str]
    generated_at: datetime
    expires_at: datetime | None
    # Snapshot data for staleness detection
    snapshot_score: int | None = None
    snapshot_utilization: float | None = None
    snapshot_account_count: int = 0


# ---------------------------------------------------------------------------
# Assessors — pure functions, no DB calls
# ---------------------------------------------------------------------------

def assess_payment_history(
    accounts: list[Account], scores: list[Score]
) -> FactorAssessment:
    """Assess payment history factor based on late payments and collections."""
    total_lates_30 = sum(a.late_payments_30 or 0 for a in accounts)
    total_lates_60 = sum(a.late_payments_60 or 0 for a in accounts)
    total_lates_90 = sum(a.late_payments_90 or 0 for a in accounts)
    total_lates = total_lates_30 + total_lates_60 + total_lates_90

    collections = [a for a in accounts if a.account_type == AccountType.COLLECTION.value or a.account_type == AccountType.COLLECTION]

    specific_items: list[SpecificItem] = []
    today = date.today()

    # Assess each account with late payments
    for acct in accounts:
        lates = (acct.late_payments_30 or 0) + (acct.late_payments_60 or 0) + (acct.late_payments_90 or 0)
        if lates == 0:
            continue

        # Recency decay: impact reduces over time
        months_since_open = 0
        if acct.date_opened:
            months_since_open = max(0, (today - acct.date_opened).days // 30)

        # Severity weighting
        severity = (acct.late_payments_30 or 0) * 1 + (acct.late_payments_60 or 0) * 2 + (acct.late_payments_90 or 0) * 3

        # Recency decay: ~50% after 24mo, ~75% after 48mo
        if months_since_open > 48:
            decay = 0.25
        elif months_since_open > 24:
            decay = 0.50
        else:
            decay = 1.0

        impact_low = int(severity * 5 * decay)
        impact_high = int(severity * 10 * decay)

        specific_items.append(SpecificItem(
            account_id=acct.id,
            creditor_name=acct.creditor_name,
            description=f"{lates} late payment(s) on {acct.creditor_name}",
            impact_estimate_low=impact_low,
            impact_estimate_high=impact_high,
            recommended_action=f"Set up autopay on {acct.creditor_name} to prevent future late payments",
        ))

    # Collections as severe negatives
    for acct in collections:
        specific_items.append(SpecificItem(
            account_id=acct.id,
            creditor_name=acct.creditor_name,
            description=f"Collection account from {acct.creditor_name}",
            impact_estimate_low=30,
            impact_estimate_high=80,
            recommended_action=f"Negotiate pay-for-delete or dispute if inaccurate for {acct.creditor_name}",
        ))

    # Calculate total remediation potential
    total_remediation_low = sum(item.impact_estimate_low for item in specific_items)
    total_remediation_high = sum(item.impact_estimate_high for item in specific_items)

    # Determine status
    if total_lates_90 > 0 or len(collections) > 0:
        status = FactorStatus.CRITICAL.value
    elif total_lates > 0:
        status = FactorStatus.NEEDS_ATTENTION.value
    else:
        status = FactorStatus.GOOD.value

    # Contribution estimate (negative impact on score)
    contribution_low = -total_remediation_high  # Worst case negative
    contribution_high = -total_remediation_low  # Best case negative

    framing = "Based on community-reported data, late payments typically reduce scores by 60-110 points depending on severity and recency."
    action = "Maintain on-time payments for all accounts. Late payments have the largest single impact on your score."
    if specific_items:
        action = specific_items[0].recommended_action

    return FactorAssessment(
        factor_name="payment_history",
        weight=FACTOR_WEIGHTS["payment_history"],
        status=status,
        contribution_estimate_low=contribution_low,
        contribution_estimate_high=contribution_high,
        specific_items=specific_items,
        remediation_estimate_low=total_remediation_low,
        remediation_estimate_high=total_remediation_high,
        recommended_action=action,
        statistical_framing=framing,
        data_source="community_data",
    )


def assess_utilization(accounts: list[Account]) -> FactorAssessment:
    """Assess credit utilization factor using UTILIZATION_BANDS."""
    credit_cards = [
        a for a in accounts
        if (a.account_type == AccountType.CREDIT_CARD.value or a.account_type == AccountType.CREDIT_CARD)
        and a.credit_limit
        and a.credit_limit > 0
        and a.date_closed is None
    ]

    if not credit_cards:
        return FactorAssessment(
            factor_name="utilization",
            weight=FACTOR_WEIGHTS["utilization"],
            status=FactorStatus.GOOD.value,
            contribution_estimate_low=0,
            contribution_estimate_high=0,
            recommended_action="Open a credit card to establish a utilization history.",
            statistical_framing="Utilization data not available — no open revolving accounts with limits.",
            data_source="community_data",
        )

    total_balance = sum(a.current_balance or 0 for a in credit_cards)
    total_limit = sum(a.credit_limit for a in credit_cards)
    aggregate_util = total_balance / total_limit if total_limit > 0 else 0.0

    # Find worst offender
    worst_card = max(credit_cards, key=lambda a: (a.current_balance or 0) / a.credit_limit)
    worst_util = (worst_card.current_balance or 0) / worst_card.credit_limit

    # Map to utilization band
    band_label = "severe"
    for low, high, label, _factor in UTILIZATION_BANDS:
        if low <= aggregate_util < high:
            band_label = label
            break

    specific_items: list[SpecificItem] = []

    # Specific item for worst card
    if worst_util > 0.09:
        target_balance = worst_card.credit_limit * 0.09
        paydown_amount = max(0, (worst_card.current_balance or 0) - target_balance)
        util_pct = int(worst_util * 100)
        specific_items.append(SpecificItem(
            account_id=worst_card.id,
            creditor_name=worst_card.creditor_name,
            description=f"{util_pct}% utilization on {worst_card.creditor_name}",
            impact_estimate_low=10,
            impact_estimate_high=40,
            recommended_action=f"Pay ${paydown_amount:,.0f} on {worst_card.creditor_name} before statement close to bring utilization from {util_pct}% to under 9%",
        ))

    # Status thresholds
    if aggregate_util >= 0.50:
        status = FactorStatus.CRITICAL.value
        remediation_low = 20
        remediation_high = 60
    elif aggregate_util >= 0.30:
        status = FactorStatus.NEEDS_ATTENTION.value
        remediation_low = 10
        remediation_high = 35
    elif aggregate_util >= 0.10:
        status = FactorStatus.NEEDS_ATTENTION.value
        remediation_low = 5
        remediation_high = 15
    else:
        status = FactorStatus.GOOD.value
        remediation_low = 0
        remediation_high = 0

    agg_pct = int(aggregate_util * 100)
    framing = f"Your aggregate utilization is {agg_pct}% ({band_label} band). Community data suggests keeping utilization below 9% for optimal score impact."
    action = f"Pay down balances to bring aggregate utilization from {agg_pct}% to under 9%."
    if specific_items:
        action = specific_items[0].recommended_action

    return FactorAssessment(
        factor_name="utilization",
        weight=FACTOR_WEIGHTS["utilization"],
        status=status,
        contribution_estimate_low=-remediation_high,
        contribution_estimate_high=-remediation_low,
        specific_items=specific_items,
        remediation_estimate_low=remediation_low,
        remediation_estimate_high=remediation_high,
        recommended_action=action,
        statistical_framing=framing,
        data_source="community_data",
    )


def assess_credit_age(accounts: list[Account]) -> FactorAssessment:
    """Assess credit age factor based on average age of open accounts."""
    today = date.today()

    # Open accounts, exclude authorized user accounts
    open_accounts = [
        a for a in accounts
        if a.date_closed is None
        and not a.is_authorized_user
        and a.date_opened is not None
    ]

    if not open_accounts:
        return FactorAssessment(
            factor_name="credit_age",
            weight=FACTOR_WEIGHTS["credit_age"],
            status=FactorStatus.CRITICAL.value,
            contribution_estimate_low=-30,
            contribution_estimate_high=-10,
            remediation_estimate_low=10,
            remediation_estimate_high=30,
            recommended_action="Keep existing accounts open to build credit history length.",
            statistical_framing="No open accounts found. A longer credit history typically contributes positively to your score.",
            data_source="community_data",
        )

    # Average age in years
    total_months = sum(
        max(0, (today - a.date_opened).days) / 30.44
        for a in open_accounts
    )
    avg_age_months = total_months / len(open_accounts)
    avg_age_years = avg_age_months / 12.0

    # Thin file detection
    total_accounts = len(accounts)
    is_thin_file = total_accounts < 3 or avg_age_years < 2.0

    specific_items: list[SpecificItem] = []

    if is_thin_file:
        specific_items.append(SpecificItem(
            account_id=None,
            creditor_name="Overall profile",
            description=f"Thin file: {total_accounts} account(s), {avg_age_years:.1f}yr average age",
            impact_estimate_low=10,
            impact_estimate_high=30,
            recommended_action="Consider becoming an authorized user on a seasoned account to build history.",
        ))

    # Status thresholds
    if avg_age_years < 3:
        status = FactorStatus.CRITICAL.value
        remediation_low = 10
        remediation_high = 30
    elif avg_age_years < 7:
        status = FactorStatus.NEEDS_ATTENTION.value
        remediation_low = 5
        remediation_high = 15
    else:
        status = FactorStatus.GOOD.value
        remediation_low = 0
        remediation_high = 0

    framing = f"Your average account age is {avg_age_years:.1f} years. Community data suggests 7+ years average age is considered excellent."
    action = "Keep your oldest accounts open. Avoid opening unnecessary new accounts that lower your average age."

    return FactorAssessment(
        factor_name="credit_age",
        weight=FACTOR_WEIGHTS["credit_age"],
        status=status,
        contribution_estimate_low=-remediation_high,
        contribution_estimate_high=-remediation_low,
        specific_items=specific_items,
        remediation_estimate_low=remediation_low,
        remediation_estimate_high=remediation_high,
        recommended_action=action,
        statistical_framing=framing,
        data_source="community_data",
    )


def assess_credit_mix(accounts: list[Account]) -> FactorAssessment:
    """Assess credit mix factor based on account type diversity."""
    revolving_types = {AccountType.CREDIT_CARD.value, AccountType.CREDIT_CARD}
    installment_types = {
        AccountType.AUTO_LOAN.value, AccountType.AUTO_LOAN,
        AccountType.MORTGAGE.value, AccountType.MORTGAGE,
        AccountType.STUDENT_LOAN.value, AccountType.STUDENT_LOAN,
        AccountType.PERSONAL_LOAN.value, AccountType.PERSONAL_LOAN,
        AccountType.HOME_EQUITY.value, AccountType.HOME_EQUITY,
    }
    ignored_types = {
        AccountType.COLLECTION.value, AccountType.COLLECTION,
        AccountType.OTHER.value, AccountType.OTHER,
    }

    open_accounts = [a for a in accounts if a.date_closed is None and a.account_type not in ignored_types]

    has_revolving = any(a.account_type in revolving_types for a in open_accounts)
    has_installment = any(a.account_type in installment_types for a in open_accounts)

    # Count distinct types
    distinct_types = set()
    for a in open_accounts:
        # Normalize to string value
        t = a.account_type.value if hasattr(a.account_type, 'value') else a.account_type
        distinct_types.add(t)

    specific_items: list[SpecificItem] = []

    if has_revolving and has_installment and len(distinct_types) >= 3:
        status = FactorStatus.GOOD.value
        remediation_low = 0
        remediation_high = 0
    elif has_revolving and has_installment:
        status = FactorStatus.NEEDS_ATTENTION.value
        remediation_low = 3
        remediation_high = 10
        specific_items.append(SpecificItem(
            account_id=None,
            creditor_name="Overall profile",
            description=f"Limited mix: {len(distinct_types)} account type(s)",
            impact_estimate_low=3,
            impact_estimate_high=10,
            recommended_action="Consider diversifying with a different loan type when it makes financial sense.",
        ))
    elif has_revolving or has_installment:
        status = FactorStatus.NEEDS_ATTENTION.value
        remediation_low = 5
        remediation_high = 15
        missing = "installment" if has_revolving else "revolving"
        specific_items.append(SpecificItem(
            account_id=None,
            creditor_name="Overall profile",
            description=f"Only {'revolving' if has_revolving else 'installment'} accounts — no {missing} accounts",
            impact_estimate_low=5,
            impact_estimate_high=15,
            recommended_action=f"Adding a {missing} account could improve your credit mix.",
        ))
    else:
        status = FactorStatus.CRITICAL.value
        remediation_low = 10
        remediation_high = 20
        specific_items.append(SpecificItem(
            account_id=None,
            creditor_name="Overall profile",
            description="No qualifying open accounts for credit mix assessment",
            impact_estimate_low=10,
            impact_estimate_high=20,
            recommended_action="Open both revolving and installment accounts to establish a credit mix.",
        ))

    framing = f"Your credit mix includes {len(distinct_types)} distinct account type(s). A healthy mix of revolving and installment accounts contributes positively."
    action = "Maintain a diverse mix of revolving and installment accounts."
    if specific_items:
        action = specific_items[0].recommended_action

    return FactorAssessment(
        factor_name="credit_mix",
        weight=FACTOR_WEIGHTS["credit_mix"],
        status=status,
        contribution_estimate_low=-remediation_high,
        contribution_estimate_high=-remediation_low,
        specific_items=specific_items,
        remediation_estimate_low=remediation_low,
        remediation_estimate_high=remediation_high,
        recommended_action=action,
        statistical_framing=framing,
        data_source="community_data",
    )


def assess_inquiries(
    accounts: list[Account], scores: list[Score]
) -> FactorAssessment:
    """Assess new credit / inquiries factor from recent account openings."""
    today = date.today()
    cutoff_12mo = today - timedelta(days=365)
    cutoff_24mo = today - timedelta(days=730)

    # Estimate inquiries from date_opened on recent accounts
    recent_12mo = [a for a in accounts if a.date_opened and a.date_opened >= cutoff_12mo]
    recent_24mo = [a for a in accounts if a.date_opened and a.date_opened >= cutoff_24mo]

    # Rate shopping: multiple auto_loan/mortgage within 14 days = 1 inquiry
    rate_shop_types = {AccountType.AUTO_LOAN.value, AccountType.AUTO_LOAN, AccountType.MORTGAGE.value, AccountType.MORTGAGE}

    def count_with_rate_shopping(accts: list[Account]) -> int:
        rate_shop = sorted(
            [a for a in accts if a.account_type in rate_shop_types and a.date_opened],
            key=lambda a: a.date_opened,
        )
        other = [a for a in accts if a.account_type not in rate_shop_types]

        rate_shop_count = 0
        last_date: date | None = None
        for a in rate_shop:
            if last_date is None or (a.date_opened - last_date).days > 14:
                rate_shop_count += 1
            last_date = a.date_opened

        return rate_shop_count + len(other)

    estimated_inquiries = count_with_rate_shopping(recent_24mo)
    estimated_12mo = count_with_rate_shopping(recent_12mo)

    specific_items: list[SpecificItem] = []

    # Status thresholds
    if estimated_inquiries >= 6:
        status = FactorStatus.CRITICAL.value
        remediation_low = 10
        remediation_high = 25
        specific_items.append(SpecificItem(
            account_id=None,
            creditor_name="Overall profile",
            description=f"Estimated {estimated_inquiries} inquiries in the last 24 months",
            impact_estimate_low=10,
            impact_estimate_high=25,
            recommended_action="Avoid applying for new credit for 6-12 months to let inquiries age off.",
        ))
    elif estimated_inquiries >= 3:
        status = FactorStatus.NEEDS_ATTENTION.value
        remediation_low = 5
        remediation_high = 15
        specific_items.append(SpecificItem(
            account_id=None,
            creditor_name="Overall profile",
            description=f"Estimated {estimated_inquiries} inquiries in the last 24 months",
            impact_estimate_low=5,
            impact_estimate_high=15,
            recommended_action="Limit new credit applications. Inquiries typically fall off after 24 months.",
        ))
    else:
        status = FactorStatus.GOOD.value
        remediation_low = 0
        remediation_high = 0

    framing = f"Estimated {estimated_inquiries} inquiry equivalent(s) in the last 24 months ({estimated_12mo} in last 12 months). Inquiries typically impact scores for 12 months and fall off reports after 24 months."
    action = "Be selective about new credit applications. Each hard inquiry may temporarily reduce your score by 3-5 points."
    if specific_items:
        action = specific_items[0].recommended_action

    return FactorAssessment(
        factor_name="inquiries",
        weight=FACTOR_WEIGHTS["inquiries"],
        status=status,
        contribution_estimate_low=-remediation_high,
        contribution_estimate_high=-remediation_low,
        specific_items=specific_items,
        remediation_estimate_low=remediation_low,
        remediation_estimate_high=remediation_high,
        recommended_action=action,
        statistical_framing=framing,
        data_source="community_data",
    )


# ---------------------------------------------------------------------------
# Ranking + score potential
# ---------------------------------------------------------------------------

def rank_remediation_actions(factors: list[FactorAssessment]) -> list[str]:
    """Order actions by remediation_estimate_high descending (highest-impact first)."""
    sorted_factors = sorted(factors, key=lambda f: f.remediation_estimate_high, reverse=True)
    return [f.recommended_action for f in sorted_factors if f.recommended_action]


def calculate_score_potential(
    current_score: int | None, factors: list[FactorAssessment]
) -> int:
    """Sum current score + total remediation highs, clamped to 850."""
    base = current_score or 580  # Conservative default
    total_remediation = sum(f.remediation_estimate_high for f in factors)
    return min(MAX_SCORE, base + total_remediation)


# ---------------------------------------------------------------------------
# Products contextualization
# ---------------------------------------------------------------------------

def contextualize_with_products(
    factors: list[FactorAssessment],
    products: list[Product],
    current_score: int | None,
    aggregate_utilization: float | None,
) -> None:
    """Add product threshold references to specific_items in-place.

    e.g., "Your score of 680 is 20 points below the Chase Sapphire Preferred threshold (700)"
    Gracefully handles empty products catalog.
    """
    if not products:
        return

    for product in products:
        # Score threshold references
        if current_score is not None and product.min_fico_score is not None:
            gap = product.min_fico_score - current_score
            if gap > 0:
                # Find payment_history factor (primary drag usually)
                for f in factors:
                    if f.factor_name == "payment_history":
                        f.specific_items.append(SpecificItem(
                            account_id=None,
                            creditor_name=product.issuer,
                            description=f"Your score of {current_score} is {gap} points below the {product.product_name} threshold ({product.min_fico_score})",
                            impact_estimate_low=0,
                            impact_estimate_high=0,
                            recommended_action=f"Improve your score by {gap} points to qualify for {product.product_name}",
                        ))
                        break

        # Utilization threshold references
        if aggregate_utilization is not None and product.max_utilization is not None:
            if aggregate_utilization > product.max_utilization:
                util_pct = int(aggregate_utilization * 100)
                max_pct = int(product.max_utilization * 100)
                for f in factors:
                    if f.factor_name == "utilization":
                        f.specific_items.append(SpecificItem(
                            account_id=None,
                            creditor_name=product.issuer,
                            description=f"Your utilization of {util_pct}% exceeds the maximum for {product.product_name} ({max_pct}%)",
                            impact_estimate_low=0,
                            impact_estimate_high=0,
                            recommended_action=f"Reduce utilization below {max_pct}% to meet {product.product_name} requirements",
                        ))
                        break


# ---------------------------------------------------------------------------
# Staleness detection
# ---------------------------------------------------------------------------

def is_stale(
    diagnostic_record: DiagnosticResult,
    accounts: list[Account],
    scores: list[Score],
) -> tuple[bool, str | None]:
    """Compare current state vs cached report_data.

    Returns (is_stale, trigger_name).
    """
    report_data = diagnostic_record.report_data or {}

    # Score change >= 10pt
    snapshot_score = report_data.get("snapshot_score")
    if snapshot_score is not None and scores:
        latest_score = max(scores, key=lambda s: s.created_at if s.created_at else datetime.min).score_value
        if abs(latest_score - snapshot_score) >= 10:
            return True, StalenessTrigger.SCORE_CHANGE.value

    # Utilization change >= 5pp
    snapshot_util = report_data.get("snapshot_utilization")
    if snapshot_util is not None:
        credit_cards = [
            a for a in accounts
            if (a.account_type == AccountType.CREDIT_CARD.value or a.account_type == AccountType.CREDIT_CARD)
            and a.credit_limit and a.credit_limit > 0 and a.date_closed is None
        ]
        if credit_cards:
            total_balance = sum(a.current_balance or 0 for a in credit_cards)
            total_limit = sum(a.credit_limit for a in credit_cards)
            current_util = total_balance / total_limit if total_limit > 0 else 0.0
            if abs(current_util - snapshot_util) >= 0.05:
                return True, StalenessTrigger.UTILIZATION_CHANGE.value

    # New account detection
    snapshot_count = report_data.get("snapshot_account_count", 0)
    if len(accounts) != snapshot_count:
        return True, StalenessTrigger.NEW_ACCOUNT.value

    return False, None


# ---------------------------------------------------------------------------
# Compliance gating
# ---------------------------------------------------------------------------

def validate_report_compliance(report: DiagnosticReport) -> ComplianceResult | None:
    """Validate all text fields in a report against CROA compliance rules.

    Returns None if compliant, or a ComplianceResult with violations.
    """
    validator = _get_compliance_validator()
    all_violations: list[str] = []

    for factor in report.factors:
        # Validate statistical framing text
        if factor.statistical_framing:
            result = validator.validate_text(
                factor.statistical_framing, ContentType.DIAGNOSTIC_LANGUAGE
            )
            all_violations.extend(result.violations)

        # Validate recommended action text
        if factor.recommended_action:
            result = validator.validate_text(
                factor.recommended_action, ContentType.DIAGNOSTIC_LANGUAGE
            )
            all_violations.extend(result.violations)

    if all_violations:
        return ComplianceResult(passed=False, violations=all_violations)
    return None


# ---------------------------------------------------------------------------
# Outcome enrichment (Step 4f)
# ---------------------------------------------------------------------------

def _enrich_factors_with_outcome_data(
    factors: list[FactorAssessment],
    user_id: str,
    db: Session,
) -> None:
    """Enrich factor assessments with outcome-based statistical data.

    If the user has reported outcomes and cross-user stats have sufficient
    sample size, updates matching factors' data_source and statistical_framing.
    Graceful: no change if no outcomes or insufficient sample.
    """
    from app.models.outcome import ProductOutcome, OutcomeStatus
    from app.services.outcome_stats import OutcomeStatsService

    # Check if user has any resolved outcomes (via RLS session — user's own data)
    user_outcomes = (
        db.query(ProductOutcome)
        .filter(
            ProductOutcome.user_id == user_id,
            ProductOutcome.outcome != OutcomeStatus.PENDING.value,
        )
        .all()
    )

    if not user_outcomes:
        return

    # Get cross-user stats via non-RLS session for aggregation
    try:
        from app.database import get_session_local
        stats_db = get_session_local()()
    except Exception:
        logger.warning("Could not create stats session for outcome enrichment")
        return

    try:
        product_ids = {o.product_id for o in user_outcomes}
        for product_id in product_ids:
            stats = OutcomeStatsService.get_product_approval_rate(product_id, stats_db)
            if stats.sample_sufficient:
                pct = int(stats.approval_rate * 100)
                for factor in factors:
                    if factor.data_source == "community_data":
                        factor.data_source = "outcome_data"
                        factor.statistical_framing = (
                            f"Based on {stats.total_outcomes} reported outcomes, "
                            f"{pct}% of applicants were approved for this product"
                        )
    except Exception:
        logger.warning("Outcome enrichment failed; continuing without enrichment")
    finally:
        stats_db.close()


# ---------------------------------------------------------------------------
# Core service functions
# ---------------------------------------------------------------------------

def generate_diagnostic(
    user_id: str,
    db: Session,
    trigger: str | None = None,
) -> DiagnosticReport:
    """Generate a fresh 5-factor diagnostic report.

    Single DB read point: fetches accounts + scores + products, then
    calls 5 assessors and assembles the DiagnosticReport.
    """
    accounts = db.query(Account).filter(Account.user_id == user_id).all()
    scores = db.query(Score).filter(Score.user_id == user_id).all()
    products = db.query(Product).filter(Product.is_active == True).all()  # noqa: E712

    # Run 5 assessors
    factors = [
        assess_payment_history(accounts, scores),
        assess_utilization(accounts),
        assess_credit_age(accounts),
        assess_credit_mix(accounts),
        assess_inquiries(accounts, scores),
    ]

    # Get current score for contextualization
    current_score: int | None = None
    if scores:
        latest = max(scores, key=lambda s: s.created_at if s.created_at else datetime.min)
        current_score = latest.score_value

    # Aggregate utilization for contextualization
    credit_cards = [
        a for a in accounts
        if (a.account_type == AccountType.CREDIT_CARD.value or a.account_type == AccountType.CREDIT_CARD)
        and a.credit_limit and a.credit_limit > 0 and a.date_closed is None
    ]
    aggregate_util: float | None = None
    if credit_cards:
        total_balance = sum(a.current_balance or 0 for a in credit_cards)
        total_limit = sum(a.credit_limit for a in credit_cards)
        aggregate_util = total_balance / total_limit if total_limit > 0 else 0.0

    # Products contextualization
    contextualize_with_products(factors, products, current_score, aggregate_util)

    # Outcome data enrichment (Step 4f)
    _enrich_factors_with_outcome_data(factors, user_id, db)

    # Find primary drag factor (highest remediation potential)
    primary_drag = max(factors, key=lambda f: f.remediation_estimate_high)

    # Rank actions + calculate potential
    ranked_actions = rank_remediation_actions(factors)
    overall_potential = calculate_score_potential(current_score, factors)

    now = datetime.now(timezone.utc)
    report = DiagnosticReport(
        user_id=user_id,
        factors=factors,
        primary_drag_factor=primary_drag.factor_name,
        overall_score_potential=overall_potential,
        ranked_actions=ranked_actions,
        generated_at=now,
        expires_at=now + timedelta(hours=24),
        snapshot_score=current_score,
        snapshot_utilization=aggregate_util,
        snapshot_account_count=len(accounts),
    )

    # Compliance gating
    compliance_failure = validate_report_compliance(report)
    if compliance_failure:
        raise ComplianceError(compliance_failure.violations)

    # Persist to DB
    record = DiagnosticResult(
        user_id=user_id,
        report_data=_report_to_dict(report),
        overall_score_potential=overall_potential,
        primary_drag_factor=primary_drag.factor_name,
        staleness_trigger=trigger or StalenessTrigger.INITIAL.value,
        generated_at=now,
        expires_at=now + timedelta(hours=24),
    )
    db.add(record)
    db.commit()

    return report


def get_cached_or_generate(user_id: str, db: Session) -> DiagnosticReport:
    """Cache-first entry point. Returns fresh or cached diagnostic."""
    # Query latest diagnostic
    latest = (
        db.query(DiagnosticResult)
        .filter(DiagnosticResult.user_id == user_id)
        .order_by(desc(DiagnosticResult.generated_at))
        .first()
    )

    if latest is not None:
        # Check staleness
        accounts = db.query(Account).filter(Account.user_id == user_id).all()
        scores = db.query(Score).filter(Score.user_id == user_id).all()

        stale, trigger = is_stale(latest, accounts, scores)
        if not stale:
            # Return cached report
            return _dict_to_report(latest.report_data, user_id)

        # Stale — regenerate with trigger
        return generate_diagnostic(user_id, db, trigger=trigger)

    # No cached report — generate initial
    return generate_diagnostic(user_id, db, trigger=StalenessTrigger.INITIAL.value)


# ---------------------------------------------------------------------------
# Serialization helpers
# ---------------------------------------------------------------------------

def _report_to_dict(report: DiagnosticReport) -> dict:
    """Serialize DiagnosticReport to JSON-compatible dict for JSONB storage."""
    return {
        "user_id": report.user_id,
        "factors": [asdict(f) for f in report.factors],
        "primary_drag_factor": report.primary_drag_factor,
        "overall_score_potential": report.overall_score_potential,
        "ranked_actions": report.ranked_actions,
        "generated_at": report.generated_at.isoformat(),
        "expires_at": report.expires_at.isoformat() if report.expires_at else None,
        "snapshot_score": report.snapshot_score,
        "snapshot_utilization": report.snapshot_utilization,
        "snapshot_account_count": report.snapshot_account_count,
    }


def _dict_to_report(data: dict, user_id: str) -> DiagnosticReport:
    """Deserialize JSONB report_data back to DiagnosticReport."""
    factors = []
    for fd in data.get("factors", []):
        items = [
            SpecificItem(**item) for item in fd.get("specific_items", [])
        ]
        factors.append(FactorAssessment(
            factor_name=fd["factor_name"],
            weight=fd["weight"],
            status=fd["status"],
            contribution_estimate_low=fd["contribution_estimate_low"],
            contribution_estimate_high=fd["contribution_estimate_high"],
            specific_items=items,
            remediation_estimate_low=fd.get("remediation_estimate_low", 0),
            remediation_estimate_high=fd.get("remediation_estimate_high", 0),
            recommended_action=fd.get("recommended_action", ""),
            statistical_framing=fd.get("statistical_framing", ""),
            data_source=fd.get("data_source", "community_data"),
        ))

    generated_at = data.get("generated_at")
    if isinstance(generated_at, str):
        generated_at = datetime.fromisoformat(generated_at)

    expires_at = data.get("expires_at")
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)

    return DiagnosticReport(
        user_id=user_id,
        factors=factors,
        primary_drag_factor=data.get("primary_drag_factor", "payment_history"),
        overall_score_potential=data.get("overall_score_potential", 0),
        ranked_actions=data.get("ranked_actions", []),
        generated_at=generated_at,
        expires_at=expires_at,
        snapshot_score=data.get("snapshot_score"),
        snapshot_utilization=data.get("snapshot_utilization"),
        snapshot_account_count=data.get("snapshot_account_count", 0),
    )


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class ComplianceError(Exception):
    """Raised when diagnostic text fails CROA compliance validation."""

    def __init__(self, violations: list[str]) -> None:
        self.violations = violations
        super().__init__(f"Compliance validation failed: {violations}")


class InsufficientDataError(Exception):
    """Raised when user has no accounts or scores for diagnosis."""

    pass
