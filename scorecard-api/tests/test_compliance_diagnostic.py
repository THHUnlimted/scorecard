"""Compliance tests for ContentType.DIAGNOSTIC_LANGUAGE.

Verifies:
- DIAGNOSTIC_LANGUAGE routing works in CROAComplianceValidator
- Prohibited diagnostic patterns are caught
- Statistical framing passes compliance
- Guarantee language fails
- Existing compliance tests are not broken
"""

import pytest

from app.services.compliance.base import ContentType
from app.services.compliance.validator import CROAComplianceValidator


class TestDiagnosticLanguageCompliance:
    """Test ContentType.DIAGNOSTIC_LANGUAGE compliance routing."""

    def setup_method(self):
        self.validator = CROAComplianceValidator()

    # --- Routing ---

    def test_diagnostic_language_content_type_exists(self):
        assert ContentType.DIAGNOSTIC_LANGUAGE == "diagnostic_language"

    def test_diagnostic_language_routing_works(self):
        """Validate that DIAGNOSTIC_LANGUAGE hits the diagnostic_language rule set."""
        text = "Your score could improve by an estimated 20-40 points."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is True

    # --- Prohibited diagnostic patterns caught ---

    def test_exact_point_increase_caught(self):
        text = "Your score will increase by exactly 50 points."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is False
        assert len(result.violations) >= 1

    def test_guaranteed_to_reach_caught(self):
        text = "You are guaranteed to reach a 750 score."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is False

    def test_will_fix_credit_caught(self):
        text = "We will fix your credit within 6 months."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is False

    def test_score_will_definitely_caught(self):
        text = "Your score will definitely go up."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is False

    def test_exact_points_pattern_caught(self):
        text = "This will result in exactly 30 points improvement."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is False

    # --- Superset: simulation language caught ---

    def test_guaranteed_score_from_simulation_caught(self):
        text = "This gives you a guaranteed score improvement."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is False

    def test_score_will_increase_from_simulation_caught(self):
        text = "Your score will increase significantly."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is False

    # --- Superset: guarantee language caught ---

    def test_guarantee_phrase_caught(self):
        text = "We guarantee this will work for you."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is False

    def test_promise_phrase_caught(self):
        text = "We promise your score will rise."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is False

    # --- Statistical framing passes ---

    def test_estimated_range_passes(self):
        text = "Based on community data, paying down this balance could improve your score by an estimated 20-40 points."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is True
        assert result.violations == []

    def test_community_data_framing_passes(self):
        text = "Community data suggests keeping utilization below 9% for optimal score impact."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is True

    def test_hedging_language_passes(self):
        text = "Reducing your utilization may contribute to a score improvement of approximately 15-30 points."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is True

    def test_factual_utilization_passes(self):
        text = "78% utilization on Chase Freedom."
        result = self.validator.validate_text(text, ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is True

    def test_empty_text_passes(self):
        result = self.validator.validate_text("", ContentType.DIAGNOSTIC_LANGUAGE)
        assert result.passed is True

    # --- Existing content types still work ---

    def test_simulation_language_still_works(self):
        text = "Your score could improve with this action."
        result = self.validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is True

    def test_path_recommendation_still_works(self):
        text = "Consider paying down your highest-balance card first."
        result = self.validator.validate_text(text, ContentType.PATH_RECOMMENDATION)
        assert result.passed is True

    def test_simulation_guarantee_still_fails(self):
        text = "We guarantee your score will increase."
        result = self.validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is False
