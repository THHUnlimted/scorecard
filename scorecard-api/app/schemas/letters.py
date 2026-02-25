"""Pydantic schemas for letter API endpoints."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.ai import DisputeLetterDraft, DisputeLetterRequest
from app.services.compliance.base import ComplianceResult


class ComplianceValidationRequest(BaseModel):
    """Request body for POST /letters/validate."""

    draft: DisputeLetterDraft
    correlation_id: str = Field(..., description="Request correlation ID")


class ComplianceValidationResponse(BaseModel):
    """Response for compliance validation — includes updated draft and result."""

    draft: DisputeLetterDraft
    compliance_result: ComplianceResult
    correlation_id: str


class LetterRenderRequest(BaseModel):
    """Request body for POST /letters/render."""

    instance_id: uuid.UUID = Field(..., description="Dispute instance this letter belongs to")
    draft: DisputeLetterDraft
    request_context: DisputeLetterRequest
    correlation_id: str = Field(..., description="Request correlation ID")


class LetterRenderResponse(BaseModel):
    """Response after rendering a letter to DOCX."""

    letter_id: uuid.UUID
    version: int
    letter_type: str
    status: str
    docx_path: str
    pdf_path: str | None = None
    correlation_id: str


class LetterExportPdfRequest(BaseModel):
    """Request body for POST /letters/{letter_id}/export-pdf."""

    correlation_id: str = Field(..., description="Request correlation ID")


class LetterExportPdfResponse(BaseModel):
    """Response after PDF export."""

    letter_id: uuid.UUID
    pdf_path: str
    correlation_id: str


class LetterDetailResponse(BaseModel):
    """Single letter detail — content only included if compliance passed."""

    letter_id: uuid.UUID
    instance_id: uuid.UUID
    letter_type: str
    version: int
    status: str
    content: dict | None = None
    docx_path: str | None = None
    pdf_path: str | None = None
    created_at: datetime
    correlation_id: str


class LetterVersionListResponse(BaseModel):
    """List of letter versions for a dispute instance."""

    instance_id: uuid.UUID
    letters: list[LetterDetailResponse]
    correlation_id: str
