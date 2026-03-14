"""Credit report upload and import endpoints — /api/v1/reports.

POST /upload — upload a PDF credit report for parsing
GET — list import history
GET /{import_id} — get import detail
"""

import logging
import os

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.dependencies import get_authed_db
from app.middleware.auth import get_current_user_id
from app.middleware.rate_limit import limiter
from app.models.report_import import CreditReportImport
from app.schemas.report_import import ReportImportListResponse, ReportImportResponse
from app.services.report_parser.import_service import ReportImportService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])

UPLOAD_LIMIT = "5/minute"
READ_LIMIT = "30/minute"
MAX_FILE_SIZE = settings.max_upload_size_mb * 1024 * 1024  # Convert MB to bytes


def _correlation_id(request: Request) -> str:
    return getattr(request.state, "correlation_id", "unknown")


def _import_to_response(
    imp: CreditReportImport, correlation_id: str | None = None
) -> ReportImportResponse:
    return ReportImportResponse(
        id=imp.id,
        bureau=imp.bureau,
        status=imp.status,
        accounts_found=imp.accounts_found,
        accounts_created=imp.accounts_created,
        accounts_updated=imp.accounts_updated,
        scores_found=imp.scores_found,
        scores_created=imp.scores_created,
        error_message=imp.error_message,
        parse_warnings=imp.parse_warnings or [],
        created_at=imp.created_at,
        correlation_id=correlation_id,
        file_name=imp.file_name,
        import_summary=imp.import_summary,
    )


@router.post("/upload", response_model=ReportImportResponse, status_code=201)
@limiter.limit(UPLOAD_LIMIT)
async def upload_credit_report(
    request: Request,
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> ReportImportResponse:
    """Upload a credit report PDF for parsing and import.

    Accepts single-bureau PDF reports from Equifax, TransUnion, or Experian.
    Parsed accounts and scores are imported into the user's profile and
    trigger diagnostic recalculation.
    """
    # Validate content type
    if file.content_type not in ("application/pdf", "application/x-pdf"):
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_FILE_TYPE",
                "message": "Only PDF files are accepted. Please upload a .pdf credit report.",
            },
        )

    # Read file in chunks — abort early if oversized
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(8192)
        if not chunk:
            break
        total += len(chunk)
        if total > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail={
                    "error_code": "FILE_TOO_LARGE",
                    "message": f"File exceeds maximum size of {settings.max_upload_size_mb}MB.",
                },
            )
        chunks.append(chunk)
    file_bytes = b"".join(chunks)

    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "EMPTY_FILE",
                "message": "The uploaded file is empty.",
            },
        )

    # Validate magic bytes — authoritative PDF check
    if not file_bytes[:5] == b"%PDF-":
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_FILE_TYPE",
                "message": "Only PDF files are accepted. Please upload a .pdf credit report.",
            },
        )

    # Run import pipeline
    service = ReportImportService()
    import_record = service.import_report(
        user_id=user_id,
        file_bytes=file_bytes,
        file_name=os.path.basename(file.filename or "credit_report.pdf")[:255],
        db=db,
    )

    return _import_to_response(import_record, correlation_id=_correlation_id(request))


@router.get("", response_model=ReportImportListResponse)
@limiter.limit(READ_LIMIT)
def list_report_imports(
    request: Request,
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> ReportImportListResponse:
    """List the authenticated user's report import history."""
    query = (
        db.query(CreditReportImport)
        .filter(CreditReportImport.user_id == user_id)
        .order_by(CreditReportImport.created_at.desc())
    )

    total = query.count()
    imports = query.offset(offset).limit(limit).all()

    cid = _correlation_id(request)
    return ReportImportListResponse(
        imports=[_import_to_response(i, correlation_id=cid) for i in imports],
        total=total,
    )


@router.get("/{import_id}", response_model=ReportImportResponse)
@limiter.limit(READ_LIMIT)
def get_report_import(
    import_id: str,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_authed_db),
) -> ReportImportResponse:
    """Get details of a specific report import."""
    import_record = (
        db.query(CreditReportImport)
        .filter(
            CreditReportImport.id == import_id,
            CreditReportImport.user_id == user_id,
        )
        .first()
    )
    if import_record is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "IMPORT_NOT_FOUND",
                "message": f"Report import {import_id} not found",
            },
        )

    return _import_to_response(import_record, correlation_id=_correlation_id(request))
