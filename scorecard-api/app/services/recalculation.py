"""Recalculation service — change detection, diff computation, and helpers.

Pure functions for detecting credit profile changes and computing diffs
between old and new path steps.
"""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.path import (
    CreditPath,
    PathRecalculation,
    PathStatus,
    PathStep,
    RecalculationStatus,
)
from app.models.user import User
from app.utils import enum_val

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Change detection — pure functions with configurable thresholds
# ---------------------------------------------------------------------------


def detect_score_change(
    old_value: int | float,
    new_value: int | float,
    threshold: int = 10,
) -> tuple[bool, dict | None]:
    """Detect if a score change exceeds the threshold.

    Returns (triggered, trigger_data) where trigger_data contains the
    old/new values and delta when triggered.
    """
    delta = abs(new_value - old_value)
    if delta >= threshold:
        return True, {
            "old_value": old_value,
            "new_value": new_value,
            "delta": delta,
            "threshold": threshold,
        }
    return False, None


def detect_utilization_change(
    old_balance: float,
    old_limit: float,
    new_balance: float,
    new_limit: float,
    threshold_pp: float = 5.0,
) -> tuple[bool, dict | None]:
    """Detect if utilization changed by more than threshold percentage points.

    Utilization = balance / limit (0 if limit is 0).
    Returns (triggered, trigger_data).
    """
    old_util = (old_balance / old_limit * 100) if old_limit > 0 else 0.0
    new_util = (new_balance / new_limit * 100) if new_limit > 0 else 0.0
    delta_pp = abs(new_util - old_util)

    if delta_pp >= threshold_pp:
        return True, {
            "old_utilization_pct": round(old_util, 2),
            "new_utilization_pct": round(new_util, 2),
            "delta_pp": round(delta_pp, 2),
            "threshold_pp": threshold_pp,
        }
    return False, None


# ---------------------------------------------------------------------------
# Diff computation
# ---------------------------------------------------------------------------


def _step_identity(step: PathStep) -> tuple:
    """Compute identity tuple for a step (for matching across paths)."""
    params = step.action_params or {}
    return (
        enum_val(step.action_type),
        params.get("account_reference"),
        str(params.get("target_criteria")),
    )


def compute_path_diff(
    old_steps: list[PathStep],
    new_steps: list[PathStep],
) -> dict:
    """Compute a diff between old and new path steps.

    Identity matching by (action_type, account_reference, target_criteria).

    Returns a dict with: added, removed, reordered, modified,
    preserved_completed, summary.
    """
    old_identities = {}
    for s in old_steps:
        identity = _step_identity(s)
        old_identities[identity] = s

    new_identities = {}
    for s in new_steps:
        identity = _step_identity(s)
        new_identities[identity] = s

    old_id_set = set(old_identities.keys())
    new_id_set = set(new_identities.keys())

    added = []
    for identity in new_id_set - old_id_set:
        s = new_identities[identity]
        added.append({
            "step_order": s.step_order,
            "title": s.title,
            "action_type": enum_val(s.action_type),
        })

    removed = []
    for identity in old_id_set - new_id_set:
        s = old_identities[identity]
        removed.append({
            "step_order": s.step_order,
            "title": s.title,
            "action_type": enum_val(s.action_type),
        })

    reordered = []
    modified = []
    preserved_completed = 0

    for identity in old_id_set & new_id_set:
        old_s = old_identities[identity]
        new_s = new_identities[identity]

        # Track completed steps that are preserved
        if enum_val(old_s.status) == "completed":
            preserved_completed += 1

        # Check for reordering
        if old_s.step_order != new_s.step_order:
            reordered.append({
                "title": new_s.title,
                "action_type": enum_val(new_s.action_type),
                "old_order": old_s.step_order,
                "new_order": new_s.step_order,
            })

        # Check for modifications (different estimated impact or duration)
        if (
            old_s.estimated_duration_days != new_s.estimated_duration_days
            or old_s.estimated_score_impact_low != new_s.estimated_score_impact_low
            or old_s.estimated_score_impact_high != new_s.estimated_score_impact_high
        ):
            modified.append({
                "title": new_s.title,
                "action_type": enum_val(new_s.action_type),
                "changes": {
                    "duration": {
                        "old": old_s.estimated_duration_days,
                        "new": new_s.estimated_duration_days,
                    },
                    "impact_low": {
                        "old": old_s.estimated_score_impact_low,
                        "new": new_s.estimated_score_impact_low,
                    },
                    "impact_high": {
                        "old": old_s.estimated_score_impact_high,
                        "new": new_s.estimated_score_impact_high,
                    },
                },
            })

    # Build summary
    parts = []
    if added:
        parts.append(f"{len(added)} step(s) added")
    if removed:
        parts.append(f"{len(removed)} step(s) removed")
    if reordered:
        parts.append(f"{len(reordered)} step(s) reordered")
    if modified:
        parts.append(f"{len(modified)} step(s) modified")
    if preserved_completed:
        parts.append(f"{preserved_completed} completed step(s) preserved")
    summary = "; ".join(parts) if parts else "No changes detected"

    return {
        "added": added,
        "removed": removed,
        "reordered": reordered,
        "modified": modified,
        "preserved_completed": preserved_completed,
        "summary": summary,
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def get_user_active_path(user_id: str, db: Session) -> CreditPath | None:
    """Return the user's latest active path (any strategy), or None."""
    return (
        db.query(CreditPath)
        .filter(
            CreditPath.user_id == user_id,
            CreditPath.status == PathStatus.ACTIVE.value,
        )
        .order_by(CreditPath.created_at.desc())
        .first()
    )


def check_recalculation_cap(user_id: str, db: Session) -> bool:
    """Check if a recalculation is allowed (not within 24h cap).

    Returns True if recalculation is BLOCKED (cap exceeded).
    Returns False if recalculation is ALLOWED.
    """
    user = db.query(User).filter(User.user_id == user_id).first()

    # Check last_recalculation_at within 24h
    if user and user.last_recalculation_at:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        last_recalc = user.last_recalculation_at
        # Normalize timezone — SQLite returns naive datetimes
        if last_recalc.tzinfo is None:
            last_recalc = last_recalc.replace(tzinfo=timezone.utc)
        if last_recalc > cutoff:
            return True

    # Check for pending recalculations
    pending = (
        db.query(PathRecalculation)
        .filter(
            PathRecalculation.user_id == user_id,
            PathRecalculation.status == RecalculationStatus.PENDING.value,
        )
        .first()
    )
    if pending:
        return True

    return False
