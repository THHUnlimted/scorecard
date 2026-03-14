"""Tests for the Equifax credit report parser."""

import unittest.mock
from datetime import date

from app.services.report_parser.equifax_parser import EquifaxParser


# ─── Realistic Equifax text fixtures ─────────────────────────────

# Note: Creditor names must match the parser's all-caps regex which
# accepts [A-Z &/\'\.\,\-] — no parentheses or digits.
EQUIFAX_ACCOUNT_SECTION = """Credit Accounts

CAPITAL ONE BANK, N.A.
P.O. Box 30285, Salt Lake City UT 84130-0285 | (800) 955-7070        Date Reported: 01/15/2026 | Balance: $2,150
Account Number: *4311 | Owner: Individual                            Credit Limit: $5,000 | High Credit: $5,000
Loan/Account Type: Revolving | Status: Current
Date Opened: 03/15/2020 Date of 1st Delinquency: -
Scheduled Payment Amount: $50 | Terms Frequency: Monthly

Payment History
Year Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec
2026
2025  OK  OK  OK  OK  OK  30  OK  OK  OK  OK  OK  OK

AMERICAN EXPRESS
100 Church St, New York NY 10007 | (800) 528-4800                    Date Reported: 01/10/2026 | Balance: $0
Account Number: *2001 | Owner: Authorized User                      Credit Limit: $10,000 | High Credit: $8,500
Loan/Account Type: Credit Card | Status: Paid and Closed
Date Opened: 06/01/2018 Date Closed: 11/15/2025
Scheduled Payment Amount: $0 | Terms Frequency: Monthly

Inquiries
"""

EQUIFAX_SCORE_SECTION = """
Equifax Credit Score: 720
Scoring Model: FICO Score 8
Score Date: 01/15/2026
"""

# Inquiry section: creditor name on one line, Date on the NEXT line
# (matching the parser's multiline regex)
EQUIFAX_INQUIRY_SECTION = """
Inquiries

CAPITAL ONE BANK
Date: 06/15/2025

DISCOVER FINANCIAL
Date: 03/22/2025
"""


class TestEquifaxParserAccounts:
    """EquifaxParser.parse_accounts() extracts account data."""

    def setup_method(self):
        self.parser = EquifaxParser()

    def test_extracts_two_accounts(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        assert len(accounts) == 2

    def test_first_account_creditor(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        assert accounts[0].creditor_name == "Capital One Bank, N.A."

    def test_first_account_last4(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        assert accounts[0].account_number_last4 == "4311"

    def test_first_account_balance(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        assert accounts[0].current_balance == 2150.0

    def test_first_account_limit(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        assert accounts[0].credit_limit == 5000.0

    def test_first_account_type(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        assert accounts[0].account_type == "credit_card"

    def test_first_account_status_current(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        assert accounts[0].payment_status == "current"

    def test_first_account_date_opened(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        assert accounts[0].date_opened == date(2020, 3, 15)

    def test_first_account_not_authorized(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        assert accounts[0].is_authorized_user is False

    def test_first_account_late_30_from_history(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        assert accounts[0].late_payments_30 == 1

    def test_second_account_authorized_user(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        assert accounts[1].is_authorized_user is True

    def test_second_account_status_closed(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        assert accounts[1].payment_status == "closed"

    def test_second_account_zero_balance(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        assert accounts[1].current_balance == 0.0

    def test_bureau_always_equifax(self):
        accounts = self.parser.parse_accounts(EQUIFAX_ACCOUNT_SECTION)
        for acct in accounts:
            assert acct.bureau == "equifax"

    def test_empty_text_returns_empty(self):
        accounts = self.parser.parse_accounts("")
        assert accounts == []

    def test_no_credit_accounts_section(self):
        accounts = self.parser.parse_accounts("Some random text without accounts")
        assert accounts == []


class TestEquifaxParserScores:
    """EquifaxParser.parse_scores() extracts credit scores."""

    def setup_method(self):
        self.parser = EquifaxParser()

    def test_extracts_score(self):
        scores = self.parser.parse_scores(EQUIFAX_SCORE_SECTION)
        assert len(scores) == 1

    def test_score_value(self):
        scores = self.parser.parse_scores(EQUIFAX_SCORE_SECTION)
        assert scores[0].score_value == 720

    def test_score_bureau(self):
        scores = self.parser.parse_scores(EQUIFAX_SCORE_SECTION)
        assert scores[0].bureau == "equifax"

    def test_no_score_in_text(self):
        scores = self.parser.parse_scores("No scores here at all")
        assert scores == []

    def test_ignores_invalid_score_range(self):
        text = "Score: 999"  # Outside 300-850 range
        scores = self.parser.parse_scores(text)
        assert scores == []


class TestEquifaxParserInquiries:
    """EquifaxParser.parse_inquiries() extracts inquiry data."""

    def setup_method(self):
        self.parser = EquifaxParser()

    def test_extracts_inquiries(self):
        inquiries = self.parser.parse_inquiries(EQUIFAX_INQUIRY_SECTION)
        assert len(inquiries) >= 1

    def test_first_inquiry_creditor(self):
        inquiries = self.parser.parse_inquiries(EQUIFAX_INQUIRY_SECTION)
        if inquiries:
            assert "Capital One" in inquiries[0].creditor_name

    def test_inquiry_type_is_hard(self):
        inquiries = self.parser.parse_inquiries(EQUIFAX_INQUIRY_SECTION)
        assert all(i.inquiry_type == "hard" for i in inquiries)

    def test_no_inquiries_section(self):
        inquiries = self.parser.parse_inquiries("No inquiries here")
        assert inquiries == []


class TestEquifaxPaymentHistoryLegend:
    """The payment history legend must not be counted as late payments."""

    def setup_method(self):
        self.parser = EquifaxParser()

    def test_legend_not_counted_as_late_payments(self):
        """Equifax prints a legend after the grid explaining each symbol.

        The legend text 'Paid on Time 30 30 Days Past Due 60 60 Days ...'
        must NOT be interpreted as actual late payment data.
        """
        section = (
            "AMERICAN EXPRESS\n"
            "addr | phone Date Reported: 03/06/2026 | Balance: $595\n"
            "Account Number: *9083 | Owner: Authorized User\n"
            "Payment History\n"
            "Year Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec\n"
            "2026\n"
            "2025\n"
            "2024\n"
            "Paid on Time 30 30 Days Past Due 60 60 Days Past Due "
            "90 90 Days Past Due 120 120 Days Past Due\n"
            "150 150 Days Past Due 180 180 Days Past Due V Voluntary "
            "Surrender F Foreclosure C Collection Account\n"
            "CO Charge Off B Included in Bankruptcy R Repossession "
            "TN Too New to Rate No Data Available\n"
            "24 Month History\n"
        )
        symbols = self.parser._extract_payment_history(section)
        assert symbols == [], f"Legend symbols leaked: {symbols}"

    def test_real_late_payments_still_detected(self):
        """Late payments on the same line as a year are still counted."""
        section = (
            "SOME CREDITOR\n"
            "addr | phone Date Reported: 01/01/2026\n"
            "Payment History\n"
            "Year Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec\n"
            "2025  OK  OK  OK  OK  OK  30  OK  OK  OK  OK  OK  OK\n"
            "Paid on Time 30 30 Days Past Due\n"
            "24 Month History\n"
        )
        symbols = self.parser._extract_payment_history(section)
        assert symbols == ["30"]


class TestEquifaxHeaderRegex:
    """M13: _ACCOUNT_HEADER_RE must not backtrack on pipeless text."""

    def test_header_regex_no_backtrack_on_pipeless_text(self):
        """Long text without pipe characters should not cause catastrophic backtracking."""
        import re
        import time
        from app.services.report_parser.equifax_parser import EquifaxParser

        parser = EquifaxParser()
        # Construct text that would cause catastrophic backtracking with .*? + DOTALL:
        # a valid-looking creditor name followed by many lines WITHOUT pipe characters
        pathological = "SOME CREDITOR NAME\n" + ("no pipe here\n" * 200) + "Date Reported: 01/01/2026"

        start = time.monotonic()
        # The regex should either match quickly or not match — not hang
        result = parser._ACCOUNT_HEADER_RE.search(pathological)
        elapsed = time.monotonic() - start

        # Should complete in under 1 second (catastrophic backtracking would take minutes)
        assert elapsed < 1.0, f"Regex took {elapsed:.2f}s — possible backtracking"
        # With the fix, this should NOT match because the pipe line is missing
        assert result is None


class TestEquifaxParserLogging:
    """L1: parse_accounts logs when skipping unparseable sections."""

    def setup_method(self):
        self.parser = EquifaxParser()

    def test_parse_accounts_logs_on_unparseable_section(self):
        """When _parse_one_account raises, parse_accounts should log a warning."""
        import logging

        # Build text with a valid-looking section header but corrupt data
        # that will cause _parse_one_account to be called but fail
        corrupt_section = (
            "Credit Accounts\n\n"
            "BROKEN CREDITOR\n"
            "addr | phone        Date Reported: INVALID\n"
            "Account Number: *0000 | Owner: Individual\n"
        )

        with unittest.mock.patch.object(
            self.parser,
            "_parse_one_account",
            side_effect=ValueError("test parse error"),
        ):
            with unittest.mock.patch(
                "app.services.report_parser.equifax_parser.logger"
            ) as mock_logger:
                # Need at least one section to iterate
                with unittest.mock.patch.object(
                    self.parser,
                    "_split_account_sections",
                    return_value=["fake section"],
                ):
                    accounts = self.parser.parse_accounts(corrupt_section)

                assert accounts == []
                mock_logger.warning.assert_called_once()
                assert "Skipping unparseable account section" in mock_logger.warning.call_args[0][0]


class TestEquifaxFullParse:
    """EquifaxParser.parse() template method produces a complete report."""

    def setup_method(self):
        self.parser = EquifaxParser()

    def test_parse_produces_report(self):
        text = EQUIFAX_ACCOUNT_SECTION + EQUIFAX_SCORE_SECTION + EQUIFAX_INQUIRY_SECTION
        report = self.parser.parse(text)
        assert report.bureau == "equifax"
        assert len(report.accounts) >= 1

    def test_parse_with_empty_text_has_warnings(self):
        report = self.parser.parse("")
        assert "No accounts were found in the report" in report.parse_warnings
        assert "No credit scores were found in the report" in report.parse_warnings
