"""Tradeline normalization and fuzzy matching across bureaus.

Produces canonical matching keys from per-bureau tradeline data so that
the same account appearing differently at Experian, Equifax, and TransUnion
can be identified as one tradeline.

Uses thefuzz for creditor name matching with a configurable threshold.
"""

import logging
import re
from dataclasses import dataclass
from typing import Optional

from thefuzz import fuzz

logger = logging.getLogger(__name__)

# Common suffixes/prefixes to strip for normalization
_NOISE_PATTERNS = re.compile(
    r"\b(inc|llc|corp|corporation|co|company|ltd|limited|na|"
    r"bank|financial|services|group|holdings)\b"
    r"|n\.a\.",
    re.IGNORECASE,
)
_WHITESPACE = re.compile(r"\s+")

# Known servicer aliases — same entity reported under different names
# across bureaus.  Map each alias to a canonical name.
_CREDITOR_ALIASES: dict[str, str] = {
    "mohela": "missouri higher education loan",
    "mohela/dept of ed": "missouri higher education loan",
    "dept of ed/mohela": "missouri higher education loan",
    "wfbna card": "wells fargo card serv",
    "wfbna": "wells fargo card serv",
}


@dataclass(frozen=True)
class NormalizedTradeline:
    """Canonical representation of a tradeline for matching."""

    canonical_key: str
    creditor_name_normalized: str
    account_suffix: str
    reported_balance: Optional[float]
    bureau: str
    source_instance_id: str
    original_creditor_name: str


class TradelineNormalizer:
    """Normalizes and matches tradelines across bureaus.

    Args:
        fuzzy_threshold: Minimum token_sort_ratio score (0-100) for a
            creditor name match.  Default 85 per spec.
    """

    def __init__(self, fuzzy_threshold: int = 85):
        if not 0 <= fuzzy_threshold <= 100:
            raise ValueError("fuzzy_threshold must be between 0 and 100")
        self.fuzzy_threshold = fuzzy_threshold

    def normalize_creditor_name(self, name: str) -> str:
        """Produce a canonical creditor name for matching.

        Steps:
        1. Lowercase
        2. Resolve known servicer aliases (Mohela → Missouri Higher Education Loan)
        3. Remove common corporate suffixes (Inc, LLC, Corp, etc.)
        4. Collapse whitespace
        5. Strip leading/trailing whitespace
        """
        if not name:
            return ""
        normalized = name.lower().strip()
        # Resolve known aliases before noise removal
        if normalized in _CREDITOR_ALIASES:
            normalized = _CREDITOR_ALIASES[normalized]
        normalized = _NOISE_PATTERNS.sub("", normalized)
        normalized = _WHITESPACE.sub(" ", normalized).strip()
        return normalized

    def build_canonical_key(
        self,
        creditor_name: str,
        account_suffix: str,
    ) -> str:
        """Build a deterministic canonical key from tradeline fields.

        The key combines normalized creditor name and account suffix.
        This provides a stable identifier for the same tradeline across
        bureaus.
        """
        norm_name = self.normalize_creditor_name(creditor_name)
        suffix = (account_suffix or "").strip().lower()
        return f"{norm_name}|{suffix}" if suffix else norm_name

    def normalize_tradeline(
        self,
        creditor_name: str,
        account_suffix: Optional[str],
        reported_balance: Optional[float],
        bureau: str,
        source_instance_id: str,
    ) -> NormalizedTradeline:
        """Normalize a single tradeline record."""
        canonical_key = self.build_canonical_key(
            creditor_name, account_suffix or ""
        )
        return NormalizedTradeline(
            canonical_key=canonical_key,
            creditor_name_normalized=self.normalize_creditor_name(creditor_name),
            account_suffix=(account_suffix or "").strip(),
            reported_balance=reported_balance,
            bureau=bureau,
            source_instance_id=source_instance_id,
            original_creditor_name=creditor_name,
        )

    def match_creditor_names(self, name_a: str, name_b: str) -> int:
        """Compute fuzzy match score between two creditor names.

        Uses token_sort_ratio which handles word order differences
        (e.g. "Chase Bank" vs "Bank of Chase").

        Returns:
            Score 0-100.  Higher = more similar.
        """
        norm_a = self.normalize_creditor_name(name_a)
        norm_b = self.normalize_creditor_name(name_b)
        if not norm_a or not norm_b:
            return 0
        return fuzz.token_sort_ratio(norm_a, norm_b)

    def are_same_tradeline(
        self,
        name_a: str,
        suffix_a: Optional[str],
        name_b: str,
        suffix_b: Optional[str],
        balance_a: Optional[float] = None,
        balance_b: Optional[float] = None,
        balance_tolerance_pct: float = 10.0,
    ) -> tuple[bool, int]:
        """Determine if two tradeline records refer to the same account.

        Matching criteria:
        1. Creditor name fuzzy match >= threshold
        2. Account suffix matches (if both present)
        3. Balance within tolerance (if both present, optional boost)

        Returns:
            (is_match, match_score) tuple.
        """
        # Creditor name match
        name_score = self.match_creditor_names(name_a, name_b)
        if name_score < self.fuzzy_threshold:
            return False, name_score

        # Account suffix match (if both present, must match)
        sa = (suffix_a or "").strip()
        sb = (suffix_b or "").strip()
        if sa and sb and sa != sb:
            return False, name_score

        # Balance tolerance check (informational, doesn't block match)
        if (
            balance_a is not None
            and balance_b is not None
            and balance_a > 0
            and balance_b > 0
        ):
            max_bal = max(balance_a, balance_b)
            delta_pct = abs(balance_a - balance_b) / max_bal * 100
            if delta_pct > balance_tolerance_pct:
                # Still a match by name/suffix, but flag balance mismatch
                logger.debug(
                    "Balance mismatch: %.2f vs %.2f (%.1f%% delta)",
                    balance_a,
                    balance_b,
                    delta_pct,
                )

        return True, name_score

    def find_matches(
        self,
        target: NormalizedTradeline,
        candidates: list[NormalizedTradeline],
        balance_tolerance_pct: float = 10.0,
    ) -> list[tuple[NormalizedTradeline, int]]:
        """Find matching tradelines from a list of candidates.

        Returns list of (candidate, score) tuples sorted by score descending.
        """
        matches = []
        for candidate in candidates:
            if candidate.bureau == target.bureau:
                continue  # Skip same-bureau records
            is_match, score = self.are_same_tradeline(
                name_a=target.original_creditor_name,
                suffix_a=target.account_suffix,
                name_b=candidate.original_creditor_name,
                suffix_b=candidate.account_suffix,
                balance_a=target.reported_balance,
                balance_b=candidate.reported_balance,
                balance_tolerance_pct=balance_tolerance_pct,
            )
            if is_match:
                matches.append((candidate, score))
        matches.sort(key=lambda x: x[1], reverse=True)
        return matches
