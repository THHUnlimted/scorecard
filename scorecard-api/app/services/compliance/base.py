"""ComplianceValidator abstract base class.

This ABC defines the interface for compliance validation of AI-generated
dispute letter drafts and free-text simulation output.  The concrete
implementation lives in app/services/compliance/validator.py.

No default implementation is provided here — only the interface.  Any code
that calls validate_draft() or validate_text() must use a concrete subclass.
"""

import enum
from abc import ABC, abstractmethod

from pydantic import BaseModel, Field

from app.schemas.ai import DisputeLetterDraft


class ContentType(str, enum.Enum):
    """Type of content being validated — determines which rule set applies."""

    DISPUTE_LETTER = "dispute_letter"
    SIMULATION_LANGUAGE = "simulation_language"
    PATH_RECOMMENDATION = "path_recommendation"
    DIAGNOSTIC_LANGUAGE = "diagnostic_language"


class ComplianceResult(BaseModel):
    """Result of compliance validation on a dispute letter draft.

    passed=True means the draft contains no prohibited language, no
    guarantee claims, and no prohibited actions per COMPLIANCE.md.
    When passed=False, violations lists every specific issue found.
    """

    passed: bool = Field(
        ..., description="Whether the draft passed all compliance checks"
    )
    violations: list[str] = Field(
        default_factory=list,
        description="List of specific compliance violations found",
    )


class ComplianceValidator(ABC):
    """Abstract base class for compliance validation.

    Every AI-generated draft must pass through a concrete ComplianceValidator
    before it can be shown to a user, stored, or exported.  The validator
    checks for prohibited phrases, guarantee language, and prohibited actions
    per COMPLIANCE.md.

    This is an abstract class — do not instantiate directly.  Step 2c
    provides the concrete implementation.
    """

    @abstractmethod
    def validate_draft(self, draft: DisputeLetterDraft) -> ComplianceResult:
        """Validate a dispute letter draft against compliance rules.

        Args:
            draft: The AI-generated letter draft to validate.

        Returns:
            ComplianceResult with passed=True if compliant, or passed=False
            with a list of specific violations.
        """
        ...

    @abstractmethod
    def validate_text(self, text: str, content_type: ContentType) -> ComplianceResult:
        """Validate free-form text against compliance rules.

        Args:
            text: The text to validate.
            content_type: Determines which rule set to apply.

        Returns:
            ComplianceResult with passed=True if compliant, or passed=False
            with a list of specific violations.
        """
        ...
