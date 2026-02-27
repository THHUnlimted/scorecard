"""Encryption integration tests for Phase 3b tables.

Verify that EncryptedString columns store ciphertext in the database
but return plaintext when read through SQLAlchemy.

Run with: docker-compose up -d && alembic upgrade head && pytest tests/integration/
"""

import uuid

from sqlalchemy import text


class TestUserEmailEncryption:
    """Verify that user email is encrypted at rest."""

    def test_email_stored_encrypted(self, docker_db, encryption_key):
        user_id = f"enc_test_user_{uuid.uuid4().hex[:8]}"

        # Set RLS context
        docker_db.execute(
            text("SET LOCAL app.current_user_id = :uid"), {"uid": user_id}
        )

        # Insert via raw SQL so we can control the value
        # First insert via ORM-like path (through the app)
        from app.models.user import User

        user = User(
            user_id=user_id,
            email="secret@example.com",
            display_name="Encryption Test",
        )
        docker_db.add(user)
        docker_db.flush()

        # Read raw column value directly
        raw = docker_db.execute(
            text("SELECT email FROM users WHERE user_id = :uid"),
            {"uid": user_id},
        ).scalar()

        # Raw value should be ciphertext (not plaintext)
        assert raw != "secret@example.com", "Email stored in plaintext!"
        assert raw is not None
        assert len(raw) > 20  # Ciphertext should be substantially longer

        # ORM read should decrypt
        loaded = docker_db.query(User).filter(User.user_id == user_id).first()
        assert loaded.email == "secret@example.com"


class TestAccountNumberEncryption:
    """Verify that account_number_last4 is encrypted at rest."""

    def test_account_number_stored_encrypted(self, docker_db, encryption_key):
        user_id = f"enc_test_acct_{uuid.uuid4().hex[:8]}"

        docker_db.execute(
            text("SET LOCAL app.current_user_id = :uid"), {"uid": user_id}
        )

        from app.models.account import Account

        acct = Account(
            user_id=user_id,
            creditor_name="Test Bank",
            account_type="credit_card",
            account_number_last4="9876",
        )
        docker_db.add(acct)
        docker_db.flush()

        raw = docker_db.execute(
            text("SELECT account_number_last4 FROM accounts WHERE id = :id"),
            {"id": acct.id},
        ).scalar()

        assert raw != "9876", "Account number stored in plaintext!"
        assert raw is not None
        assert len(raw) > 10

        # ORM read should decrypt
        loaded = docker_db.query(Account).filter(Account.id == acct.id).first()
        assert loaded.account_number_last4 == "9876"
