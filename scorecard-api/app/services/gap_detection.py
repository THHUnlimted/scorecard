"""Gap detection service — orchestrates cross-bureau tradeline analysis.

When a dispute resolves successfully at one bureau, this service:
1. Queries the user's dispute instances across all bureaus
2. Normalizes tradeline data and computes canonical keys
3. Validates data quality via Great Expectations suites
4. Identifies gaps (missing bureaus, balance mismatches)
5. Scores gaps by priority
6. Creates GapRecommendation records
"""

import logging
import uuid
from typing import Optional

from sqlalchemy.orm import Session

from app.models.dispute import Bureau, DisputeInstance, DisputeStatus
from app.models.gap import GapRecommendation, GapStatus, GapType
from app.services.gap_expectations import GapExpectationService
from app.services.normalization import NormalizedTradeline, TradelineNormalizer

logger = logging.getLogger(__name__)

ALL_BUREAUS = {b.value for b in Bureau}

# Priority weights for gap scoring
_WEIGHT_GAP_TYPE = {
    GapType.MISSING_AT_BUREAU: 0.8,
    GapType.BALANCE_MISMATCH: 0.5,
    GapType.STATUS_MISMATCH: 0.3,
}


class GapDetectionService:
    """Detects cross-bureau tradeline gaps and creates recommendations."""

    def __init__(
        self,
        fuzzy_threshold: int = 85,
        balance_tolerance_pct: float = 10.0,
    ):
        self.normalizer = TradelineNormalizer(fuzzy_threshold=fuzzy_threshold)
        self.expectations = GapExpectationService()
        self.balance_tolerance_pct = balance_tolerance_pct

    def detect_gaps(
        self,
        resolved_instance: DisputeInstance,
        db: Session,
    ) -> list[GapRecommendation]:
        """Run gap detection for a resolved dispute instance.

        Queries all of the user's dispute instances, normalizes
        tradeline data, validates with Great Expectations, and creates
        GapRecommendation records for any gaps found.

        Handles missing data gracefully — if the user has no tradeline
        data for a bureau, that bureau is skipped (not crashed).

        Returns the list of created GapRecommendation records.
        """
        user_id = resolved_instance.user_id
        source_bureau = (
            resolved_instance.bureau.value
            if hasattr(resolved_instance.bureau, "value")
            else resolved_instance.bureau
        )

        # Skip if no creditor name on the resolved instance
        if not resolved_instance.creditor_name:
            logger.info(
                "Skipping gap detection for instance %s — no creditor_name",
                resolved_instance.id,
            )
            return []

        # Get all user's dispute instances (across all bureaus)
        all_instances = (
            db.query(DisputeInstance)
            .filter(DisputeInstance.user_id == user_id)
            .all()
        )

        # Build normalized tradeline records
        tradeline_records = []
        normalized_map: dict[str, list[NormalizedTradeline]] = {}

        for inst in all_instances:
            if not inst.creditor_name:
                continue

            bureau_val = (
                inst.bureau.value
                if hasattr(inst.bureau, "value")
                else inst.bureau
            )

            normalized = self.normalizer.normalize_tradeline(
                creditor_name=inst.creditor_name,
                account_suffix=inst.account_number_last4,
                reported_balance=inst.reported_balance,
                bureau=bureau_val,
                source_instance_id=str(inst.id),
            )

            tradeline_records.append(
                {
                    "creditor_name": inst.creditor_name,
                    "bureau": bureau_val,
                    "reported_balance": inst.reported_balance,
                    "account_suffix": inst.account_number_last4 or "",
                    "canonical_key": normalized.canonical_key,
                    "instance_id": str(inst.id),
                }
            )

            normalized_map.setdefault(normalized.canonical_key, []).append(
                normalized
            )

        # Run Great Expectations Suite 1: data quality
        quality_result = self.expectations.validate_tradeline_quality(
            tradeline_records
        )
        if not quality_result.success:
            logger.warning(
                "Tradeline data quality issues for user %s: %s",
                user_id,
                [
                    r.details
                    for r in quality_result.results
                    if not r.success
                ],
            )

        # Normalize the resolved instance
        resolved_normalized = self.normalizer.normalize_tradeline(
            creditor_name=resolved_instance.creditor_name,
            account_suffix=resolved_instance.account_number_last4,
            reported_balance=resolved_instance.reported_balance,
            bureau=source_bureau,
            source_instance_id=str(resolved_instance.id),
        )

        # Find which bureaus have a matching tradeline
        bureaus_with_match: dict[str, NormalizedTradeline] = {
            source_bureau: resolved_normalized
        }

        for key, tradelines in normalized_map.items():
            for tl in tradelines:
                if tl.bureau == source_bureau:
                    continue
                is_match, score = self.normalizer.are_same_tradeline(
                    name_a=resolved_normalized.original_creditor_name,
                    suffix_a=resolved_normalized.account_suffix,
                    name_b=tl.original_creditor_name,
                    suffix_b=tl.account_suffix,
                    balance_a=resolved_normalized.reported_balance,
                    balance_b=tl.reported_balance,
                    balance_tolerance_pct=self.balance_tolerance_pct,
                )
                if is_match and tl.bureau not in bureaus_with_match:
                    bureaus_with_match[tl.bureau] = tl

        # Build presence records for GE Suite 2
        presence_record = {
            "canonical_key": resolved_normalized.canonical_key,
        }
        for bureau in ALL_BUREAUS:
            presence_record[bureau] = bureau in bureaus_with_match

        presence_result = self.expectations.validate_cross_bureau_presence(
            [presence_record]
        )

        # Build balance records for GE Suite 3
        balance_records = self._compute_balance_variances(
            resolved_normalized, bureaus_with_match
        )
        balance_result = self.expectations.validate_balance_consistency(
            balance_records, tolerance_pct=self.balance_tolerance_pct
        )

        # Create gap recommendations
        recommendations = []

        # Missing bureau gaps
        missing_bureaus = ALL_BUREAUS - set(bureaus_with_match.keys())
        for target_bureau in missing_bureaus:
            priority = self._compute_priority_score(
                GapType.MISSING_AT_BUREAU, match_score=0.0
            )
            rec = GapRecommendation(
                id=uuid.uuid4(),
                user_id=user_id,
                source_instance_id=resolved_instance.id,
                source_bureau=source_bureau,
                target_bureau=target_bureau,
                creditor_name=resolved_instance.creditor_name,
                account_number_suffix=resolved_instance.account_number_last4,
                gap_type=GapType.MISSING_AT_BUREAU,
                match_score=0.0,
                priority_score=priority,
                status=GapStatus.PENDING,
                metadata_={
                    "quality_validation": {
                        "success": quality_result.success,
                        "suite": quality_result.suite_name,
                    },
                    "presence_validation": {
                        "success": presence_result.success,
                        "suite": presence_result.suite_name,
                    },
                    "source_balance": resolved_instance.reported_balance,
                },
            )
            db.add(rec)
            recommendations.append(rec)

        # Balance mismatch gaps (tradeline exists but balance differs)
        for br in balance_records:
            if br.get("balance_variance_pct", 0) > self.balance_tolerance_pct:
                target_bureau = br["target_bureau"]
                match_score = br.get("match_score", 0.0)
                priority = self._compute_priority_score(
                    GapType.BALANCE_MISMATCH, match_score=match_score
                )
                rec = GapRecommendation(
                    id=uuid.uuid4(),
                    user_id=user_id,
                    source_instance_id=resolved_instance.id,
                    source_bureau=source_bureau,
                    target_bureau=target_bureau,
                    creditor_name=resolved_instance.creditor_name,
                    account_number_suffix=resolved_instance.account_number_last4,
                    gap_type=GapType.BALANCE_MISMATCH,
                    match_score=match_score,
                    priority_score=priority,
                    status=GapStatus.PENDING,
                    metadata_={
                        "source_balance": resolved_instance.reported_balance,
                        "target_balance": br.get("target_balance"),
                        "variance_pct": br["balance_variance_pct"],
                        "balance_validation": {
                            "success": balance_result.success,
                            "suite": balance_result.suite_name,
                        },
                    },
                )
                db.add(rec)
                recommendations.append(rec)

        if recommendations:
            db.flush()

        logger.info(
            "Gap detection for instance %s: found %d gaps "
            "(missing=%d, balance=%d)",
            resolved_instance.id,
            len(recommendations),
            len(missing_bureaus),
            len(recommendations) - len(missing_bureaus),
        )

        return recommendations

    def _compute_balance_variances(
        self,
        source: NormalizedTradeline,
        bureaus_with_match: dict[str, NormalizedTradeline],
    ) -> list[dict]:
        """Compute balance variance between source and matched tradelines."""
        # Zero/negative balance exclusion: paid-off accounts (balance == 0)
        # and negative balances are excluded from balance-mismatch gap
        # detection.  Rationale: a $0 balance is the expected state for a
        # paid-off tradeline, so comparing it across bureaus would generate
        # false-positive mismatch alerts.  Tradeoff: if one bureau reports
        # $0 while another still shows a positive balance, this will NOT
        # create a BALANCE_MISMATCH gap — only a MISSING_AT_BUREAU gap
        # (if the tradeline is absent) will be generated.
        if source.reported_balance is None or source.reported_balance <= 0:
            return []

        records = []
        for bureau, tl in bureaus_with_match.items():
            if bureau == source.bureau:
                continue
            # Skip zero/negative target balances — same rationale as
            # the source check above (see zero-balance exclusion comment).
            if tl.reported_balance is None or tl.reported_balance <= 0:
                continue

            max_bal = max(source.reported_balance, tl.reported_balance)
            variance_pct = (
                abs(source.reported_balance - tl.reported_balance)
                / max_bal
                * 100
            )

            # Compute match score for this pair
            _, match_score = self.normalizer.are_same_tradeline(
                name_a=source.original_creditor_name,
                suffix_a=source.account_suffix,
                name_b=tl.original_creditor_name,
                suffix_b=tl.account_suffix,
            )

            records.append(
                {
                    "canonical_key": source.canonical_key,
                    "target_bureau": bureau,
                    "source_balance": source.reported_balance,
                    "target_balance": tl.reported_balance,
                    "balance_variance_pct": variance_pct,
                    "match_score": float(match_score),
                }
            )

        return records

    def _compute_priority_score(
        self,
        gap_type: GapType,
        match_score: float = 0.0,
    ) -> float:
        """Score a gap for prioritization.

        Priority is based on:
        - Gap type weight (missing > balance mismatch > status mismatch)
        - Match confidence (higher match = higher priority for mismatches)

        Returns a score between 0.0 and 1.0.
        """
        type_weight = _WEIGHT_GAP_TYPE.get(gap_type, 0.3)

        if gap_type == GapType.MISSING_AT_BUREAU:
            return type_weight

        # For mismatches, weight by match confidence
        confidence = match_score / 100.0 if match_score > 0 else 0.5
        return type_weight * confidence

    def get_user_gaps(
        self,
        user_id: str,
        db: Session,
        status: Optional[str] = None,
    ) -> list[GapRecommendation]:
        """Query gap recommendations for a user."""
        query = db.query(GapRecommendation).filter(
            GapRecommendation.user_id == user_id
        )
        if status:
            query = query.filter(GapRecommendation.status == status)
        return query.order_by(GapRecommendation.priority_score.desc()).all()

    def get_gap_by_id(
        self,
        gap_id: uuid.UUID,
        db: Session,
    ) -> Optional[GapRecommendation]:
        """Retrieve a single gap recommendation by ID."""
        return (
            db.query(GapRecommendation)
            .filter(GapRecommendation.id == gap_id)
            .first()
        )
