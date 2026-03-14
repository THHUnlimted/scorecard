"""Pydantic schemas for credit report import endpoints."""

from datetime import datetime

from pydantic import BaseModel


class ReportImportResponse(BaseModel):
    """Response for a single report import."""

    id: str
    bureau: str | None = None
    status: str
    accounts_found: int = 0
    accounts_created: int = 0
    accounts_updated: int = 0
    scores_found: int = 0
    scores_created: int = 0
    error_message: str | None = None
    parse_warnings: list[str] = []
    created_at: datetime
    correlation_id: str | None = None
    file_name: str | None = None
    import_summary: dict | None = None


class ReportImportListResponse(BaseModel):
    """Response for GET /api/v1/reports."""

    imports: list[ReportImportResponse]
    total: int
