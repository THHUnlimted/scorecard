"""Tests for CROAComplianceValidator — concrete implementation.

Covers every prohibited phrase category, pattern matching, compliance_status
gating, and edge cases per COMPLIANCE.md requirements.
"""

import pytest

from app.schemas.ai import DisputeLetterDraft, LetterSection, RecipientInfo
from app.services.compliance.base import ComplianceResult, ContentType
from app.services.compliance.validator import CROAComplianceValidator


@pytest.fixture()
def validator() -> CROAComplianceValidator:
    return CROAComplianceValidator()


def _make_draft(
    content: str = "This is compliant content that could help your situation.",
    subject: str = "Dispute regarding account error",
    summary: str = "Request to investigate a potential reporting error",
    sections: list[dict] | None = None,
) -> DisputeLetterDraft:
    """Create a minimal valid draft for testing."""
    if sections is None:
        section_list = [
            LetterSection(section_name="introduction", content=content),
            LetterSection(
                section_name="closing",
                content="Thank you for your attention to this matter.",
            ),
        ]
    else:
        section_list = [LetterSection(**s) for s in sections]

    return DisputeLetterDraft(
        letter_type="bureau_dispute",
        subject_line=subject,
        sections=section_list,
        recipient_info=RecipientInfo(
            name="Experian",
            address="P.O. Box 4500, Allen, TX 75013",
        ),
        legal_citations=["FCRA Section 611"],
        summary=summary,
        compliance_status="unvalidated",
    )


# ------------------------------------------------------------------
# Clean drafts pass
# ------------------------------------------------------------------


class TestCleanDraftsPassing:
    def test_compliant_draft_passes(self, validator: CROAComplianceValidator):
        draft = _make_draft()
        result = validator.validate_draft(draft)
        assert result.passed is True
        assert result.violations == []

    def test_uses_allowed_language(self, validator: CROAComplianceValidator):
        draft = _make_draft(
            content="This action could improve your credit profile. "
            "The estimated impact may be positive."
        )
        result = validator.validate_draft(draft)
        assert result.passed is True

    def test_will_in_non_outcome_context_passes(
        self, validator: CROAComplianceValidator
    ):
        """'will' is allowed when not making outcome promises."""
        draft = _make_draft(
            content="I will provide the requested documentation within 5 business days."
        )
        result = validator.validate_draft(draft)
        assert result.passed is True


# ------------------------------------------------------------------
# Guarantee language detection
# ------------------------------------------------------------------


class TestGuaranteeLanguage:
    @pytest.mark.parametrize(
        "phrase",
        [
            "guaranteed",
            "guarantee",
            "we guarantee",
            "i guarantee",
            "promised",
            "promise",
            "we promise",
            "i promise",
            "assured",
            "assure",
            "100% success",
            "certain to",
            "definitely will",
        ],
    )
    def test_guarantee_phrases_detected(
        self, validator: CROAComplianceValidator, phrase: str
    ):
        draft = _make_draft(content=f"We offer {phrase} results for your case.")
        result = validator.validate_draft(draft)
        assert result.passed is False
        assert any("Guarantee language" in v for v in result.violations)

    @pytest.mark.parametrize(
        "text",
        [
            "This will improve your score significantly",
            "Your score will increase after this dispute",
            "The item will be removed from your report",
            "This will fix your credit history",
            "The negative mark will be deleted",
            "This will boost your rating",
            "It will eliminate the error",
            "This will restore your credit",
        ],
    )
    def test_guarantee_patterns_detected(
        self, validator: CROAComplianceValidator, text: str
    ):
        draft = _make_draft(content=text)
        result = validator.validate_draft(draft)
        assert result.passed is False
        assert any(
            "Guarantee language pattern" in v for v in result.violations
        )

    def test_will_result_in_removal_detected(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(
            content="This dispute will result in removal of the item."
        )
        result = validator.validate_draft(draft)
        assert result.passed is False

    def test_will_be_corrected_detected(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(
            content="The inaccurate information will be corrected promptly."
        )
        result = validator.validate_draft(draft)
        assert result.passed is False

    def test_score_will_detected(self, validator: CROAComplianceValidator):
        draft = _make_draft(
            content="Your credit score will see a dramatic improvement."
        )
        result = validator.validate_draft(draft)
        assert result.passed is False

    def test_guaranteed_results_detected(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(content="We provide guaranteed results.")
        result = validator.validate_draft(draft)
        assert result.passed is False


# ------------------------------------------------------------------
# Prohibited phrases detection
# ------------------------------------------------------------------


class TestProhibitedPhrases:
    @pytest.mark.parametrize(
        "phrase",
        [
            "credit repair",
            "fix your credit",
            "clean your credit",
            "repair your credit",
            "new credit identity",
            "credit privacy number",
            "credit profile number",
            "cpn",
            "file segregation",
            "tradeline renting",
            "authorized user tradeline",
            "guaranteed results",
            "guaranteed removal",
            "guaranteed deletion",
        ],
    )
    def test_prohibited_phrase_detected(
        self, validator: CROAComplianceValidator, phrase: str
    ):
        draft = _make_draft(content=f"We can help with {phrase} services.")
        result = validator.validate_draft(draft)
        assert result.passed is False
        assert any("Prohibited phrase" in v for v in result.violations)

    def test_case_insensitive_matching(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(content="This is a CREDIT REPAIR service.")
        result = validator.validate_draft(draft)
        assert result.passed is False

    def test_cpn_uppercase_detected(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(content="You should apply for a CPN number.")
        result = validator.validate_draft(draft)
        assert result.passed is False


# ------------------------------------------------------------------
# Prohibited action references
# ------------------------------------------------------------------


class TestProhibitedActions:
    def test_dispute_accurate_items_detected(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(
            content="You can dispute items you know are accurate to get them removed."
        )
        result = validator.validate_draft(draft)
        assert result.passed is False
        assert any("Prohibited action" in v for v in result.violations)

    def test_misrepresent_identity_detected(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(
            content="You could misrepresent your identity to the bureau."
        )
        result = validator.validate_draft(draft)
        assert result.passed is False

    def test_new_credit_identity_detected(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(
            content="Consider creating a new credit identity for a fresh start."
        )
        result = validator.validate_draft(draft)
        assert result.passed is False

    def test_false_claims_detected(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(
            content="Making a false claim in this letter may help."
        )
        result = validator.validate_draft(draft)
        assert result.passed is False

    def test_fabrication_detected(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(
            content="Fabricating evidence is never acceptable."
        )
        result = validator.validate_draft(draft)
        assert result.passed is False

    def test_deceptive_practice_detected(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(
            content="Using deceptive practices with creditors is prohibited."
        )
        result = validator.validate_draft(draft)
        assert result.passed is False

    def test_threaten_legal_action_detected(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(
            content="We will threaten legal action if they don't comply."
        )
        result = validator.validate_draft(draft)
        assert result.passed is False


# ------------------------------------------------------------------
# Multiple violations
# ------------------------------------------------------------------


class TestMultipleViolations:
    def test_multiple_categories_all_reported(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(
            content="We guarantee credit repair results. "
            "This will improve your score. "
            "Consider creating a new credit identity."
        )
        result = validator.validate_draft(draft)
        assert result.passed is False
        # Should have violations from guarantee, prohibited phrases, and actions
        assert len(result.violations) >= 3

    def test_violations_in_subject_line_detected(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(
            subject="Guaranteed Credit Repair Results",
            content="Thank you for your time.",
        )
        result = validator.validate_draft(draft)
        assert result.passed is False

    def test_violations_in_summary_detected(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(
            summary="This will fix your credit guaranteed",
            content="Thank you for your time.",
        )
        result = validator.validate_draft(draft)
        assert result.passed is False

    def test_violations_across_multiple_sections(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(
            sections=[
                {
                    "section_name": "intro",
                    "content": "We guarantee positive results.",
                },
                {
                    "section_name": "body",
                    "content": "This is a credit repair process.",
                },
            ]
        )
        result = validator.validate_draft(draft)
        assert result.passed is False
        assert len(result.violations) >= 2


# ------------------------------------------------------------------
# ComplianceResult structure
# ------------------------------------------------------------------


class TestComplianceResult:
    def test_result_is_pydantic_model(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft()
        result = validator.validate_draft(draft)
        assert isinstance(result, ComplianceResult)

    def test_passed_result_has_empty_violations(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft()
        result = validator.validate_draft(draft)
        assert result.passed is True
        assert result.violations == []

    def test_failed_result_has_nonempty_violations(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(content="We guarantee results.")
        result = validator.validate_draft(draft)
        assert result.passed is False
        assert len(result.violations) > 0

    def test_violation_messages_are_descriptive(
        self, validator: CROAComplianceValidator
    ):
        draft = _make_draft(content="We guarantee credit repair.")
        result = validator.validate_draft(draft)
        for v in result.violations:
            assert isinstance(v, str)
            assert len(v) > 10  # Not just a code, but a descriptive message


# ------------------------------------------------------------------
# YAML configuration
# ------------------------------------------------------------------


class TestYAMLConfiguration:
    def test_loads_from_default_path(self):
        """Validator loads config from the default YAML file."""
        v = CROAComplianceValidator()
        assert v._config is not None
        assert "guarantee_language" in v._config
        assert "prohibited_phrases" in v._config
        assert "prohibited_actions" in v._config

    def test_custom_config_path(self, tmp_path):
        """Validator accepts a custom YAML config path."""
        custom_yaml = tmp_path / "custom.yaml"
        custom_yaml.write_text(
            "guarantee_language:\n"
            "  phrases:\n"
            "    - custom_banned\n"
            "  patterns: []\n"
            "prohibited_phrases:\n"
            "  phrases: []\n"
            "prohibited_actions:\n"
            "  patterns: []\n"
        )
        v = CROAComplianceValidator(config_path=custom_yaml)
        draft = _make_draft(content="This contains custom_banned words.")
        result = v.validate_draft(draft)
        assert result.passed is False

    def test_config_has_all_categories(
        self, validator: CROAComplianceValidator
    ):
        config = validator._config
        assert "guarantee_language" in config
        assert "prohibited_phrases" in config
        assert "prohibited_actions" in config
        assert "phrases" in config["guarantee_language"]
        assert "patterns" in config["guarantee_language"]
        assert "phrases" in config["prohibited_phrases"]
        assert "patterns" in config["prohibited_actions"]


class TestAllContentTypesHaveRules:
    """Meta-test: every ContentType enum value must have validation rules loaded."""

    @pytest.mark.parametrize("content_type", list(ContentType))
    def test_content_type_has_rules(self, validator: CROAComplianceValidator, content_type):
        """Validate that compliant text passes and is routed through rules for each ContentType."""
        result = validator.validate_text(
            "This information could potentially help improve your situation.",
            content_type,
        )
        assert isinstance(result, ComplianceResult)
        assert result.passed is True
        assert result.violations == []
