"""Credit report upload and import endpoints — /api/v1/reports.

POST /upload — upload a PDF credit report for parsing
GET — list import history
GET /{import_id} — get import detail
"""

import logging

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
MAX_FILE_SIZE = settings.max_upload_size_mb * 1024 * 1024  # Convert MB to bytes


def _import_to_response(imp: CreditReportImport) -> ReportImportResponse:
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

    # Read file content
    file_bytes = await file.read()

    # Validate file size
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail={
                "error_code": "FILE_TOO_LARGE",
                "message": f"File exceeds maximum size of {settings.max_upload_size_mb}MB.",
            },
        )

    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "EMPTY_FILE",
                "message": "The uploaded file is empty.",
            },
        )

    # Run import pipeline
    service = ReportImportService()
    import_record = service.import_report(
        user_id=user_id,
        file_bytes=file_bytes,
        file_name=file.filename or "credit_report.pdf",
        db=db,
    )

    return _import_to_response(import_record)


@router.get("", response_model=ReportImportListResponse)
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

    return ReportImportListResponse(
        imports=[_import_to_response(i) for i in imports],
        total=total,
    )


@router.get("/{import_id}", response_model=ReportImportResponse)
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

    return _import_to_response(import_record)
