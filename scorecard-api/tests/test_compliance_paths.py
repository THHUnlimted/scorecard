"""Compliance tests for PATH_RECOMMENDATION content type."""

from app.services.compliance.base import ContentType
from app.services.compliance.validator import CROAComplianceValidator


class TestPathRecommendationCompliance:
    """Verify PATH_RECOMMENDATION uses simulation_language + guarantee_language rules."""

    def setup_method(self):
        self.validator = CROAComplianceValidator()

    def test_hedging_language_passes(self):
        text = (
            "Paying down your Chase balance could improve your utilization ratio. "
            "This may result in an estimated score increase of 15-30 points over time."
        )
        result = self.validator.validate_text(text, ContentType.PATH_RECOMMENDATION)
        assert result.passed is True
        assert result.violations == []

    def test_guarantee_language_fails(self):
        text = "We guarantee your score will increase by 50 points."
        result = self.validator.validate_text(text, ContentType.PATH_RECOMMENDATION)
        assert result.passed is False
        assert len(result.violations) > 0
        assert any("guarantee" in v.lower() or "Guarantee" in v for v in result.violations)

    def test_credit_repair_language_fails(self):
        """Simulation language rules should catch prohibited terminology."""
        text = "Our credit repair service will fix your credit report quickly."
        result = self.validator.validate_text(text, ContentType.PATH_RECOMMENDATION)
        assert result.passed is False
        assert len(result.violations) > 0

    def test_empty_text_passes(self):
        result = self.validator.validate_text("", ContentType.PATH_RECOMMENDATION)
        assert result.passed is True

    def test_educational_language_passes(self):
        text = (
            "Based on your current profile, reducing credit utilization below 30% "
            "is generally associated with improved scores. Consider making a payment "
            "of approximately $500 to your highest-utilization account."
        )
        result = self.validator.validate_text(text, ContentType.PATH_RECOMMENDATION)
        assert result.passed is True

    def test_outcome_promise_fails(self):
        text = "Following this path will definitely raise your score to 750."
        result = self.validator.validate_text(text, ContentType.PATH_RECOMMENDATION)
        assert result.passed is False
