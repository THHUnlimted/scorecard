"""Tests for LetterService — rendering, compliance gating, and artifact storage.

Uses in-memory SQLite for DB tests and mocks Gotenberg for PDF conversion.
"""

import os
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.models.base import Base
from app.models.letter import DisputeLetter, LetterStatus, LetterType
from app.schemas.ai import (
    DisputeLetterDraft,
    DisputeLetterRequest,
    LetterSection,
    RecipientInfo,
)
from app.services.compliance.validator import CROAComplianceValidator
from app.services.letter_service import ComplianceGateError, LetterService
from app.services.pdf_service import GotenbergPdfService


# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------


@pytest.fixture()
def _set_encryption_key():
    """Ensure a test encryption key is available."""
    import base64

    key = base64.urlsafe_b64encode(os.urandom(32)).decode()
    os.environ["FIELD_ENCRYPTION_KEY"] = key
    from app.services.encryption import reset_encryption_service

    reset_encryption_service()
    yield
    reset_encryption_service()


@pytest.fixture()
def db_session(_set_encryption_key):
    """In-memory SQLite session with all tables created."""
    engine = create_engine("sqlite:///:memory:")

    # SQLite doesn't support UUID natively — store as string
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=OFF")
        cursor.close()

    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    session = session_factory()
    yield session
    session.close()


@pytest.fixture()
def storage_dir(tmp_path) -> Path:
    d = tmp_path / "letters"
    d.mkdir()
    return d


@pytest.fixture()
def mock_pdf_service() -> MagicMock:
    return MagicMock(spec=GotenbergPdfService)


@pytest.fixture()
def letter_service(
    storage_dir: Path, mock_pdf_service: MagicMock
) -> LetterService:
    return LetterService(
        storage_path=str(storage_dir),
        gotenberg_url="http://localhost:3001",
        compliance_validator=CROAComplianceValidator(),
        pdf_service=mock_pdf_service,
    )


def _compliant_draft() -> DisputeLetterDraft:
    return DisputeLetterDraft(
        letter_type="bureau_dispute",
        subject_line="Dispute of inaccurate account reporting",
        sections=[
            LetterSection(
                section_name="introduction",
                content="I am writing to dispute an inaccuracy on my credit report. "
                "This error may be affecting my credit profile.",
            ),
            LetterSection(
                section_name="legal_basis",
                content="Under FCRA Section 611, you are required to investigate "
                "this dispute within 30 days of receipt.",
            ),
        ],
        recipient_info=RecipientInfo(
            name="Experian",
            department="Consumer Disputes",
            address="P.O. Box 4500, Allen, TX 75013",
        ),
        legal_citations=["FCRA Section 611", "FCRA Section 623"],
        summary="Request to investigate inaccurate account reporting",
        compliance_status="unvalidated",
    )


def _compliant_request() -> DisputeLetterRequest:
    return DisputeLetterRequest(
        letter_type=LetterType.BUREAU_DISPUTE,
        bureau="experian",
        creditor_name="Chase Bank",
        account_number_last4="1234",
        error_type="incorrect_balance",
        error_description="Balance reported as $5,000 but actual balance is $0",
        user_name="Jane Doe",
        user_address="123 Main St, Springfield, IL 62701",
        correlation_id="test-corr-001",
    )


def _noncompliant_draft() -> DisputeLetterDraft:
    return DisputeLetterDraft(
        letter_type="bureau_dispute",
        subject_line="Guaranteed Credit Repair",
        sections=[
            LetterSection(
                section_name="introduction",
                content="We guarantee this will fix your credit.",
            ),
            LetterSection(
                section_name="closing",
                content="Thank you.",
            ),
        ],
        recipient_info=RecipientInfo(name="Experian"),
        legal_citations=[],
        summary="Credit repair guaranteed",
        compliance_status="unvalidated",
    )


# ------------------------------------------------------------------
# Compliance validation
# ------------------------------------------------------------------


class TestValidateDraft:
    def test_compliant_draft_passes(self, letter_service: LetterService):
        draft = _compliant_draft()
        updated, result = letter_service.validate_draft(draft)
        assert result.passed is True
        assert updated.compliance_status == "passed"

    def test_noncompliant_draft_fails(self, letter_service: LetterService):
        draft = _noncompliant_draft()
        updated, result = letter_service.validate_draft(draft)
        assert result.passed is False
        assert updated.compliance_status == "failed"
        assert len(result.violations) > 0

    def test_original_draft_unchanged(self, letter_service: LetterService):
        draft = _compliant_draft()
        assert draft.compliance_status == "unvalidated"
        updated, _ = letter_service.validate_draft(draft)
        # Original is not mutated
        assert draft.compliance_status == "unvalidated"
        assert updated.compliance_status == "passed"


# ------------------------------------------------------------------
# DOCX rendering
# ------------------------------------------------------------------


class TestRenderLetter:
    def test_render_creates_docx_file(
        self,
        letter_service: LetterService,
        db_session: Session,
        storage_dir: Path,
    ):
        draft = _compliant_draft()
        draft = draft.model_copy(update={"compliance_status": "passed"})
        request = _compliant_request()
        instance_id = uuid.uuid4()

        letter = letter_service.render_letter(
            draft=draft,
            request=request,
            instance_id=instance_id,
            user_id="user-123",
            db=db_session,
        )

        assert letter.docx_path is not None
        assert Path(letter.docx_path).exists()
        assert letter.status == LetterStatus.COMPLIANCE_PASSED

    def test_render_stores_letter_in_db(
        self, letter_service: LetterService, db_session: Session
    ):
        draft = _compliant_draft().model_copy(
            update={"compliance_status": "passed"}
        )
        request = _compliant_request()
        instance_id = uuid.uuid4()

        letter = letter_service.render_letter(
            draft=draft,
            request=request,
            instance_id=instance_id,
            user_id="user-123",
            db=db_session,
        )

        # Query back from DB
        stored = db_session.query(DisputeLetter).filter_by(id=letter.id).one()
        assert stored.version == 1
        assert stored.content is not None
        assert stored.content["subject_line"] == draft.subject_line

    def test_render_increments_version(
        self, letter_service: LetterService, db_session: Session
    ):
        draft = _compliant_draft().model_copy(
            update={"compliance_status": "passed"}
        )
        request = _compliant_request()
        instance_id = uuid.uuid4()

        v1 = letter_service.render_letter(
            draft, request, instance_id, "user-123", db_session
        )
        v2 = letter_service.render_letter(
            draft, request, instance_id, "user-123", db_session
        )

        assert v1.version == 1
        assert v2.version == 2
        assert v1.id != v2.id

    def test_render_rejects_unvalidated_draft(
        self, letter_service: LetterService, db_session: Session
    ):
        draft = _compliant_draft()  # compliance_status = "unvalidated"
        request = _compliant_request()

        with pytest.raises(ComplianceGateError):
            letter_service.render_letter(
                draft, request, uuid.uuid4(), "user-123", db_session
            )

    def test_render_rejects_failed_draft(
        self, letter_service: LetterService, db_session: Session
    ):
        draft = _compliant_draft().model_copy(
            update={"compliance_status": "failed"}
        )
        request = _compliant_request()

        with pytest.raises(ComplianceGateError):
            letter_service.render_letter(
                draft, request, uuid.uuid4(), "user-123", db_session
            )

    def test_render_stores_pii_fields(
        self, letter_service: LetterService, db_session: Session
    ):
        draft = _compliant_draft().model_copy(
            update={"compliance_status": "passed"}
        )
        request = _compliant_request()
        instance_id = uuid.uuid4()

        letter = letter_service.render_letter(
            draft, request, instance_id, "user-123", db_session
        )

        # PII fields should be stored (encrypted transparently by EncryptedString)
        assert letter.sender_name == request.user_name
        assert letter.sender_address == request.user_address
        assert letter.recipient_address == draft.recipient_info.address


# ------------------------------------------------------------------
# PDF export
# ------------------------------------------------------------------


class TestExportPdf:
    def test_export_calls_gotenberg(
        self,
        letter_service: LetterService,
        db_session: Session,
        mock_pdf_service: MagicMock,
    ):
        draft = _compliant_draft().model_copy(
            update={"compliance_status": "passed"}
        )
        request = _compliant_request()
        instance_id = uuid.uuid4()

        letter = letter_service.render_letter(
            draft, request, instance_id, "user-123", db_session
        )

        letter_service.export_pdf(letter.id, db_session)
        mock_pdf_service.convert_docx_to_pdf.assert_called_once()

    def test_export_updates_pdf_path(
        self,
        letter_service: LetterService,
        db_session: Session,
        mock_pdf_service: MagicMock,
    ):
        draft = _compliant_draft().model_copy(
            update={"compliance_status": "passed"}
        )
        request = _compliant_request()
        instance_id = uuid.uuid4()

        letter = letter_service.render_letter(
            draft, request, instance_id, "user-123", db_session
        )

        updated = letter_service.export_pdf(letter.id, db_session)
        assert updated.pdf_path is not None
        assert updated.pdf_path.endswith(".pdf")
        assert updated.status == LetterStatus.EXPORTED

    def test_export_rejects_draft_status(
        self, letter_service: LetterService, db_session: Session
    ):
        """Cannot export a letter that hasn't passed compliance."""
        letter = DisputeLetter(
            id=uuid.uuid4(),
            instance_id=uuid.uuid4(),
            user_id="user-123",
            letter_type=LetterType.BUREAU_DISPUTE,
            version=1,
            status=LetterStatus.DRAFT,
            docx_path="/some/path.docx",
        )
        db_session.add(letter)
        db_session.commit()

        with pytest.raises(ComplianceGateError):
            letter_service.export_pdf(letter.id, db_session)

    def test_export_rejects_compliance_failed(
        self, letter_service: LetterService, db_session: Session
    ):
        letter = DisputeLetter(
            id=uuid.uuid4(),
            instance_id=uuid.uuid4(),
            user_id="user-123",
            letter_type=LetterType.BUREAU_DISPUTE,
            version=1,
            status=LetterStatus.COMPLIANCE_FAILED,
            docx_path="/some/path.docx",
        )
        db_session.add(letter)
        db_session.commit()

        with pytest.raises(ComplianceGateError):
            letter_service.export_pdf(letter.id, db_session)

    def test_export_nonexistent_letter_raises(
        self, letter_service: LetterService, db_session: Session
    ):
        with pytest.raises(ValueError, match="not found"):
            letter_service.export_pdf(uuid.uuid4(), db_session)


# ------------------------------------------------------------------
# Version history and retrieval
# ------------------------------------------------------------------


class TestVersionHistory:
    def test_list_versions_returns_ordered(
        self, letter_service: LetterService, db_session: Session
    ):
        draft = _compliant_draft().model_copy(
            update={"compliance_status": "passed"}
        )
        request = _compliant_request()
        instance_id = uuid.uuid4()

        letter_service.render_letter(
            draft, request, instance_id, "user-123", db_session
        )
        letter_service.render_letter(
            draft, request, instance_id, "user-123", db_session
        )

        versions = letter_service.list_versions(instance_id, db_session)
        assert len(versions) == 2
        assert versions[0].version == 1
        assert versions[1].version == 2

    def test_get_letter_returns_record(
        self, letter_service: LetterService, db_session: Session
    ):
        draft = _compliant_draft().model_copy(
            update={"compliance_status": "passed"}
        )
        request = _compliant_request()

        letter = letter_service.render_letter(
            draft, request, uuid.uuid4(), "user-123", db_session
        )

        retrieved = letter_service.get_letter(letter.id, db_session)
        assert retrieved is not None
        assert retrieved.id == letter.id

    def test_get_nonexistent_returns_none(
        self, letter_service: LetterService, db_session: Session
    ):
        result = letter_service.get_letter(uuid.uuid4(), db_session)
        assert result is None


# ------------------------------------------------------------------
# All five letter types render
# ------------------------------------------------------------------


class TestAllLetterTypes:
    @pytest.mark.parametrize(
        "letter_type",
        [
            "goodwill_adjustment",
            "cfpb_complaint",
            "adverse_action_response",
            "pay_for_delete",
            "bureau_dispute",
        ],
    )
    def test_renders_each_letter_type(
        self,
        letter_type: str,
        letter_service: LetterService,
        db_session: Session,
    ):
        draft = _compliant_draft().model_copy(
            update={
                "letter_type": letter_type,
                "compliance_status": "passed",
            }
        )
        request = _compliant_request()
        request = request.model_copy(
            update={"letter_type": LetterType(letter_type)}
        )

        letter = letter_service.render_letter(
            draft, request, uuid.uuid4(), "user-123", db_session
        )

        assert letter.docx_path is not None
        assert Path(letter.docx_path).exists()
        assert letter.letter_type == LetterType(letter_type)
