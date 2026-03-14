"""Tests for BaseBureauParser shared utility methods."""

from datetime import date

from app.services.report_parser.base_parser import BaseBureauParser


class TestParseDate:
    """BaseBureauParser.parse_date() handles various date formats."""

    def test_mm_dd_yyyy_slash(self):
        assert BaseBureauParser.parse_date("01/15/2025") == date(2025, 1, 15)

    def test_mm_dd_yyyy_dash(self):
        assert BaseBureauParser.parse_date("03-28-2024") == date(2024, 3, 28)

    def test_yyyy_mm_dd_iso(self):
        assert BaseBureauParser.parse_date("2024-12-31") == date(2024, 12, 31)

    def test_mm_yyyy_slash(self):
        assert BaseBureauParser.parse_date("6/2024") == date(2024, 6, 1)

    def test_mm_yyyy_dash(self):
        assert BaseBureauParser.parse_date("11-2023") == date(2023, 11, 1)

    def test_month_name_yyyy(self):
        assert BaseBureauParser.parse_date("January 2024") == date(2024, 1, 1)

    def test_month_abbreviation_yyyy(self):
        assert BaseBureauParser.parse_date("Sep 2025") == date(2025, 9, 1)

    def test_empty_returns_none(self):
        assert BaseBureauParser.parse_date("") is None

    def test_dash_returns_none(self):
        assert BaseBureauParser.parse_date("-") is None

    def test_na_returns_none(self):
        assert BaseBureauParser.parse_date("N/A") is None
        assert BaseBureauParser.parse_date("na") is None

    def test_none_like_returns_none(self):
        assert BaseBureauParser.parse_date("none") is None

    def test_whitespace_stripped(self):
        assert BaseBureauParser.parse_date("  01/15/2025  ") == date(2025, 1, 15)

    def test_invalid_date_returns_none(self):
        assert BaseBureauParser.parse_date("13/45/2025") is None

    def test_single_digit_month(self):
        assert BaseBureauParser.parse_date("1/5/2025") == date(2025, 1, 5)

    def test_parse_date_iso_preferred_over_us(self):
        """L4: ISO YYYY-MM-DD is tried first so '2025-01-03' is unambiguously Jan 3."""
        result = BaseBureauParser.parse_date("2025-01-03")
        assert result == date(2025, 1, 3)

    def test_parse_date_trailing_garbage_rejected(self):
        """L5: Trailing garbage after a valid date should not match."""
        assert BaseBureauParser.parse_date("01/15/2025GARBAGE") is None
        assert BaseBureauParser.parse_date("2025-01-15GARBAGE") is None
        assert BaseBureauParser.parse_date("6/2024extra") is None


class TestParseDollar:
    """BaseBureauParser.parse_dollar() handles various currency formats."""

    def test_standard_dollar(self):
        assert BaseBureauParser.parse_dollar("$1,234.56") == 1234.56

    def test_no_dollar_sign(self):
        assert BaseBureauParser.parse_dollar("1234.56") == 1234.56

    def test_zero(self):
        assert BaseBureauParser.parse_dollar("$0") == 0.0

    def test_whole_number(self):
        assert BaseBureauParser.parse_dollar("5000") == 5000.0

    def test_negative_leading_minus(self):
        assert BaseBureauParser.parse_dollar("-$123.45") == -123.45

    def test_negative_parentheses(self):
        assert BaseBureauParser.parse_dollar("($500.00)") == -500.0

    def test_empty_returns_none(self):
        assert BaseBureauParser.parse_dollar("") is None

    def test_dash_returns_none(self):
        assert BaseBureauParser.parse_dollar("-") is None

    def test_na_returns_none(self):
        assert BaseBureauParser.parse_dollar("N/A") is None

    def test_double_dash_returns_none(self):
        assert BaseBureauParser.parse_dollar("--") is None

    def test_whitespace_stripped(self):
        assert BaseBureauParser.parse_dollar("  $100  ") == 100.0

    def test_large_amount(self):
        assert BaseBureauParser.parse_dollar("$1,000,000.00") == 1000000.0

    def test_none_input_returns_none(self):
        assert BaseBureauParser.parse_dollar(None) is None


class TestExtractLast4:
    """BaseBureauParser.extract_last4() handles masked account numbers."""

    def test_xxxx_prefix(self):
        assert BaseBureauParser.extract_last4("XXXX1234") == "1234"

    def test_asterisk_prefix(self):
        assert BaseBureauParser.extract_last4("****5678") == "5678"

    def test_dots_prefix(self):
        assert BaseBureauParser.extract_last4("...9012") == "9012"

    def test_full_number_takes_last4(self):
        assert BaseBureauParser.extract_last4("4111111111111111") == "1111"

    def test_short_number(self):
        assert BaseBureauParser.extract_last4("123") == "123"

    def test_empty_returns_none(self):
        assert BaseBureauParser.extract_last4("") is None

    def test_none_returns_none(self):
        assert BaseBureauParser.extract_last4(None) is None

    def test_no_digits_returns_none(self):
        assert BaseBureauParser.extract_last4("XXXX") is None


class TestDetectAuthorizedUser:
    """BaseBureauParser.detect_authorized_user()."""

    def test_authorized_user(self):
        assert BaseBureauParser.detect_authorized_user("Owner: Authorized User") is True

    def test_individual_authorized(self):
        assert BaseBureauParser.detect_authorized_user("Individual Account - Authorized") is True

    def test_ownership_authorized(self):
        assert BaseBureauParser.detect_authorized_user("Ownership: Authorized User") is True

    def test_not_authorized(self):
        assert BaseBureauParser.detect_authorized_user("Owner: Individual") is False

    def test_case_insensitive(self):
        assert BaseBureauParser.detect_authorized_user("AUTHORIZED USER") is True

    def test_empty(self):
        assert BaseBureauParser.detect_authorized_user("") is False
