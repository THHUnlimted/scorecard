"""Tests for letter response path stripping (Step 5e).

Verifies that API response schemas use has_docx/has_pdf booleans
instead of exposing internal file paths.
"""

import uuid
from datetime import datetime
from unittest.mock import MagicMock, patch

from tests.conftest import auth_headers_for

USER_ID = "letter-path-strip-user"


class TestLetterSchemaFields:
    """Verify response schemas have has_docx/has_pdf, not file paths."""

    def test_render_response_schema_has_boolean_fields(self):
        """LetterRenderResponse has has_docx/has_pdf, not path fields."""
        from app.schemas.letters import LetterRenderResponse

        fields = LetterRenderResponse.model_fields
        assert "has_docx" in fields
        assert "has_pdf" in fields
        assert "docx_path" not in fields
        assert "pdf_path" not in fields

    def test_render_response_serialization(self):
        """LetterRenderResponse serializes correctly with boolean fields."""
        from app.schemas.letters import LetterRenderResponse

        resp = LetterRenderResponse(
            letter_id=uuid.uuid4(),
            version=1,
            letter_type="bureau_dispute",
            status="compliance_passed",
            has_docx=True,
            has_pdf=False,
            correlation_id="test-123",
        )
        data = resp.model_dump()
        assert data["has_docx"] is True
        assert data["has_pdf"] is False
        assert "docx_path" not in data
        assert "pdf_path" not in data

    def test_export_pdf_response_schema_has_boolean_field(self):
        """LetterExportPdfResponse has has_pdf, not pdf_path."""
        from app.schemas.letters import LetterExportPdfResponse

        fields = LetterExportPdfResponse.model_fields
        assert "has_pdf" in fields
        assert "pdf_path" not in fields

    def test_detail_response_schema_has_boolean_fields(self):
        """LetterDetailResponse has has_docx/has_pdf, not path fields."""
        from app.schemas.letters import LetterDetailResponse

        fields = LetterDetailResponse.model_fields
        assert "has_docx" in fields
        assert "has_pdf" in fields
        assert "docx_path" not in fields
        assert "pdf_path" not in fields

    def test_detail_response_serialization_compliance_passed(self):
        """LetterDetailResponse with compliance passed shows True booleans."""
        from app.schemas.letters import LetterDetailResponse

        resp = LetterDetailResponse(
            letter_id=uuid.uuid4(),
            instance_id=uuid.uuid4(),
            letter_type="bureau_dispute",
            version=1,
            status="compliance_passed",
            content={"sections": []},
            has_docx=True,
            has_pdf=True,
            created_at=datetime.now(),
            correlation_id="test-456",
        )
        data = resp.model_dump()
        assert data["has_docx"] is True
        assert data["has_pdf"] is True
        assert "docx_path" not in data
        assert "pdf_path" not in data


class TestLetterDetailEndpointShape:
    """GET /letters/{id} returns has_docx/has_pdf not file paths."""

    @patch("app.routers.letters.LetterService")
    def test_get_letter_response_no_paths(self, mock_svc_cls, client):
        """GET /letters/{id} response has has_docx/has_pdf, not paths."""
        letter_id = uuid.uuid4()

        # Create a fake letter object
        fake_letter = MagicMock()
        fake_letter.id = letter_id
        fake_letter.instance_id = uuid.uuid4()
        fake_letter.letter_type = MagicMock(value="bureau_dispute")
        fake_letter.version = 1
        fake_letter.status = MagicMock(value="compliance_passed")
        fake_letter.content = {"sections": []}
        fake_letter.docx_path = "/storage/letters/test.docx"
        fake_letter.pdf_path = "/storage/letters/test.pdf"
        fake_letter.created_at = datetime.now()
        # Make status comparison work for compliance check
        from app.models.letter import LetterStatus
        fake_letter.status = LetterStatus.COMPLIANCE_PASSED

        mock_svc = MagicMock()
        mock_svc.get_letter.return_value = fake_letter
        mock_svc_cls.return_value = mock_svc

        headers = auth_headers_for(USER_ID)

        # Override the dependency
        from app.routers.letters import _get_letter_service
        app = client.app

        app.dependency_overrides[_get_letter_service] = lambda: mock_svc
        try:
            resp = client.get(f"/api/v1/letters/{letter_id}", headers=headers)
            assert resp.status_code == 200
            body = resp.json()
            assert "has_docx" in body
            assert "has_pdf" in body
            assert "docx_path" not in body
            assert "pdf_path" not in body
            assert body["has_docx"] is True
            assert body["has_pdf"] is True
        finally:
            app.dependency_overrides.pop(_get_letter_service, None)


class TestExportPdfEndpointShape:
    """POST /letters/{id}/export-pdf returns has_pdf not pdf_path."""

    def test_export_response_no_path(self, client):
        """POST /letters/{id}/export-pdf response has has_pdf, not pdf_path."""
        letter_id = uuid.uuid4()

        fake_letter = MagicMock()
        fake_letter.id = letter_id
        fake_letter.pdf_path = "/storage/letters/test.pdf"

        mock_svc = MagicMock()
        mock_svc.export_pdf.return_value = fake_letter

        from app.routers.letters import _get_letter_service
        app = client.app

        app.dependency_overrides[_get_letter_service] = lambda: mock_svc
        try:
            headers = auth_headers_for(USER_ID)
            resp = client.post(
                f"/api/v1/letters/{letter_id}/export-pdf",
                headers=headers,
                json={"correlation_id": "test-789"},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert "has_pdf" in body
            assert "pdf_path" not in body
            assert body["has_pdf"] is True
        finally:
            app.dependency_overrides.pop(_get_letter_service, None)
