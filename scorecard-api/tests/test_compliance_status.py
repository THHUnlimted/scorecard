"""Tests for compliance_status field and ComplianceValidator ABC.

Validates:
1. DisputeLetterDraft.compliance_status defaults to "unvalidated"
2. ComplianceValidator cannot be instantiated (abstract)
3. ComplianceResult schema works correctly
"""

import pytest

from app.schemas.ai import DisputeLetterDraft, LetterSection, RecipientInfo
from app.services.compliance.base import ComplianceResult, ComplianceValidator


def _make_draft(**overrides) -> DisputeLetterDraft:
    """Create a minimal valid DisputeLetterDraft with optional overrides."""
    defaults = {
        "letter_type": "bureau_dispute",
        "subject_line": "Test Subject",
        "sections": [
            LetterSection(section_name="intro", content="Introduction text"),
            LetterSection(section_name="body", content="Body text"),
        ],
        "recipient_info": RecipientInfo(name="Test Bureau"),
        "summary": "Test dispute summary",
    }
    defaults.update(overrides)
    return DisputeLetterDraft(**defaults)


class TestComplianceStatusDefault:
    def test_defaults_to_unvalidated(self):
        """compliance_status must default to 'unvalidated' when not specified."""
        draft = _make_draft()
        assert draft.compliance_status == "unvalidated"

    def test_preserves_explicit_value(self):
        """compliance_status can be set explicitly (for Step 2c to use)."""
        draft = _make_draft(compliance_status="failed")
        assert draft.compliance_status == "failed"

    def test_unvalidated_on_all_letter_types(self):
        """Every letter type produces 'unvalidated' by default."""
        for lt in [
            "bureau_dispute",
            "goodwill_adjustment",
            "cfpb_complaint",
            "adverse_action_response",
            "pay_for_delete",
        ]:
            draft = _make_draft(letter_type=lt)
            assert draft.compliance_status == "unvalidated", (
                f"Letter type '{lt}' did not default to 'unvalidated'"
            )


class TestComplianceValidatorABC:
    def test_cannot_instantiate(self):
        """ComplianceValidator is abstract and must not be instantiated."""
        with pytest.raises(TypeError):
            ComplianceValidator()

    def test_subclass_must_implement_validate_draft(self):
        """A subclass that doesn't implement validate_draft cannot be instantiated."""

        class IncompleteValidator(ComplianceValidator):
            pass

        with pytest.raises(TypeError):
            IncompleteValidator()


class TestComplianceResult:
    def test_passed_result(self):
        result = ComplianceResult(passed=True)
        assert result.passed is True
        assert result.violations == []

    def test_failed_result_with_violations(self):
        violations = [
            "Contains prohibited phrase: 'guaranteed results'",
            "Contains prohibited action: file dispute for accurate item",
        ]
        result = ComplianceResult(passed=False, violations=violations)
        assert result.passed is False
        assert len(result.violations) == 2

    def test_requires_passed_field(self):
        """passed is required, not optional."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            ComplianceResult()
