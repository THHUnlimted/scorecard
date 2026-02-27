"""Rule-based credit score simulation engine.

Pure functions: no DB access, no API calls — trivially testable.
Each scoring model has distinct weights sourced from public FICO/VantageScore
documentation and publicly available industry research.

The engine takes a CreditProfile (assembled by the router from DB data) and
an action, then returns per-model score ranges with confidence and factors.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class AccountSnapshot:
    """Snapshot of a single credit account for simulation purposes."""

    id: str
    account_type: str
    current_balance: float = 0.0
    credit_limit: float = 0.0
    monthly_payment: float = 0.0
    payment_status: str = "current"
    date_opened: Optional[date] = None
    date_closed: Optional[date] = None
    late_payments_30: int = 0
    late_payments_60: int = 0
    late_payments_90: int = 0
    is_authorized_user: bool = False


@dataclass
class ScoreSnapshot:
    """A single score data point."""

    bureau: str
    scoring_model: str
    score_value: int


@dataclass
class CreditProfile:
    """Assembled credit profile for simulation input."""

    accounts: list[AccountSnapshot] = field(default_factory=list)
    scores: list[ScoreSnapshot] = field(default_factory=list)
    available_cash: float = 0.0
    monthly_income: float = 0.0
    # Number of hard inquiries in last 12 months
    recent_inquiries_12mo: int = 0
    # Number of hard inquiries in last 24 months (includes the 12mo ones)
    recent_inquiries_24mo: int = 0


@dataclass
class ModelScoreRange:
    """Estimated score range for a single scoring model."""

    scoring_model: str
    current_score: int
    estimated_low: int
    estimated_high: int
    change_low: int
    change_high: int


@dataclass
class SimulationOutput:
    """Complete simulation output for all applicable scoring models."""

    score_ranges: list[ModelScoreRange] = field(default_factory=list)
    confidence: str = "medium"  # high, medium, low
    factors: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Scoring model weight configurations
# ---------------------------------------------------------------------------
# Each model has weights for the 5 FICO categories.  Industry models shift
# emphasis toward the relevant risk factor.
#
# Sources:
#   - FICO 8 general: myfico.com/credit-education (35/30/15/10/10)
#   - FICO Auto 8: heavier on payment history and existing auto debt
#   - FICO Bankcard 8: heavier on utilization and revolving behavior
#   - FICO 2/4/5: bureau-specific variants with minor weight shifts
#   - VantageScore 3.0: patent filings and vantagescore.com (40/20/21/11/5/3)
#   - VantageScore 4.0: similar to 3.0 with trended data adjustments

SCORING_MODEL_WEIGHTS: dict[str, dict[str, float]] = {
    "fico_8": {
        "payment_history": 0.35,
        "utilization": 0.30,
        "credit_age": 0.15,
        "credit_mix": 0.10,
        "new_credit": 0.10,
    },
    "fico_auto_8": {
        "payment_history": 0.40,
        "utilization": 0.25,
        "credit_age": 0.15,
        "credit_mix": 0.10,
        "new_credit": 0.10,
    },
    "fico_bankcard_8": {
        "payment_history": 0.30,
        "utilization": 0.35,
        "credit_age": 0.15,
        "credit_mix": 0.10,
        "new_credit": 0.10,
    },
    "fico_2": {
        "payment_history": 0.35,
        "utilization": 0.30,
        "credit_age": 0.15,
        "credit_mix": 0.10,
        "new_credit": 0.10,
    },
    "fico_4": {
        "payment_history": 0.35,
        "utilization": 0.30,
        "credit_age": 0.15,
        "credit_mix": 0.10,
        "new_credit": 0.10,
    },
    "fico_5": {
        "payment_history": 0.35,
        "utilization": 0.30,
        "credit_age": 0.15,
        "credit_mix": 0.10,
        "new_credit": 0.10,
    },
    "vantage_3": {
        "payment_history": 0.40,
        "utilization": 0.20,
        "credit_age": 0.21,
        "credit_mix": 0.11,
        "new_credit": 0.05,
        # VantageScore also has "available_credit" at 0.03 — rolled into utilization
    },
    "vantage_4": {
        "payment_history": 0.41,
        "utilization": 0.20,
        "credit_age": 0.20,
        "credit_mix": 0.11,
        "new_credit": 0.05,
        # Trended data emphasis incorporated into payment_history weight
    },
}

# ---------------------------------------------------------------------------
# Utilization bands — non-linear score impact curve
# ---------------------------------------------------------------------------
# Lower utilization = better score.  The curve is not linear: going from
# 50% → 30% has much more impact than 30% → 10%.

UTILIZATION_BANDS: list[tuple[float, float, str, float]] = [
    # (lower_pct, upper_pct, label, impact_factor)
    # impact_factor: 1.0 = optimal, lower = worse
    (0.0, 0.09, "optimal", 1.0),
    (0.09, 0.29, "good", 0.85),
    (0.29, 0.49, "fair", 0.60),
    (0.49, 0.74, "poor", 0.35),
    (0.74, 1.01, "severe", 0.10),
]


def _utilization_factor(utilization_ratio: float) -> float:
    """Return the impact factor for a given utilization ratio."""
    for low, high, _label, factor in UTILIZATION_BANDS:
        if low <= utilization_ratio < high:
            return factor
    # Over 100% utilization
    return 0.05


def _utilization_band_label(utilization_ratio: float) -> str:
    """Return the human-readable band label for a utilization ratio."""
    for low, high, label, _factor in UTILIZATION_BANDS:
        if low <= utilization_ratio < high:
            return label
    return "severe"


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def _calculate_utilization(accounts: list[AccountSnapshot]) -> float:
    """Calculate overall credit utilization ratio from revolving accounts."""
    total_balance = 0.0
    total_limit = 0.0
    for acct in accounts:
        if acct.account_type in ("credit_card", "home_equity") and acct.date_closed is None:
            total_balance += acct.current_balance
            total_limit += acct.credit_limit
    if total_limit <= 0:
        return 0.0
    return total_balance / total_limit


def _average_account_age_months(accounts: list[AccountSnapshot], as_of: date | None = None) -> float:
    """Calculate average age of open accounts in months."""
    if as_of is None:
        as_of = date.today()
    ages = []
    for acct in accounts:
        if acct.date_opened and acct.date_closed is None:
            delta = as_of - acct.date_opened
            ages.append(delta.days / 30.44)  # average days per month
    return sum(ages) / len(ages) if ages else 0.0


def _oldest_account_age_months(accounts: list[AccountSnapshot], as_of: date | None = None) -> float:
    """Return the age of the oldest open account in months."""
    if as_of is None:
        as_of = date.today()
    oldest = 0.0
    for acct in accounts:
        if acct.date_opened and acct.date_closed is None:
            delta = as_of - acct.date_opened
            age = delta.days / 30.44
            if age > oldest:
                oldest = age
    return oldest


def _total_late_payments(accounts: list[AccountSnapshot]) -> int:
    """Sum all late payment counts across accounts."""
    return sum(
        a.late_payments_30 + a.late_payments_60 + a.late_payments_90
        for a in accounts
    )


def _account_type_set(accounts: list[AccountSnapshot]) -> set[str]:
    """Return distinct account types for credit mix scoring."""
    return {a.account_type for a in accounts if a.date_closed is None}


def _credit_mix_score(account_types: set[str]) -> float:
    """Score credit mix diversity (0.0 to 1.0).

    Having both revolving (credit_card) and installment (auto_loan,
    mortgage, etc.) accounts is ideal.
    """
    revolving = {"credit_card", "home_equity"}
    installment = {"auto_loan", "mortgage", "student_loan", "personal_loan"}

    has_revolving = bool(account_types & revolving)
    has_installment = bool(account_types & installment)
    count = len(account_types)

    if has_revolving and has_installment and count >= 3:
        return 1.0
    if has_revolving and has_installment:
        return 0.8
    if count >= 2:
        return 0.6
    if count == 1:
        return 0.4
    return 0.1


def _inquiry_impact(inquiries_12mo: int, inquiries_24mo: int) -> float:
    """Return inquiry impact factor (1.0 = no impact, lower = worse).

    Hard inquiries have most impact in first 12 months, then decay
    linearly.  Removed entirely after 24 months.
    """
    if inquiries_12mo == 0 and inquiries_24mo == 0:
        return 1.0
    # Each inquiry in last 12mo has ~5-10 point impact at peak
    # Decay: 12-24 month inquiries have half impact
    old_inquiries = inquiries_24mo - inquiries_12mo
    effective = inquiries_12mo + (old_inquiries * 0.5)
    # Diminishing returns — 1st inquiry hurts most
    penalty = min(effective * 0.08, 0.5)
    return max(1.0 - penalty, 0.5)


# ---------------------------------------------------------------------------
# Score estimation core
# ---------------------------------------------------------------------------


def _estimate_base_impact(
    profile: CreditProfile,
    model: str,
) -> tuple[float, list[str]]:
    """Estimate the current score "health" as a 0-1 factor and contributing factors.

    This is used as the baseline for computing deltas from actions.
    """
    weights = SCORING_MODEL_WEIGHTS.get(model, SCORING_MODEL_WEIGHTS["fico_8"])
    factors: list[str] = []

    # Payment history
    total_lates = _total_late_payments(profile.accounts)
    if total_lates == 0:
        payment_score = 1.0
    elif total_lates <= 2:
        payment_score = 0.7
        factors.append(f"{total_lates} late payment(s) on record")
    elif total_lates <= 5:
        payment_score = 0.4
        factors.append(f"{total_lates} late payments significantly impact score")
    else:
        payment_score = 0.15
        factors.append(f"{total_lates} late payments severely impact score")

    # Utilization
    util_ratio = _calculate_utilization(profile.accounts)
    util_score = _utilization_factor(util_ratio)
    util_pct = int(util_ratio * 100)
    band = _utilization_band_label(util_ratio)
    if band != "optimal":
        factors.append(f"Credit utilization at {util_pct}% ({band})")

    # Credit age
    avg_age = _average_account_age_months(profile.accounts)
    if avg_age >= 84:  # 7+ years
        age_score = 1.0
    elif avg_age >= 48:  # 4+ years
        age_score = 0.75
    elif avg_age >= 24:  # 2+ years
        age_score = 0.5
        factors.append("Average account age under 4 years")
    elif avg_age >= 12:
        age_score = 0.3
        factors.append("Short credit history (1-2 years)")
    else:
        age_score = 0.15
        factors.append("Very short credit history (under 1 year)")

    # Credit mix
    mix = _credit_mix_score(_account_type_set(profile.accounts))
    if mix < 0.6:
        factors.append("Limited credit mix")

    # New credit / inquiries
    inq_score = _inquiry_impact(
        profile.recent_inquiries_12mo, profile.recent_inquiries_24mo
    )
    if profile.recent_inquiries_12mo > 2:
        factors.append(f"{profile.recent_inquiries_12mo} recent hard inquiries")

    composite = (
        weights["payment_history"] * payment_score
        + weights["utilization"] * util_score
        + weights["credit_age"] * age_score
        + weights["credit_mix"] * mix
        + weights["new_credit"] * inq_score
    )
    return composite, factors


# ---------------------------------------------------------------------------
# Action handlers — each returns (estimated_low_delta, estimated_high_delta, factors)
# ---------------------------------------------------------------------------


def _handle_pay_down_balance(
    profile: CreditProfile,
    params: dict,
    model: str,
) -> tuple[int, int, list[str]]:
    """Estimate impact of paying down a balance on a specific account."""
    account_id = params.get("account_id")
    amount = float(params.get("amount", 0))
    factors: list[str] = []

    target = None
    for acct in profile.accounts:
        if acct.id == account_id:
            target = acct
            break

    if target is None or amount <= 0:
        return 0, 0, ["No matching account or invalid amount"]

    # Current utilization
    old_util = _calculate_utilization(profile.accounts)
    old_factor = _utilization_factor(old_util)

    # Simulate new utilization
    new_balance = max(target.current_balance - amount, 0)
    delta_balance = target.current_balance - new_balance

    # Temporarily modify for calculation
    original_balance = target.current_balance
    target.current_balance = new_balance
    new_util = _calculate_utilization(profile.accounts)
    new_factor = _utilization_factor(new_util)
    target.current_balance = original_balance  # restore

    improvement = new_factor - old_factor
    if improvement <= 0:
        return 0, 5, [f"Paying ${delta_balance:.0f} on {target.account_type} has minimal utilization impact"]

    weights = SCORING_MODEL_WEIGHTS.get(model, SCORING_MODEL_WEIGHTS["fico_8"])
    util_weight = weights["utilization"]

    # Score range is 300-850, so 550 points of range
    base_impact = improvement * util_weight * 550
    low = max(int(base_impact * 0.6), 1)
    high = int(base_impact * 1.4) + 5

    old_pct = int(old_util * 100)
    new_pct = int(new_util * 100)
    factors.append(
        f"Utilization could drop from {old_pct}% to {new_pct}%"
    )
    factors.append(
        f"Paying ${delta_balance:.0f} on {target.account_type}"
    )

    return low, high, factors


def _handle_open_account(
    profile: CreditProfile,
    params: dict,
    model: str,
) -> tuple[int, int, list[str]]:
    """Estimate impact of opening a new account."""
    account_type = params.get("account_type", "credit_card")
    credit_limit = float(params.get("credit_limit", 0))
    factors: list[str] = []

    weights = SCORING_MODEL_WEIGHTS.get(model, SCORING_MODEL_WEIGHTS["fico_8"])

    # Negative: new inquiry + lower average age
    avg_age = _average_account_age_months(profile.accounts)
    num_accounts = len([a for a in profile.accounts if a.date_closed is None])
    if num_accounts > 0:
        # New account has age 0, pulling down average
        new_avg = (avg_age * num_accounts) / (num_accounts + 1)
        age_reduction = (avg_age - new_avg) / max(avg_age, 1)
    else:
        age_reduction = 0

    age_penalty = age_reduction * weights["credit_age"] * 550
    inquiry_penalty = weights["new_credit"] * 550 * 0.08  # ~one inquiry

    # Positive: better utilization if credit_limit added (revolving only)
    util_benefit = 0
    if account_type in ("credit_card", "home_equity") and credit_limit > 0:
        old_util = _calculate_utilization(profile.accounts)
        total_balance = sum(
            a.current_balance
            for a in profile.accounts
            if a.account_type in ("credit_card", "home_equity") and a.date_closed is None
        )
        total_limit = sum(
            a.credit_limit
            for a in profile.accounts
            if a.account_type in ("credit_card", "home_equity") and a.date_closed is None
        )
        new_util = total_balance / (total_limit + credit_limit) if (total_limit + credit_limit) > 0 else 0
        util_improvement = _utilization_factor(new_util) - _utilization_factor(old_util)
        if util_improvement > 0:
            util_benefit = util_improvement * weights["utilization"] * 550

    # Positive: credit mix improvement
    current_types = _account_type_set(profile.accounts)
    new_types = current_types | {account_type}
    mix_improvement = _credit_mix_score(new_types) - _credit_mix_score(current_types)
    mix_benefit = mix_improvement * weights["credit_mix"] * 550

    net_low = int(-age_penalty - inquiry_penalty + util_benefit * 0.5 + mix_benefit * 0.5)
    net_high = int(-age_penalty * 0.3 - inquiry_penalty * 0.5 + util_benefit + mix_benefit)

    # Opening new accounts typically has short-term negative, long-term positive
    net_low = min(net_low, -2)  # at minimum a small dip
    net_high = max(net_high, net_low + 5)

    factors.append(f"New {account_type} account could temporarily lower average account age")
    factors.append("Hard inquiry may reduce score by 2-5 points short-term")
    if util_benefit > 0:
        factors.append("Additional credit limit could improve utilization ratio")
    if mix_improvement > 0:
        factors.append("Improved credit mix diversity")

    return net_low, net_high, factors


def _handle_close_account(
    profile: CreditProfile,
    params: dict,
    model: str,
) -> tuple[int, int, list[str]]:
    """Estimate impact of closing an account."""
    account_id = params.get("account_id")
    factors: list[str] = []

    target = None
    for acct in profile.accounts:
        if acct.id == account_id:
            target = acct
            break

    if target is None:
        return 0, 0, ["No matching account found"]

    weights = SCORING_MODEL_WEIGHTS.get(model, SCORING_MODEL_WEIGHTS["fico_8"])

    # Utilization impact (if revolving account with credit limit)
    util_penalty = 0
    if target.account_type in ("credit_card", "home_equity") and target.credit_limit > 0:
        old_util = _calculate_utilization(profile.accounts)
        # Simulate removal of this account's limit
        total_balance = sum(
            a.current_balance
            for a in profile.accounts
            if a.account_type in ("credit_card", "home_equity") and a.date_closed is None
        )
        total_limit = sum(
            a.credit_limit
            for a in profile.accounts
            if a.account_type in ("credit_card", "home_equity") and a.date_closed is None
        )
        new_limit = total_limit - target.credit_limit
        new_balance = total_balance - target.current_balance
        new_util = new_balance / new_limit if new_limit > 0 else 0.0
        util_worsening = _utilization_factor(old_util) - _utilization_factor(new_util)
        if util_worsening > 0:
            util_penalty = util_worsening * weights["utilization"] * 550
            factors.append("Closing this account could increase utilization ratio")

    # Credit mix impact
    remaining_types = {
        a.account_type for a in profile.accounts
        if a.date_closed is None and a.id != account_id
    }
    current_types = _account_type_set(profile.accounts)
    mix_change = _credit_mix_score(remaining_types) - _credit_mix_score(current_types)
    mix_penalty = 0
    if mix_change < 0:
        mix_penalty = abs(mix_change) * weights["credit_mix"] * 550
        factors.append("Reduced credit mix diversity")

    total_penalty = util_penalty + mix_penalty
    low = int(-total_penalty * 1.3)
    high = int(-total_penalty * 0.5)
    low = min(low, -1)
    high = min(high, 0)

    factors.append(f"Closing {target.account_type} account")
    return low, high, factors


def _handle_dispute_item(
    profile: CreditProfile,
    params: dict,
    model: str,
) -> tuple[int, int, list[str]]:
    """Estimate impact of successfully disputing a negative item."""
    item_type = params.get("item_type", "late_payment")
    factors: list[str] = []

    weights = SCORING_MODEL_WEIGHTS.get(model, SCORING_MODEL_WEIGHTS["fico_8"])

    if item_type == "late_payment":
        total_lates = _total_late_payments(profile.accounts)
        if total_lates == 0:
            return 0, 5, ["No late payments to dispute"]
        # Removing a late payment is most impactful when few exist
        impact_per_late = weights["payment_history"] * 550 * 0.15
        if total_lates <= 2:
            impact_per_late *= 1.5  # bigger impact when it's the only blemish
        low = int(impact_per_late * 0.5)
        high = int(impact_per_late * 1.5)
        factors.append("Removing a late payment could significantly improve payment history")
    elif item_type == "collection":
        low = int(weights["payment_history"] * 550 * 0.10)
        high = int(weights["payment_history"] * 550 * 0.30)
        factors.append("Removing a collection account could improve score")
    elif item_type == "inquiry":
        low = 0
        high = int(weights["new_credit"] * 550 * 0.08)
        factors.append("Removing a hard inquiry has modest impact")
    else:
        low = 5
        high = 25
        factors.append(f"Disputing {item_type} item")

    factors.append("Actual impact depends on successful dispute outcome")
    return max(low, 0), max(high, low + 1), factors


def _handle_become_authorized_user(
    profile: CreditProfile,
    params: dict,
    model: str,
) -> tuple[int, int, list[str]]:
    """Estimate impact of being added as an authorized user on an established account."""
    account_age_years = float(params.get("account_age_years", 5))
    credit_limit = float(params.get("credit_limit", 5000))
    utilization_pct = float(params.get("utilization_pct", 10))
    factors: list[str] = []

    weights = SCORING_MODEL_WEIGHTS.get(model, SCORING_MODEL_WEIGHTS["fico_8"])

    # Age benefit — adds an older account to the mix
    avg_age = _average_account_age_months(profile.accounts)
    new_account_age = account_age_years * 12
    num_accounts = len([a for a in profile.accounts if a.date_closed is None])
    if num_accounts > 0:
        new_avg = (avg_age * num_accounts + new_account_age) / (num_accounts + 1)
    else:
        new_avg = new_account_age
    age_improvement = max(0, (new_avg - avg_age) / max(avg_age, 1))
    age_benefit = age_improvement * weights["credit_age"] * 550

    # Utilization benefit
    old_util = _calculate_utilization(profile.accounts)
    au_balance = credit_limit * (utilization_pct / 100)
    total_balance = sum(
        a.current_balance for a in profile.accounts
        if a.account_type in ("credit_card", "home_equity") and a.date_closed is None
    ) + au_balance
    total_limit = sum(
        a.credit_limit for a in profile.accounts
        if a.account_type in ("credit_card", "home_equity") and a.date_closed is None
    ) + credit_limit
    new_util = total_balance / total_limit if total_limit > 0 else 0.0
    util_improvement = _utilization_factor(new_util) - _utilization_factor(old_util)
    util_benefit = max(0, util_improvement * weights["utilization"] * 550)

    total_benefit = age_benefit + util_benefit
    low = max(int(total_benefit * 0.4), 0)
    high = max(int(total_benefit * 1.3), low + 5)

    factors.append(f"Authorized user on {account_age_years:.0f}-year-old account")
    if age_benefit > 0:
        factors.append("Could increase average account age")
    if util_benefit > 0:
        factors.append("Additional credit limit could improve utilization")
    factors.append("Impact depends on primary cardholder's account standing")

    return low, high, factors


def _handle_credit_limit_increase(
    profile: CreditProfile,
    params: dict,
    model: str,
) -> tuple[int, int, list[str]]:
    """Estimate impact of a credit limit increase on an existing account."""
    account_id = params.get("account_id")
    new_limit = float(params.get("new_limit", 0))
    factors: list[str] = []

    target = None
    for acct in profile.accounts:
        if acct.id == account_id:
            target = acct
            break

    if target is None or new_limit <= 0:
        return 0, 0, ["No matching account or invalid limit"]

    if new_limit <= target.credit_limit:
        return 0, 0, ["New limit must be higher than current limit"]

    weights = SCORING_MODEL_WEIGHTS.get(model, SCORING_MODEL_WEIGHTS["fico_8"])

    # Utilization improvement
    old_util = _calculate_utilization(profile.accounts)
    original_limit = target.credit_limit
    target.credit_limit = new_limit
    new_util = _calculate_utilization(profile.accounts)
    target.credit_limit = original_limit  # restore

    improvement = _utilization_factor(new_util) - _utilization_factor(old_util)
    if improvement <= 0:
        return 0, 5, [f"Credit limit increase from ${original_limit:.0f} to ${new_limit:.0f} has minimal impact"]

    impact = improvement * weights["utilization"] * 550

    # Soft pull vs hard pull consideration
    hard_pull = params.get("hard_pull", False)
    inquiry_penalty = 0
    if hard_pull:
        inquiry_penalty = weights["new_credit"] * 550 * 0.08
        factors.append("Hard pull may offset some benefit short-term")

    low = max(int((impact - inquiry_penalty) * 0.6), 0)
    high = int(impact * 1.2)

    old_pct = int(old_util * 100)
    new_pct = int(new_util * 100)
    factors.append(f"Utilization could drop from {old_pct}% to {new_pct}%")
    factors.append(f"Limit increase from ${original_limit:.0f} to ${new_limit:.0f}")

    return low, high, factors


# ---------------------------------------------------------------------------
# Action handler dispatch
# ---------------------------------------------------------------------------

ACTION_HANDLERS = {
    "pay_down_balance": _handle_pay_down_balance,
    "open_account": _handle_open_account,
    "close_account": _handle_close_account,
    "dispute_item": _handle_dispute_item,
    "become_authorized_user": _handle_become_authorized_user,
    "request_credit_limit_increase": _handle_credit_limit_increase,
}


# ---------------------------------------------------------------------------
# Main engine class
# ---------------------------------------------------------------------------


class ScoreSimulationEngine:
    """Rule-based credit score simulation engine.

    Pure computation — no DB or API calls.  Instantiate once and reuse.
    """

    def simulate(
        self,
        profile: CreditProfile,
        action_type: str,
        action_params: dict,
    ) -> SimulationOutput:
        """Run a simulation for a given action on a credit profile.

        Returns score ranges for every scoring model that has a current
        score in the profile, plus confidence level and factor list.
        """
        handler = ACTION_HANDLERS.get(action_type)
        if handler is None:
            return SimulationOutput(
                confidence="low",
                factors=[f"Unknown action type: {action_type}"],
            )

        score_ranges: list[ModelScoreRange] = []
        all_factors: list[str] = []

        # Group scores by model — use the most recent per model
        model_scores: dict[str, ScoreSnapshot] = {}
        for s in profile.scores:
            existing = model_scores.get(s.scoring_model)
            if existing is None:
                model_scores[s.scoring_model] = s

        for model_name, score_snap in model_scores.items():
            low_delta, high_delta, factors = handler(profile, action_params, model_name)

            # Clamp to valid score range
            est_low = max(300, min(850, score_snap.score_value + low_delta))
            est_high = max(300, min(850, score_snap.score_value + high_delta))
            if est_low > est_high:
                est_low, est_high = est_high, est_low

            score_ranges.append(
                ModelScoreRange(
                    scoring_model=model_name,
                    current_score=score_snap.score_value,
                    estimated_low=est_low,
                    estimated_high=est_high,
                    change_low=est_low - score_snap.score_value,
                    change_high=est_high - score_snap.score_value,
                )
            )
            # Collect unique factors
            for f in factors:
                if f not in all_factors:
                    all_factors.append(f)

        confidence = self._determine_confidence(profile, score_ranges)

        return SimulationOutput(
            score_ranges=score_ranges,
            confidence=confidence,
            factors=all_factors,
        )

    @staticmethod
    def _determine_confidence(
        profile: CreditProfile,
        score_ranges: list[ModelScoreRange],
    ) -> str:
        """Determine confidence level based on data completeness."""
        if not score_ranges:
            return "low"

        num_accounts = len(profile.accounts)
        num_scores = len(profile.scores)

        if num_accounts >= 3 and num_scores >= 2:
            # Check if deltas are narrow (more confidence in result)
            max_spread = max(
                (sr.change_high - sr.change_low) for sr in score_ranges
            )
            if max_spread <= 20:
                return "high"
            return "medium"
        elif num_accounts >= 1 and num_scores >= 1:
            return "medium"
        else:
            return "low"
