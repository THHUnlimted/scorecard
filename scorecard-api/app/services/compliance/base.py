"""ComplianceValidator abstract base class.

This ABC defines the interface for compliance validation of AI-generated
dispute letter drafts.  The concrete implementation lives in
app/services/compliance/validator.py (created in Step 2c).

No default implementation is provided here — only the interface.  Any code
that calls validate_draft() must use a concrete subclass.
"""

from abc import ABC, abstractmethod

from pydantic import BaseModel, Field

from app.schemas.ai import DisputeLetterDraft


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
