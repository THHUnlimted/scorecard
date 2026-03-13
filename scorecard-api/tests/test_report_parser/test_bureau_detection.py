"""Tests for bureau detection from credit report text."""

import pytest
from app.services.report_parser.bureau_detection import detect_bureau


class TestDetectBureau:
    """Bureau detection from extracted PDF text."""

    def test_equifax_credit_report(self):
        text = "Some preamble\nEquifax Credit Report\nGenerated on 01/01/2026"
        assert detect_bureau(text) == "equifax"

    def test_equifax_domain(self):
        text = "For more information visit equifax.com"
        assert detect_bureau(text) == "equifax"

    def test_equifax_information_services(self):
        text = "Equifax Information Services LLC\nP.O. Box 740241"
        assert detect_bureau(text) == "equifax"

    def test_equifax_case_insensitive(self):
        text = "EQUIFAX CREDIT REPORT"
        assert detect_bureau(text) == "equifax"

    def test_transunion_basic(self):
        text = "TransUnion Credit Report\nReport Date: 01/01/2026"
        assert detect_bureau(text) == "transunion"

    def test_transunion_domain(self):
        text = "Visit transunion.com for your report"
        assert detect_bureau(text) == "transunion"

    def test_transunion_llc(self):
        text = "Trans Union LLC\nChicago, IL"
        assert detect_bureau(text) == "transunion"

    def test_experian_basic(self):
        text = "Experian Credit Report\nAs of 01/01/2026"
        assert detect_bureau(text) == "experian"

    def test_experian_domain(self):
        text = "Report from usa.experian.com"
        assert detect_bureau(text) == "experian"

    def test_unknown_returns_none(self):
        text = "This is just some random text with no bureau markers."
        assert detect_bureau(text) is None

    def test_empty_text_returns_none(self):
        assert detect_bureau("") is None

    def test_multi_bureau_raises_error(self):
        text = "Equifax Credit Report\nTransUnion Credit Report"
        with pytest.raises(ValueError, match="Multiple bureaus detected"):
            detect_bureau(text)

    def test_equifax_and_experian_raises_error(self):
        text = "Equifax Information Services\nExperian Credit Report"
        with pytest.raises(ValueError, match="Multiple bureaus detected"):
            detect_bureau(text)

    def test_equifax_score_keyword(self):
        text = "Equifax Credit Score: 720"
        assert detect_bureau(text) == "equifax"
