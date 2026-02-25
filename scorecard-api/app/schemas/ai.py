"""Pydantic v2 schemas for AI-driven dispute letter generation.

All AI inputs and outputs pass through these schemas.  No AI output is
persisted or returned to clients until it passes validation here.
"""

from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field

from app.models.letter import LetterType


class EvidenceMetadata(BaseModel):
    """Metadata about a piece of user-uploaded evidence.

    The AI receives only this metadata — never the raw file content.
    """

    evidence_type: str = Field(
        ..., description="Type of evidence (e.g. bank_statement, payment_confirmation, id_document)"
    )
    date: str | None = Field(
        None, description="Date associated with the evidence (ISO 8601)"
    )
    description: str = Field(
        ..., description="Brief description of what this evidence shows"
    )


class DisputeLetterRequest(BaseModel):
    """Structured input for dispute letter generation.

    Contains all context the AI needs to draft a letter, excluding raw
    evidence files.
    """

    letter_type: LetterType
    bureau: str = Field(
        ..., description="Target bureau or entity: experian, equifax, transunion, creditor, cfpb"
    )
    creditor_name: str = Field(..., description="Name of the creditor or data furnisher")
    account_number_last4: str | None = Field(
        None, description="Last 4 digits of the account number (never full number)"
    )
    error_type: str = Field(..., description="Category of error being disputed")
    error_description: str = Field(
        ..., description="Detailed description of the error or issue"
    )
    evidence_metadata: list[EvidenceMetadata] = Field(
        default_factory=list,
        description="Metadata about attached evidence documents",
    )
    user_name: str = Field(..., description="Full name of the user filing the dispute")
    user_address: str | None = Field(None, description="User's mailing address")
    additional_context: str | None = Field(
        None, description="Any additional context for the AI to consider"
    )
    correlation_id: str = Field(..., description="Request correlation ID for tracing")


class LetterSection(BaseModel):
    """A single named section within a dispute letter draft."""

    section_name: str = Field(
        ..., min_length=1, description="Name of the section (e.g. 'introduction', 'account_details', 'legal_basis')"
    )
    content: str = Field(..., min_length=1, description="The text content of this section")


class RecipientInfo(BaseModel):
    """Recipient details for the dispute letter."""

    name: str = Field(..., description="Recipient organization name")
    department: str | None = Field(None, description="Specific department if applicable")
    address: str | None = Field(None, description="Mailing address of the recipient")


class DisputeLetterDraft(BaseModel):
    """Validated structured output from the AI for a dispute letter.

    Every field must pass Pydantic validation before the draft is stored
    or displayed to the user.  Sections are ordered and named so the
    frontend can render them in the app's design language.
    """

    letter_type: str = Field(..., description="The type of dispute letter")
    subject_line: str = Field(..., description="Subject line for the letter")
    sections: list[LetterSection] = Field(
        ...,
        min_length=2,
        description="Ordered sections of the letter body",
    )
    recipient_info: RecipientInfo = Field(
        ..., description="Who the letter is addressed to"
    )
    legal_citations: list[str] = Field(
        default_factory=list,
        description="Legal statutes or regulations cited in the letter",
    )
    summary: str = Field(
        ..., description="One-sentence summary of the dispute purpose"
    )
    compliance_status: str = Field(
        default="unvalidated",
        description=(
            "Compliance validation status. Defaults to 'unvalidated'. "
            "Only the concrete ComplianceValidator (Step 2c) may set this "
            "to 'passed'. No code path in Steps 2a/2b/2-patch sets it "
            "to 'passed'."
        ),
    )


class AIUsageLog(BaseModel):
    """Token usage and cost metadata for a single AI request."""

    model: str
    input_tokens: int
    output_tokens: int
    letter_type: str
    correlation_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    cost_estimate_usd: float | None = Field(
        None, description="Estimated cost in USD based on token pricing"
    )


class AIErrorResponse(BaseModel):
    """Structured error returned when AI generation fails after retries."""

    error_code: str
    message: str
    correlation_id: str
    letter_type: str
    retries_attempted: int
