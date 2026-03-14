"""Tests for credit report import endpoints — /api/v1/reports.

Tests cover upload validation, auth requirements, and list/detail endpoints.
All tests use mocked pdfplumber (no real PDFs in the repo).
"""

from io import BytesIO
from unittest.mock import MagicMock, patch

import pytest

from tests.conftest import auth_headers_for


USER_A = "user_report_a"
USER_B = "user_report_b"


FAKE_EQUIFAX_TEXT = """
Equifax Credit Report
Report generated on 01/15/2026

Credit Accounts

CAPITAL ONE BANK (USA), N.A.
P.O. Box 30285, Salt Lake City UT 84130-0285 | (800) 955-7070        Date Reported: 01/15/2026 | Balance: $2,150
Account Number: *4311 | Owner: Individual                            Credit Limit: $5,000 | High Credit: $5,000
Loan/Account Type: Revolving | Status: Current
Date Opened: 03/15/2020 Date of 1st Delinquency: -
Scheduled Payment Amount: $50 | Terms Frequency: Monthly

Payment History
Year Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec
2025  OK  OK  OK  OK  OK  OK  OK  OK  OK  OK  OK  OK

Inquiries
Equifax Credit Score: 720
"""


def _mock_pdfplumber_open(text):
    """Return a mock pdfplumber context manager that yields pages with given text."""
    mock_page = MagicMock()
    mock_page.extract_text.return_value = text

    mock_pdf = MagicMock()
    mock_pdf.pages = [mock_page]
    mock_pdf.__enter__ = MagicMock(return_value=mock_pdf)
    mock_pdf.__exit__ = MagicMock(return_value=False)
    return mock_pdf


class TestUploadEndpoint:
    """POST /api/v1/reports/upload"""

    def test_upload_requires_auth(self, client):
        response = client.post(
            "/api/v1/reports/upload",
            files={"file": ("report.pdf", b"fake", "application/pdf")},
        )
        assert response.status_code == 401

    def test_rejects_non_pdf(self, client):
        response = client.post(
            "/api/v1/reports/upload",
            headers=auth_headers_for(USER_A),
            files={"file": ("report.txt", b"text content", "text/plain")},
        )
        assert response.status_code == 422

    def test_rejects_non_pdf_bytes_with_pdf_content_type(self, client):
        """H2: magic-byte validation catches non-PDF content even with correct MIME type."""
        response = client.post(
            "/api/v1/reports/upload",
            headers=auth_headers_for(USER_A),
            files={"file": ("report.pdf", b"not a pdf", "application/pdf")},
        )
        assert response.status_code == 422
        assert "INVALID_FILE_TYPE" in response.text

    def test_rejects_empty_file(self, client):
        response = client.post(
            "/api/v1/reports/upload",
            headers=auth_headers_for(USER_A),
            files={"file": ("report.pdf", b"", "application/pdf")},
        )
        assert response.status_code == 422

    def test_successful_upload(self, client):
        with patch("app.routers.report_import.ReportImportService") as MockService:
            mock_instance = MagicMock()
            mock_result = MagicMock()
            mock_result.id = "import-123"
            mock_result.bureau = "equifax"
            mock_result.status = "completed"
            mock_result.accounts_found = 1
            mock_result.accounts_created = 1
            mock_result.accounts_updated = 0
            mock_result.scores_found = 1
            mock_result.scores_created = 1
            mock_result.error_message = None
            mock_result.parse_warnings = []
            mock_result.created_at = "2026-01-15T00:00:00"
            mock_result.file_name = "report.pdf"
            mock_result.import_summary = {"bureau": "equifax"}
            MockService.return_value = mock_instance
            mock_instance.import_report.return_value = mock_result

            response = client.post(
                "/api/v1/reports/upload",
                headers=auth_headers_for(USER_A),
                files={"file": ("report.pdf", b"%PDF-fake pdf content", "application/pdf")},
            )

        assert response.status_code == 201
        data = response.json()
        assert data["id"] == "import-123"
        assert data["bureau"] == "equifax"
        assert data["status"] == "completed"
        assert data["accounts_created"] == 1
        assert data["scores_created"] == 1


    def test_chunked_read_rejects_oversized(self, client):
        """M2: oversized files are rejected during chunked read, not after full read."""
        # Create content just over 1 byte more than the limit to trigger 413
        from app.config import settings
        max_size = settings.max_upload_size_mb * 1024 * 1024
        # Use magic bytes + padding that exceeds the limit
        oversized = b"%PDF-" + b"x" * max_size

        response = client.post(
            "/api/v1/reports/upload",
            headers=auth_headers_for(USER_A),
            files={"file": ("report.pdf", oversized, "application/pdf")},
        )
        assert response.status_code == 413
        assert "FILE_TOO_LARGE" in response.text


class TestListEndpoint:
    """GET /api/v1/reports"""

    def test_list_requires_auth(self, client):
        response = client.get("/api/v1/reports")
        assert response.status_code == 401

    def test_list_empty(self, client):
        response = client.get(
            "/api/v1/reports",
            headers=auth_headers_for(USER_A),
        )
        assert response.status_code == 200
        data = response.json()
        assert data["imports"] == []
        assert data["total"] == 0

    def test_list_pagination_params(self, client):
        response = client.get(
            "/api/v1/reports?limit=5&offset=0",
            headers=auth_headers_for(USER_A),
        )
        assert response.status_code == 200


class TestDetailEndpoint:
    """GET /api/v1/reports/{import_id}"""

    def test_detail_requires_auth(self, client):
        response = client.get("/api/v1/reports/nonexistent-id")
        assert response.status_code == 401

    def test_detail_not_found(self, client):
        response = client.get(
            "/api/v1/reports/nonexistent-id",
            headers=auth_headers_for(USER_A),
        )
        assert response.status_code == 404
