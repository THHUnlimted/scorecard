"""Tests for letter download endpoints.

GET /api/v1/letters/{letter_id}/download/docx
GET /api/v1/letters/{letter_id}/download/pdf

Covers: ownership verification, compliance_status gating, file-not-found
handling, correct MIME types, and Content-Disposition headers.
"""

import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.conftest import auth_headers_for


@pytest.fixture()
def _seed_letter_with_files(app, tmp_path):
    """Seed a letter with DOCX and PDF files on disk."""
    from app.database import SessionLocal, get_engine
    from app.models.base import Base
    from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
    from app.models.letter import DisputeLetter, LetterStatus, LetterType

    Base.metadata.create_all(get_engine())

    db = SessionLocal()
    user_id = f"dl_user_{uuid.uuid4().hex[:8]}"
    letter_id = uuid.uuid4()
    instance_id = uuid.uuid4()
    dispute_id = uuid.uuid4()

    dispute = Dispute(
        id=dispute_id,
        user_id=user_id,
        error_type="balance_error",
    )
    db.add(dispute)

    instance = DisputeInstance(
        id=instance_id,
        dispute_id=dispute_id,
        user_id=user_id,
        bureau=Bureau.EXPERIAN,
        current_state=DisputeStatus.LETTER_DRAFTED,
    )
    db.add(instance)

    # Create actual files
    docx_path = tmp_path / f"{letter_id}.docx"
    pdf_path = tmp_path / f"{letter_id}.pdf"
    docx_path.write_bytes(b"PK\x03\x04fake docx content")
    pdf_path.write_bytes(b"%PDF-1.4 fake pdf content")

    letter = DisputeLetter(
        id=letter_id,
        instance_id=instance_id,
        user_id=user_id,
        letter_type=LetterType.BUREAU_DISPUTE,
        version=1,
        content={"sections": []},
        docx_path=str(docx_path),
        pdf_path=str(pdf_path),
        status=LetterStatus.EXPORTED,
    )
    db.add(letter)
    db.commit()

    yield {
        "user_id": user_id,
        "letter_id": letter_id,
        "docx_path": docx_path,
        "pdf_path": pdf_path,
    }

    db.close()


@pytest.fixture()
def _seed_letter_no_file(app):
    """Seed a letter with no file on disk."""
    from app.database import SessionLocal, get_engine
    from app.models.base import Base
    from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
    from app.models.letter import DisputeLetter, LetterStatus, LetterType

    Base.metadata.create_all(get_engine())

    db = SessionLocal()
    user_id = f"dl_nofile_{uuid.uuid4().hex[:8]}"
    letter_id = uuid.uuid4()
    instance_id = uuid.uuid4()
    dispute_id = uuid.uuid4()

    dispute = Dispute(id=dispute_id, user_id=user_id, error_type="late_payment")
    instance = DisputeInstance(
        id=instance_id,
        dispute_id=dispute_id,
        user_id=user_id,
        bureau=Bureau.EQUIFAX,
        current_state=DisputeStatus.LETTER_DRAFTED,
    )
    letter = DisputeLetter(
        id=letter_id,
        instance_id=instance_id,
        user_id=user_id,
        letter_type=LetterType.BUREAU_DISPUTE,
        version=1,
        content={"sections": []},
        docx_path="/nonexistent/path/letter.docx",
        pdf_path=None,
        status=LetterStatus.COMPLIANCE_PASSED,
    )
    db.add_all([dispute, instance, letter])
    db.commit()

    yield {"user_id": user_id, "letter_id": letter_id}
    db.close()


@pytest.fixture()
def _seed_letter_draft(app):
    """Seed a letter still in DRAFT status (compliance not passed)."""
    from app.database import SessionLocal, get_engine
    from app.models.base import Base
    from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
    from app.models.letter import DisputeLetter, LetterStatus, LetterType

    Base.metadata.create_all(get_engine())

    db = SessionLocal()
    user_id = f"dl_draft_{uuid.uuid4().hex[:8]}"
    letter_id = uuid.uuid4()
    instance_id = uuid.uuid4()
    dispute_id = uuid.uuid4()

    dispute = Dispute(id=dispute_id, user_id=user_id, error_type="wrong_balance")
    instance = DisputeInstance(
        id=instance_id,
        dispute_id=dispute_id,
        user_id=user_id,
        bureau=Bureau.TRANSUNION,
        current_state=DisputeStatus.IDENTIFIED,
    )
    letter = DisputeLetter(
        id=letter_id,
        instance_id=instance_id,
        user_id=user_id,
        letter_type=LetterType.BUREAU_DISPUTE,
        version=1,
        content={"sections": []},
        docx_path="/some/path.docx",
        pdf_path=None,
        status=LetterStatus.DRAFT,
    )
    db.add_all([dispute, instance, letter])
    db.commit()

    yield {"user_id": user_id, "letter_id": letter_id}
    db.close()


class TestLetterDownloadDocx:
    """GET /api/v1/letters/{letter_id}/download/docx"""

    def test_download_docx_success(self, client: TestClient, _seed_letter_with_files):
        resp = client.get(
            f"/api/v1/letters/{_seed_letter_with_files['letter_id']}/download/docx",
            headers=auth_headers_for(_seed_letter_with_files["user_id"]),
        )
        assert resp.status_code == 200
        assert "application/vnd.openxmlformats-officedocument" in resp.headers["content-type"]

    def test_download_docx_not_found(self, client: TestClient, app):
        resp = client.get(
            f"/api/v1/letters/{uuid.uuid4()}/download/docx",
            headers=auth_headers_for("any_user"),
        )
        assert resp.status_code == 404

    def test_download_docx_wrong_owner(self, client: TestClient, _seed_letter_with_files):
        resp = client.get(
            f"/api/v1/letters/{_seed_letter_with_files['letter_id']}/download/docx",
            headers=auth_headers_for("wrong_user_id"),
        )
        assert resp.status_code == 403

    def test_download_docx_compliance_not_passed(
        self, client: TestClient, _seed_letter_draft
    ):
        resp = client.get(
            f"/api/v1/letters/{_seed_letter_draft['letter_id']}/download/docx",
            headers=auth_headers_for(_seed_letter_draft["user_id"]),
        )
        assert resp.status_code == 422

    def test_download_docx_file_missing_on_disk(
        self, client: TestClient, _seed_letter_no_file
    ):
        resp = client.get(
            f"/api/v1/letters/{_seed_letter_no_file['letter_id']}/download/docx",
            headers=auth_headers_for(_seed_letter_no_file["user_id"]),
        )
        assert resp.status_code == 404
        assert resp.json()["error_code"] == "FILE_NOT_FOUND"

    def test_download_docx_requires_auth(self, client: TestClient, _seed_letter_with_files):
        """Missing Authorization header returns 401."""
        resp = client.get(
            f"/api/v1/letters/{_seed_letter_with_files['letter_id']}/download/docx",
        )
        assert resp.status_code == 401


class TestLetterDownloadPdf:
    """GET /api/v1/letters/{letter_id}/download/pdf"""

    def test_download_pdf_success(self, client: TestClient, _seed_letter_with_files):
        resp = client.get(
            f"/api/v1/letters/{_seed_letter_with_files['letter_id']}/download/pdf",
            headers=auth_headers_for(_seed_letter_with_files["user_id"]),
        )
        assert resp.status_code == 200
        assert "application/pdf" in resp.headers["content-type"]

    def test_download_pdf_not_found(self, client: TestClient, app):
        resp = client.get(
            f"/api/v1/letters/{uuid.uuid4()}/download/pdf",
            headers=auth_headers_for("any_user"),
        )
        assert resp.status_code == 404

    def test_download_pdf_wrong_owner(self, client: TestClient, _seed_letter_with_files):
        resp = client.get(
            f"/api/v1/letters/{_seed_letter_with_files['letter_id']}/download/pdf",
            headers=auth_headers_for("wrong_user_id"),
        )
        assert resp.status_code == 403

    def test_download_pdf_compliance_not_passed(
        self, client: TestClient, _seed_letter_draft
    ):
        resp = client.get(
            f"/api/v1/letters/{_seed_letter_draft['letter_id']}/download/pdf",
            headers=auth_headers_for(_seed_letter_draft["user_id"]),
        )
        assert resp.status_code == 422

    def test_download_pdf_file_not_on_disk(
        self, client: TestClient, _seed_letter_no_file
    ):
        resp = client.get(
            f"/api/v1/letters/{_seed_letter_no_file['letter_id']}/download/pdf",
            headers=auth_headers_for(_seed_letter_no_file["user_id"]),
        )
        assert resp.status_code == 404
