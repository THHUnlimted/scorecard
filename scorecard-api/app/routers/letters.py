"""Letter API endpoints — /api/v1/letters.

Provides endpoints for compliance validation, letter rendering (DOCX),
PDF export, and letter retrieval.

Every endpoint that returns letter content gates on compliance_status.
No letter content is returned unless compliance validation has passed.

All error paths use ``raise HTTPException(...)`` with structured dict
details — the global error handler in ``app/middleware/errors.py``
passes dict details through as the JSON response body.
"""

import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db, set_rls_user
from app.middleware.auth import get_current_user_id
from app.models.letter import LetterStatus
from app.schemas.letters import (
    ComplianceValidationRequest,
    ComplianceValidationResponse,
    LetterDetailResponse,
    LetterExportPdfRequest,
    LetterExportPdfResponse,
    LetterRenderRequest,
    LetterRenderResponse,
    LetterVersionListResponse,
)
from app.services.letter_service import ComplianceGateError, LetterService
from app.services.pdf_service import GotenbergError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["letters"])


def _get_letter_service() -> LetterService:
    """Build LetterService from app settings."""
    return LetterService(
        storage_path=settings.letter_storage_path,
        gotenberg_url=settings.gotenberg_url,
    )


def _correlation_id(request: Request) -> str:
    return getattr(request.state, "correlation_id", "unknown")


# ------------------------------------------------------------------
# POST /letters/validate — Compliance validation
# ------------------------------------------------------------------


@router.post(
    "/letters/validate",
    response_model=ComplianceValidationResponse,
)
def validate_letter_draft(
    body: ComplianceValidationRequest,
    request: Request,
    service: LetterService = Depends(_get_letter_service),
) -> ComplianceValidationResponse:
    """Validate a dispute letter draft against compliance rules.

    Sets compliance_status to 'passed' or 'failed' on the returned draft.
    Does NOT store anything — this is a stateless validation check.
    JWT auth enforced by middleware.
    """
    cid = body.correlation_id or _correlation_id(request)
    updated_draft, result = service.validate_draft(body.draft)
    return ComplianceValidationResponse(
        draft=updated_draft,
        compliance_result=result,
        correlation_id=cid,
    )


# ------------------------------------------------------------------
# POST /letters/render — Render validated draft to DOCX + store
# ------------------------------------------------------------------


@router.post(
    "/letters/render",
    response_model=LetterRenderResponse,
    status_code=201,
)
def render_letter(
    body: LetterRenderRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    service: LetterService = Depends(_get_letter_service),
) -> LetterRenderResponse:
    """Render a compliance-validated draft into a DOCX artifact.

    Requires compliance_status == 'passed' on the draft.
    Creates an immutable letter version record with encrypted PII metadata.
    user_id comes from verified JWT.
    """
    cid = body.correlation_id or _correlation_id(request)

    set_rls_user(db, user_id)

    # Gate: compliance must pass
    if body.draft.compliance_status != "passed":
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "COMPLIANCE_NOT_PASSED",
                "message": "Draft must pass compliance validation before rendering",
            },
        )

    try:
        letter = service.render_letter(
            draft=body.draft,
            request=body.request_context,
            instance_id=body.instance_id,
            user_id=user_id,  # from verified JWT, not request body
            db=db,
        )

        return LetterRenderResponse(
            letter_id=letter.id,
            version=letter.version,
            letter_type=letter.letter_type.value
            if hasattr(letter.letter_type, "value")
            else letter.letter_type,
            status=letter.status.value
            if hasattr(letter.status, "value")
            else letter.status,
            docx_path=letter.docx_path or "",
            pdf_path=letter.pdf_path,
            correlation_id=cid,
        )

    except ComplianceGateError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "COMPLIANCE_GATE_BLOCKED",
                "message": exc.message,
            },
        )
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=500,
            detail={
                "error_code": "TEMPLATE_NOT_FOUND",
                "message": str(exc),
            },
        )


# ------------------------------------------------------------------
# POST /letters/{letter_id}/export-pdf — PDF conversion via Gotenberg
# ------------------------------------------------------------------


@router.post(
    "/letters/{letter_id}/export-pdf",
    response_model=LetterExportPdfResponse,
)
def export_letter_pdf(
    letter_id: uuid.UUID,
    body: LetterExportPdfRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    service: LetterService = Depends(_get_letter_service),
) -> LetterExportPdfResponse:
    """Convert a letter's DOCX artifact to PDF via Gotenberg.

    Requires compliance_status == 'passed' (letter must be COMPLIANCE_PASSED or EXPORTED).
    """
    cid = body.correlation_id or _correlation_id(request)

    set_rls_user(db, user_id)

    try:
        letter = service.export_pdf(letter_id=letter_id, db=db)
        return LetterExportPdfResponse(
            letter_id=letter.id,
            pdf_path=letter.pdf_path or "",
            correlation_id=cid,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "LETTER_NOT_FOUND",
                "message": str(exc),
            },
        )
    except ComplianceGateError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "COMPLIANCE_GATE_BLOCKED",
                "message": exc.message,
            },
        )
    except GotenbergError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "error_code": "PDF_CONVERSION_FAILED",
                "message": exc.message,
            },
        )


# ------------------------------------------------------------------
# GET /letters/{letter_id} — Retrieve letter detail
# ------------------------------------------------------------------


@router.get(
    "/letters/{letter_id}",
    response_model=LetterDetailResponse,
)
def get_letter(
    letter_id: uuid.UUID,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    service: LetterService = Depends(_get_letter_service),
) -> LetterDetailResponse:
    """Retrieve a letter by ID.

    Content is only included if compliance validation has passed.
    """
    cid = _correlation_id(request)

    set_rls_user(db, user_id)

    letter = service.get_letter(letter_id=letter_id, db=db)

    if letter is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "LETTER_NOT_FOUND",
                "message": f"Letter {letter_id} not found",
            },
        )

    # Compliance gate: only return content if compliance has passed
    compliance_passed = letter.status in (
        LetterStatus.COMPLIANCE_PASSED,
        LetterStatus.EXPORTED,
        LetterStatus.SENT,
    )

    return LetterDetailResponse(
        letter_id=letter.id,
        instance_id=letter.instance_id,
        letter_type=letter.letter_type.value
        if hasattr(letter.letter_type, "value")
        else letter.letter_type,
        version=letter.version,
        status=letter.status.value
        if hasattr(letter.status, "value")
        else letter.status,
        content=letter.content if compliance_passed else None,
        docx_path=letter.docx_path if compliance_passed else None,
        pdf_path=letter.pdf_path if compliance_passed else None,
        created_at=letter.created_at,
        correlation_id=cid,
    )


# ------------------------------------------------------------------
# GET /instances/{instance_id}/letters — Version history
# ------------------------------------------------------------------


@router.get(
    "/instances/{instance_id}/letters",
    response_model=LetterVersionListResponse,
)
def list_letter_versions(
    instance_id: uuid.UUID,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    service: LetterService = Depends(_get_letter_service),
) -> LetterVersionListResponse:
    """List all letter versions for a dispute instance."""
    cid = _correlation_id(request)

    set_rls_user(db, user_id)

    letters = service.list_versions(instance_id=instance_id, db=db)

    items = []
    for letter in letters:
        compliance_passed = letter.status in (
            LetterStatus.COMPLIANCE_PASSED,
            LetterStatus.EXPORTED,
            LetterStatus.SENT,
        )
        items.append(
            LetterDetailResponse(
                letter_id=letter.id,
                instance_id=letter.instance_id,
                letter_type=letter.letter_type.value
                if hasattr(letter.letter_type, "value")
                else letter.letter_type,
                version=letter.version,
                status=letter.status.value
                if hasattr(letter.status, "value")
                else letter.status,
                content=letter.content if compliance_passed else None,
                docx_path=letter.docx_path if compliance_passed else None,
                pdf_path=letter.pdf_path if compliance_passed else None,
                created_at=letter.created_at,
                correlation_id=cid,
            )
        )

    return LetterVersionListResponse(
        instance_id=instance_id,
        letters=items,
        correlation_id=cid,
    )


# ------------------------------------------------------------------
# GET /letters/{letter_id}/download/docx — Download DOCX file
# ------------------------------------------------------------------


@router.get("/letters/{letter_id}/download/docx")
def download_letter_docx(
    letter_id: uuid.UUID,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    service: LetterService = Depends(_get_letter_service),
):
    """Serve a letter's DOCX file with Content-Disposition: attachment.

    Verifies ownership and compliance_status before serving.
    Returns 404 if the file is not on disk.
    """
    set_rls_user(db, user_id)

    letter = service.get_letter(letter_id=letter_id, db=db)
    if letter is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "LETTER_NOT_FOUND",
                "message": f"Letter {letter_id} not found",
            },
        )

    if letter.user_id != user_id:
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "FORBIDDEN",
                "message": "You do not own this letter",
            },
        )

    if letter.status not in (
        LetterStatus.COMPLIANCE_PASSED,
        LetterStatus.EXPORTED,
        LetterStatus.SENT,
    ):
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "COMPLIANCE_NOT_PASSED",
                "message": "Letter has not passed compliance validation",
            },
        )

    if not letter.docx_path or not Path(letter.docx_path).is_file():
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "FILE_NOT_FOUND",
                "message": "DOCX file not found on disk",
            },
        )

    return FileResponse(
        path=letter.docx_path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=Path(letter.docx_path).name,
    )


# ------------------------------------------------------------------
# GET /letters/{letter_id}/download/pdf — Download PDF file
# ------------------------------------------------------------------


@router.get("/letters/{letter_id}/download/pdf")
def download_letter_pdf(
    letter_id: uuid.UUID,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    service: LetterService = Depends(_get_letter_service),
):
    """Serve a letter's PDF file with Content-Disposition: attachment.

    Verifies ownership and compliance_status before serving.
    Returns 404 if the file is not on disk.
    """
    set_rls_user(db, user_id)

    letter = service.get_letter(letter_id=letter_id, db=db)
    if letter is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "LETTER_NOT_FOUND",
                "message": f"Letter {letter_id} not found",
            },
        )

    if letter.user_id != user_id:
        raise HTTPException(
            status_code=403,
            detail={
                "error_code": "FORBIDDEN",
                "message": "You do not own this letter",
            },
        )

    if letter.status not in (
        LetterStatus.COMPLIANCE_PASSED,
        LetterStatus.EXPORTED,
        LetterStatus.SENT,
    ):
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "COMPLIANCE_NOT_PASSED",
                "message": "Letter has not passed compliance validation",
            },
        )

    if not letter.pdf_path or not Path(letter.pdf_path).is_file():
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "FILE_NOT_FOUND",
                "message": "PDF file not found on disk",
            },
        )

    return FileResponse(
        path=letter.pdf_path,
        media_type="application/pdf",
        filename=Path(letter.pdf_path).name,
    )
