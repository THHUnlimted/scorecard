"""Tests for tradeline normalization and fuzzy matching."""

import pytest

from app.services.normalization import TradelineNormalizer


class TestNormalizeCreditorName:
    """Test creditor name normalization."""

    def test_basic_lowercase(self):
        n = TradelineNormalizer()
        assert n.normalize_creditor_name("Chase Bank") == "chase"

    def test_strips_corporate_suffixes(self):
        n = TradelineNormalizer()
        assert n.normalize_creditor_name("Capital One Financial Corp") == "capital one"
        result = n.normalize_creditor_name("Wells Fargo Bank, N.A.")
        assert "wells fargo" in result
        assert "bank" not in result
        assert "n.a." not in result

    def test_collapses_whitespace(self):
        n = TradelineNormalizer()
        result = n.normalize_creditor_name("  Chase   Bank   Inc  ")
        assert result == "chase"

    def test_empty_string(self):
        n = TradelineNormalizer()
        assert n.normalize_creditor_name("") == ""

    def test_strips_llc(self):
        n = TradelineNormalizer()
        result = n.normalize_creditor_name("Discover Financial Services LLC")
        assert "llc" not in result
        assert "services" not in result


class TestBuildCanonicalKey:
    """Test canonical key generation."""

    def test_with_suffix(self):
        n = TradelineNormalizer()
        key = n.build_canonical_key("Chase Bank", "1234")
        assert key == "chase|1234"

    def test_without_suffix(self):
        n = TradelineNormalizer()
        key = n.build_canonical_key("Chase Bank", "")
        assert key == "chase"

    def test_none_suffix(self):
        n = TradelineNormalizer()
        key = n.build_canonical_key("Chase Bank", None)
        assert key == "chase"

    def test_deterministic(self):
        n = TradelineNormalizer()
        k1 = n.build_canonical_key("Chase Bank Inc", "5678")
        k2 = n.build_canonical_key("CHASE BANK INC", "5678")
        assert k1 == k2


class TestMatchCreditorNames:
    """Test fuzzy creditor name matching."""

    def test_exact_match(self):
        n = TradelineNormalizer()
        score = n.match_creditor_names("Chase Bank", "Chase Bank")
        assert score == 100

    def test_similar_names(self):
        n = TradelineNormalizer()
        score = n.match_creditor_names("Chase Bank NA", "Chase Bank")
        assert score >= 85

    def test_different_names(self):
        n = TradelineNormalizer()
        score = n.match_creditor_names("Chase Bank", "Wells Fargo")
        assert score < 50

    def test_word_order_invariant(self):
        n = TradelineNormalizer()
        score = n.match_creditor_names(
            "Capital One Auto Finance", "Auto Finance Capital One"
        )
        assert score >= 85

    def test_empty_names(self):
        n = TradelineNormalizer()
        assert n.match_creditor_names("", "Chase") == 0
        assert n.match_creditor_names("Chase", "") == 0
        assert n.match_creditor_names("", "") == 0


class TestAreSameTradeline:
    """Test tradeline matching logic."""

    def test_same_name_same_suffix(self):
        n = TradelineNormalizer()
        is_match, score = n.are_same_tradeline(
            "Chase Bank", "1234", "Chase Bank NA", "1234"
        )
        assert is_match is True
        assert score >= 85

    def test_same_name_different_suffix(self):
        n = TradelineNormalizer()
        is_match, _ = n.are_same_tradeline(
            "Chase Bank", "1234", "Chase Bank", "5678"
        )
        assert is_match is False

    def test_different_name(self):
        n = TradelineNormalizer()
        is_match, _ = n.are_same_tradeline(
            "Chase Bank", "1234", "Wells Fargo", "1234"
        )
        assert is_match is False

    def test_no_suffix_match(self):
        n = TradelineNormalizer()
        is_match, score = n.are_same_tradeline(
            "Chase Bank", None, "Chase Bank", None
        )
        assert is_match is True

    def test_one_suffix_missing(self):
        n = TradelineNormalizer()
        is_match, score = n.are_same_tradeline(
            "Chase Bank", "1234", "Chase Bank NA", ""
        )
        assert is_match is True

    def test_balance_tolerance(self):
        n = TradelineNormalizer()
        # Same tradeline, balance within tolerance
        is_match, _ = n.are_same_tradeline(
            "Chase Bank", "1234", "Chase Bank", "1234",
            balance_a=5000.0, balance_b=5200.0,
            balance_tolerance_pct=10.0,
        )
        assert is_match is True

    def test_custom_threshold(self):
        n = TradelineNormalizer(fuzzy_threshold=95)
        # With higher threshold, slightly different names might not match
        is_match, score = n.are_same_tradeline(
            "Capital One Financial", None,
            "Cap One", None,
        )
        # Score should be lower than 95
        if score < 95:
            assert is_match is False


class TestFindMatches:
    """Test finding matches from candidate list."""

    def test_finds_matching_candidates(self):
        n = TradelineNormalizer()
        target = n.normalize_tradeline(
            "Chase Bank", "1234", 5000.0, "experian", "inst-1"
        )
        candidates = [
            n.normalize_tradeline(
                "Chase Bank NA", "1234", 5100.0, "equifax", "inst-2"
            ),
            n.normalize_tradeline(
                "Wells Fargo", "5678", 3000.0, "transunion", "inst-3"
            ),
        ]
        matches = n.find_matches(target, candidates)
        assert len(matches) == 1
        assert matches[0][0].bureau == "equifax"

    def test_skips_same_bureau(self):
        n = TradelineNormalizer()
        target = n.normalize_tradeline(
            "Chase Bank", "1234", 5000.0, "experian", "inst-1"
        )
        candidates = [
            n.normalize_tradeline(
                "Chase Bank", "1234", 5000.0, "experian", "inst-1b"
            ),
        ]
        matches = n.find_matches(target, candidates)
        assert len(matches) == 0

    def test_empty_candidates(self):
        n = TradelineNormalizer()
        target = n.normalize_tradeline(
            "Chase Bank", "1234", 5000.0, "experian", "inst-1"
        )
        matches = n.find_matches(target, [])
        assert len(matches) == 0

    def test_sorted_by_score_descending(self):
        n = TradelineNormalizer()
        target = n.normalize_tradeline(
            "Chase Bank", "1234", 5000.0, "experian", "inst-1"
        )
        candidates = [
            n.normalize_tradeline(
                "Chase", "1234", 5000.0, "equifax", "inst-2"
            ),
            n.normalize_tradeline(
                "Chase Bank", "1234", 5000.0, "transunion", "inst-3"
            ),
        ]
        matches = n.find_matches(target, candidates)
        if len(matches) >= 2:
            assert matches[0][1] >= matches[1][1]


class TestThresholdValidation:
    """Test threshold configuration."""

    def test_valid_threshold(self):
        n = TradelineNormalizer(fuzzy_threshold=50)
        assert n.fuzzy_threshold == 50

    def test_invalid_threshold_negative(self):
        with pytest.raises(ValueError):
            TradelineNormalizer(fuzzy_threshold=-1)

    def test_invalid_threshold_over_100(self):
        with pytest.raises(ValueError):
            TradelineNormalizer(fuzzy_threshold=101)
