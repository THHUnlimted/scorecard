"""Tests for PII encryption in stored letter metadata.

Verifies that sender_name, sender_address, and recipient_address are
encrypted at rest using EncryptedString (AES-256-GCM) on the DisputeLetter model.
"""

import base64
import os
import uuid

import pytest
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from app.models.base import Base
from app.models.letter import DisputeLetter, LetterStatus, LetterType
from app.services.encryption import reset_encryption_service


@pytest.fixture(autouse=True)
def _set_encryption_key():
    """Ensure a known test encryption key is available."""
    key = base64.urlsafe_b64encode(os.urandom(32)).decode()
    os.environ["FIELD_ENCRYPTION_KEY"] = key
    reset_encryption_service()
    yield
    reset_encryption_service()


@pytest.fixture()
def db_engine():
    """In-memory SQLite engine with all tables."""
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def _set_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=OFF")
        cursor.close()

    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(db_engine):
    session_factory = sessionmaker(bind=db_engine)
    session = session_factory()
    yield session
    session.close()


def _raw_column(db_engine, table: str, column: str, user_id: str) -> str | None:
    """Read a raw column value using a new connection (bypasses TypeDecorator)."""
    with db_engine.connect() as conn:
        result = conn.execute(
            text(f"SELECT {column} FROM {table} WHERE user_id = :uid"),
            {"uid": user_id},
        ).scalar()
    return result


class TestPIIEncryptionAtRest:
    def test_sender_name_encrypted_in_db(self, db_session, db_engine):
        """sender_name is stored encrypted, not as plaintext."""
        uid = f"enc_test_{uuid.uuid4().hex[:8]}"
        letter = DisputeLetter(
            id=uuid.uuid4(),
            instance_id=uuid.uuid4(),
            user_id=uid,
            letter_type=LetterType.BUREAU_DISPUTE,
            version=1,
            status=LetterStatus.COMPLIANCE_PASSED,
            sender_name="Jane Doe",
        )
        db_session.add(letter)
        db_session.commit()

        # Read raw value (bypasses ORM TypeDecorator)
        raw = _raw_column(db_engine, "dispute_letters", "sender_name", uid)

        # Raw value should NOT be plaintext
        assert raw is not None
        assert raw != "Jane Doe"

        # But ORM-read value should be decrypted
        db_session.expire(letter)
        assert letter.sender_name == "Jane Doe"

    def test_sender_address_encrypted_in_db(self, db_session, db_engine):
        uid = f"enc_test_{uuid.uuid4().hex[:8]}"
        letter = DisputeLetter(
            id=uuid.uuid4(),
            instance_id=uuid.uuid4(),
            user_id=uid,
            letter_type=LetterType.BUREAU_DISPUTE,
            version=1,
            status=LetterStatus.COMPLIANCE_PASSED,
            sender_address="123 Main St, Springfield, IL 62701",
        )
        db_session.add(letter)
        db_session.commit()

        raw = _raw_column(db_engine, "dispute_letters", "sender_address", uid)

        assert raw is not None
        assert raw != "123 Main St, Springfield, IL 62701"

        db_session.expire(letter)
        assert letter.sender_address == "123 Main St, Springfield, IL 62701"

    def test_recipient_address_encrypted_in_db(self, db_session, db_engine):
        uid = f"enc_test_{uuid.uuid4().hex[:8]}"
        letter = DisputeLetter(
            id=uuid.uuid4(),
            instance_id=uuid.uuid4(),
            user_id=uid,
            letter_type=LetterType.BUREAU_DISPUTE,
            version=1,
            status=LetterStatus.COMPLIANCE_PASSED,
            recipient_address="P.O. Box 4500, Allen, TX 75013",
        )
        db_session.add(letter)
        db_session.commit()

        raw = _raw_column(
            db_engine, "dispute_letters", "recipient_address", uid
        )

        assert raw is not None
        assert raw != "P.O. Box 4500, Allen, TX 75013"

        db_session.expire(letter)
        assert letter.recipient_address == "P.O. Box 4500, Allen, TX 75013"

    def test_null_pii_fields_stored_as_null(self, db_session, db_engine):
        """Nullable PII fields store NULL in DB, not encrypted empty string."""
        uid = f"enc_test_{uuid.uuid4().hex[:8]}"
        letter = DisputeLetter(
            id=uuid.uuid4(),
            instance_id=uuid.uuid4(),
            user_id=uid,
            letter_type=LetterType.BUREAU_DISPUTE,
            version=1,
            status=LetterStatus.DRAFT,
            sender_name=None,
            sender_address=None,
            recipient_address=None,
        )
        db_session.add(letter)
        db_session.commit()

        raw = _raw_column(db_engine, "dispute_letters", "sender_name", uid)
        assert raw is None

    def test_encryption_produces_unique_ciphertext(
        self, db_session, db_engine
    ):
        """Same plaintext encrypted twice produces different ciphertext (unique nonce)."""
        uid1 = f"enc_test_{uuid.uuid4().hex[:8]}"
        uid2 = f"enc_test_{uuid.uuid4().hex[:8]}"

        l1 = DisputeLetter(
            id=uuid.uuid4(),
            instance_id=uuid.uuid4(),
            user_id=uid1,
            letter_type=LetterType.BUREAU_DISPUTE,
            version=1,
            status=LetterStatus.DRAFT,
            sender_name="Jane Doe",
        )
        l2 = DisputeLetter(
            id=uuid.uuid4(),
            instance_id=uuid.uuid4(),
            user_id=uid2,
            letter_type=LetterType.BUREAU_DISPUTE,
            version=1,
            status=LetterStatus.DRAFT,
            sender_name="Jane Doe",
        )
        db_session.add(l1)
        db_session.add(l2)
        db_session.commit()

        raw1 = _raw_column(db_engine, "dispute_letters", "sender_name", uid1)
        raw2 = _raw_column(db_engine, "dispute_letters", "sender_name", uid2)

        # Different ciphertext due to random nonce
        assert raw1 is not None
        assert raw2 is not None
        assert raw1 != raw2

        # Both decrypt to the same value
        db_session.expire(l1)
        db_session.expire(l2)
        assert l1.sender_name == l2.sender_name == "Jane Doe"
