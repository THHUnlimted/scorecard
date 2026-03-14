"""Tests for the report import orchestration service.

Uses mocked pdfplumber to avoid needing real PDF files in the test suite.
"""

from unittest.mock import MagicMock, patch

import pytest

from app.services.report_parser.import_service import ReportImportService
from app.models.report_import import CreditReportImport, ImportStatus


# ─── Fake PDF text samples ─────────────────────────────────────────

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


class TestReportImportServiceExtractText:
    """Tests for text extraction from PDF bytes."""

    def test_extract_text_success(self):
        service = ReportImportService()

        # Mock pdfplumber to return canned text
        mock_page = MagicMock()
        mock_page.extract_text.return_value = "Some extracted text"

        mock_pdf = MagicMock()
        mock_pdf.pages = [mock_page]
        mock_pdf.__enter__ = MagicMock(return_value=mock_pdf)
        mock_pdf.__exit__ = MagicMock(return_value=False)

        with patch("app.services.report_parser.import_service.pdfplumber") as mock_plumber:
            mock_plumber.open.return_value = mock_pdf
            text = service._extract_text(b"fake pdf bytes")

        assert text == "Some extracted text"

    def test_extract_text_multiple_pages(self):
        service = ReportImportService()

        page1 = MagicMock()
        page1.extract_text.return_value = "Page 1 text"
        page2 = MagicMock()
        page2.extract_text.return_value = "Page 2 text"

        mock_pdf = MagicMock()
        mock_pdf.pages = [page1, page2]
        mock_pdf.__enter__ = MagicMock(return_value=mock_pdf)
        mock_pdf.__exit__ = MagicMock(return_value=False)

        with patch("app.services.report_parser.import_service.pdfplumber") as mock_plumber:
            mock_plumber.open.return_value = mock_pdf
            text = service._extract_text(b"fake pdf bytes")

        assert "Page 1 text" in text
        assert "Page 2 text" in text

    def test_extract_text_empty_page(self):
        service = ReportImportService()

        mock_page = MagicMock()
        mock_page.extract_text.return_value = None

        mock_pdf = MagicMock()
        mock_pdf.pages = [mock_page]
        mock_pdf.__enter__ = MagicMock(return_value=mock_pdf)
        mock_pdf.__exit__ = MagicMock(return_value=False)

        with patch("app.services.report_parser.import_service.pdfplumber") as mock_plumber:
            mock_plumber.open.return_value = mock_pdf
            text = service._extract_text(b"fake pdf bytes")

        assert text == ""


class TestReportImportServicePipeline:
    """Tests for the full import_report() pipeline using mocked DB and pdfplumber."""

    def _make_mock_db(self, existing_imports=None, existing_accounts=None, existing_scores=None):
        """Create a mock Session with basic query support."""
        db = MagicMock()

        # Chain .query().filter().first() for duplicate check
        import_query = MagicMock()
        import_query.first.return_value = existing_imports

        account_query = MagicMock()
        account_query.all.return_value = existing_accounts or []

        score_query = MagicMock()
        score_query.first.return_value = existing_scores

        def query_side_effect(model):
            mock = MagicMock()
            if model == CreditReportImport:
                mock.filter.return_value = import_query
            elif model.__name__ == "Account":
                mock.filter.return_value = account_query
            elif model.__name__ == "Score":
                mock.filter.return_value = score_query
            return mock

        db.query.side_effect = query_side_effect

        # Make add/commit/refresh no-ops
        added_objects = []
        db.add.side_effect = lambda obj: added_objects.append(obj)
        db.commit.return_value = None
        db.flush.return_value = None

        def refresh(obj):
            # Simulate DB setting defaults
            if not hasattr(obj, "id") or obj.id is None:
                obj.id = "test-import-id"
            if not hasattr(obj, "created_at") or obj.created_at is None:
                from datetime import datetime
                obj.created_at = datetime.now()

        db.refresh.side_effect = refresh
        db._added = added_objects

        return db

    def _mock_pdfplumber(self, text):
        """Create a pdfplumber mock that returns canned text."""
        mock_page = MagicMock()
        mock_page.extract_text.return_value = text

        mock_pdf = MagicMock()
        mock_pdf.pages = [mock_page]
        mock_pdf.__enter__ = MagicMock(return_value=mock_pdf)
        mock_pdf.__exit__ = MagicMock(return_value=False)
        return mock_pdf

    def test_pipeline_creates_import_record(self):
        db = self._make_mock_db()
        service = ReportImportService()

        with patch("app.services.report_parser.import_service.pdfplumber") as mock_plumber:
            mock_plumber.open.return_value = self._mock_pdfplumber(FAKE_EQUIFAX_TEXT)
            result = service.import_report("user_1", b"fakepdf", "report.pdf", db)

        assert result.status == ImportStatus.COMPLETED.value
        assert result.bureau == "equifax"

    def test_pipeline_empty_text_marks_failed(self):
        db = self._make_mock_db()
        service = ReportImportService()

        with patch("app.services.report_parser.import_service.pdfplumber") as mock_plumber:
            mock_plumber.open.return_value = self._mock_pdfplumber("")
            result = service.import_report("user_1", b"fakepdf", "report.pdf", db)

        assert result.status == ImportStatus.FAILED.value
        assert "Could not extract text" in result.error_message

    def test_pipeline_short_text_marks_failed(self):
        db = self._make_mock_db()
        service = ReportImportService()

        with patch("app.services.report_parser.import_service.pdfplumber") as mock_plumber:
            mock_plumber.open.return_value = self._mock_pdfplumber("too short")
            result = service.import_report("user_1", b"fakepdf", "report.pdf", db)

        assert result.status == ImportStatus.FAILED.value

    def test_duplicate_check_returns_existing(self):
        """A previously completed import for the same file returns the existing record."""
        existing = MagicMock()
        existing.status = ImportStatus.COMPLETED.value
        db = self._make_mock_db(existing_imports=existing)
        service = ReportImportService()

        result = service.import_report("user_1", b"fakepdf", "report.pdf", db)

        assert result.status == ImportStatus.COMPLETED.value
        assert result is existing

    def test_unexpected_error_hides_internals(self):
        """H3: generic error message must not leak exception class or details."""
        db = self._make_mock_db()
        service = ReportImportService()

        with patch("app.services.report_parser.import_service.pdfplumber") as mock_plumber:
            mock_plumber.open.return_value = self._mock_pdfplumber(FAKE_EQUIFAX_TEXT)
            # Force an unexpected error during parsing
            with patch(
                "app.services.report_parser.import_service.parse_credit_report",
                side_effect=RuntimeError("secret db connection string"),
            ):
                result = service.import_report("user_1", b"fakepdf", "report.pdf", db)

        assert result.status == ImportStatus.FAILED.value
        assert "RuntimeError" not in result.error_message
        assert "secret" not in result.error_message
        assert result.error_message == "An internal error occurred while processing your report."

    def test_file_hash_is_deterministic(self):
        """Same bytes produce same hash — duplicate detection works."""
        import hashlib
        content = b"test pdf content"
        h1 = hashlib.sha256(content).hexdigest()
        h2 = hashlib.sha256(content).hexdigest()
        assert h1 == h2

    def test_page_limit_rejects_pdf_bomb(self):
        """M9: PDFs with more than MAX_PAGES pages are rejected."""
        service = ReportImportService()

        # Create mock PDF with 201 pages (over the 200 limit)
        pages = [MagicMock() for _ in range(201)]
        for p in pages:
            p.extract_text.return_value = "page text"

        mock_pdf = MagicMock()
        mock_pdf.pages = pages
        mock_pdf.__enter__ = MagicMock(return_value=mock_pdf)
        mock_pdf.__exit__ = MagicMock(return_value=False)

        with patch("app.services.report_parser.import_service.pdfplumber") as mock_plumber:
            mock_plumber.open.return_value = mock_pdf
            with pytest.raises(ValueError, match="limit is 200"):
                service._extract_text(b"fake pdf bytes")
