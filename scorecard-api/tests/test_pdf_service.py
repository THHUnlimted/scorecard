"""Tests for GotenbergPdfService — PDF conversion via Gotenberg.

Uses httpx mocking to avoid requiring a live Gotenberg instance.
"""

from pathlib import Path
from unittest.mock import patch

import httpx
import pytest

from app.services.pdf_service import GotenbergError, GotenbergPdfService


@pytest.fixture()
def pdf_service() -> GotenbergPdfService:
    return GotenbergPdfService(gotenberg_url="http://localhost:3001")


@pytest.fixture()
def sample_docx(tmp_path) -> Path:
    """Create a minimal DOCX-like file for testing."""
    docx = tmp_path / "test.docx"
    docx.write_bytes(b"PK\x03\x04fake-docx-content")
    return docx


class TestConvertDocxToPdf:
    def test_successful_conversion(
        self, pdf_service: GotenbergPdfService, sample_docx: Path, tmp_path
    ):
        pdf_path = str(tmp_path / "output.pdf")
        fake_pdf_content = b"%PDF-1.4 fake pdf content"

        mock_response = httpx.Response(
            status_code=200,
            content=fake_pdf_content,
        )

        with patch("app.services.pdf_service.httpx.post", return_value=mock_response):
            pdf_service.convert_docx_to_pdf(
                docx_path=str(sample_docx), pdf_path=pdf_path
            )

        assert Path(pdf_path).exists()
        assert Path(pdf_path).read_bytes() == fake_pdf_content

    def test_missing_docx_raises_file_not_found(
        self, pdf_service: GotenbergPdfService, tmp_path
    ):
        with pytest.raises(FileNotFoundError, match="DOCX file not found"):
            pdf_service.convert_docx_to_pdf(
                docx_path=str(tmp_path / "nonexistent.docx"),
                pdf_path=str(tmp_path / "output.pdf"),
            )

    def test_gotenberg_error_status(
        self, pdf_service: GotenbergPdfService, sample_docx: Path, tmp_path
    ):
        mock_response = httpx.Response(
            status_code=400,
            content=b"Bad Request: invalid file",
            text="Bad Request: invalid file",
        )

        with patch("app.services.pdf_service.httpx.post", return_value=mock_response):
            with pytest.raises(GotenbergError) as exc_info:
                pdf_service.convert_docx_to_pdf(
                    docx_path=str(sample_docx),
                    pdf_path=str(tmp_path / "output.pdf"),
                )
            assert exc_info.value.status_code == 400

    def test_gotenberg_timeout(
        self, pdf_service: GotenbergPdfService, sample_docx: Path, tmp_path
    ):
        with patch(
            "app.services.pdf_service.httpx.post",
            side_effect=httpx.TimeoutException("timed out"),
        ):
            with pytest.raises(GotenbergError, match="timed out"):
                pdf_service.convert_docx_to_pdf(
                    docx_path=str(sample_docx),
                    pdf_path=str(tmp_path / "output.pdf"),
                )

    def test_gotenberg_connection_error(
        self, pdf_service: GotenbergPdfService, sample_docx: Path, tmp_path
    ):
        with patch(
            "app.services.pdf_service.httpx.post",
            side_effect=httpx.ConnectError("connection refused"),
        ):
            with pytest.raises(GotenbergError, match="Cannot connect"):
                pdf_service.convert_docx_to_pdf(
                    docx_path=str(sample_docx),
                    pdf_path=str(tmp_path / "output.pdf"),
                )

    def test_creates_parent_directories(
        self, pdf_service: GotenbergPdfService, sample_docx: Path, tmp_path
    ):
        nested_path = str(tmp_path / "deep" / "nested" / "output.pdf")
        fake_pdf = b"%PDF-1.4"

        mock_response = httpx.Response(status_code=200, content=fake_pdf)

        with patch("app.services.pdf_service.httpx.post", return_value=mock_response):
            pdf_service.convert_docx_to_pdf(
                docx_path=str(sample_docx), pdf_path=nested_path
            )

        assert Path(nested_path).exists()
