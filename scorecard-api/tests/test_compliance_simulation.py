"""Tests for compliance validation of simulation language.

Tests that simulation-specific phrases are blocked/allowed and
ContentType routing works correctly.
"""

import pytest

from app.services.compliance.base import ContentType
from app.services.compliance.validator import CROAComplianceValidator


@pytest.fixture
def validator():
    return CROAComplianceValidator()


class TestSimulationLanguageCompliance:
    """Test simulation-specific compliance rules."""

    def test_compliant_text_passes(self, validator):
        text = (
            "Paying down your balance could reduce your utilization ratio, "
            "which may positively impact your credit score. "
            "This is an estimated projection based on general scoring principles."
        )
        result = validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is True
        assert result.violations == []

    def test_guaranteed_score_blocked(self, validator):
        text = "This action provides a guaranteed score increase."
        result = validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is False
        assert any("guaranteed" in v.lower() for v in result.violations)

    def test_score_will_increase_blocked(self, validator):
        text = "Your score will increase by 30 points."
        result = validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is False

    def test_will_boost_blocked(self, validator):
        text = "This action will boost your score significantly."
        result = validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is False

    def test_definitely_increase_blocked(self, validator):
        text = "Your score will definitely increase."
        result = validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is False

    def test_exact_score_blocked(self, validator):
        text = "We can predict the exact score you will get."
        result = validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is False

    def test_credit_repair_blocked(self, validator):
        text = "This credit repair action will fix your score."
        result = validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is False

    def test_hedging_language_allowed(self, validator):
        """Proper hedging language should pass compliance."""
        text = (
            "This action could potentially improve your score. "
            "Based on our estimates, you may see a change of 10-25 points. "
            "Results may vary depending on your specific credit profile."
        )
        result = validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is True

    def test_guarantee_language_also_checked(self, validator):
        """Simulation language check also validates guarantee language."""
        text = "We guarantee this will improve your credit."
        result = validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is False

    def test_will_raise_pattern(self, validator):
        text = "This will raise your score."
        result = validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is False

    def test_promised_score_blocked(self, validator):
        text = "We promise your score improvement."
        result = validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is False


class TestContentTypeRouting:
    """Test that ContentType correctly routes to the right rule set."""

    def test_dispute_letter_type_uses_letter_rules(self, validator):
        # "credit repair" is in prohibited_phrases (letter rules)
        text = "This is a credit repair service letter."
        result = validator.validate_text(text, ContentType.DISPUTE_LETTER)
        assert result.passed is False

    def test_simulation_type_uses_simulation_rules(self, validator):
        # "guaranteed score" is in simulation_language (not prohibited_phrases)
        text = "This is a guaranteed score prediction."
        result = validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result.passed is False

    def test_clean_text_passes_both_types(self, validator):
        text = "Your credit profile is being reviewed for potential improvements."
        result_letter = validator.validate_text(text, ContentType.DISPUTE_LETTER)
        result_sim = validator.validate_text(text, ContentType.SIMULATION_LANGUAGE)
        assert result_letter.passed is True
        assert result_sim.passed is True

    def test_validate_draft_still_works(self, validator):
        """Ensure existing validate_draft method still works after changes."""
        from app.schemas.ai import DisputeLetterDraft, LetterSection, RecipientInfo

        draft = DisputeLetterDraft(
            letter_type="bureau_dispute",
            subject_line="Request for investigation",
            sections=[
                LetterSection(section_name="Body", content="I am writing to dispute an inaccurate item."),
                LetterSection(section_name="Request", content="Please investigate this matter."),
            ],
            recipient_info=RecipientInfo(name="Experian"),
            legal_citations=["FCRA Section 611"],
            summary="Dispute of inaccurate tradeline reporting",
        )
        result = validator.validate_draft(draft)
        assert result.passed is True
