"""Encryption tests against Docker PostgreSQL.

Verifies PII fields are stored encrypted at rest and decrypt correctly
through the ORM.  Must run against real Postgres (not SQLite) to verify
the actual storage format.
"""

import uuid

import pytest
from sqlalchemy import text


class TestEncryptionAtRest:
    """Verify PII encryption on dispute_instances and dispute_letters."""

    def test_account_number_encrypted_at_rest(self, rls_session_pair, encryption_key):
        """DisputeInstance.account_number_last4 is encrypted in the database."""
        session_a, _, user_a, _ = rls_session_pair
        from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus

        d = Dispute(id=uuid.uuid4(), user_id=user_a, error_type="wrong_balance")
        session_a.add(d)
        session_a.flush()

        inst_id = uuid.uuid4()
        plaintext_last4 = "7890"
        inst = DisputeInstance(
            id=inst_id,
            dispute_id=d.id,
            user_id=user_a,
            bureau=Bureau.EXPERIAN,
            current_state=DisputeStatus.IDENTIFIED,
            account_number_last4=plaintext_last4,
        )
        session_a.add(inst)
        session_a.flush()

        # Read raw value from database — should be encrypted (not plaintext)
        raw = session_a.execute(
            text("SELECT account_number_last4 FROM dispute_instances WHERE id = :id"),
            {"id": str(inst_id)},
        ).scalar()

        assert raw is not None
        assert raw != plaintext_last4, "PII stored in plaintext — encryption failed"

        # ORM read should decrypt
        session_a.expire(inst)
        assert inst.account_number_last4 == plaintext_last4

    def test_letter_pii_encrypted_at_rest(self, rls_session_pair, encryption_key):
        """DisputeLetter PII fields are encrypted in the database."""
        session_a, _, user_a, _ = rls_session_pair
        from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
        from app.models.letter import DisputeLetter, LetterStatus, LetterType

        d = Dispute(id=uuid.uuid4(), user_id=user_a, error_type="identity_theft")
        session_a.add(d)
        session_a.flush()

        inst = DisputeInstance(
            id=uuid.uuid4(),
            dispute_id=d.id,
            user_id=user_a,
            bureau=Bureau.EQUIFAX,
            current_state=DisputeStatus.LETTER_DRAFTED,
        )
        session_a.add(inst)
        session_a.flush()

        letter_id = uuid.uuid4()
        sender_name = "Jane Doe"
        sender_addr = "123 Main St, Anytown, ST 12345"
        recipient_addr = "Bureau PO Box 456"

        letter = DisputeLetter(
            id=letter_id,
            instance_id=inst.id,
            user_id=user_a,
            letter_type=LetterType.BUREAU_DISPUTE,
            version=1,
            status=LetterStatus.DRAFT,
            sender_name=sender_name,
            sender_address=sender_addr,
            recipient_address=recipient_addr,
        )
        session_a.add(letter)
        session_a.flush()

        # Check raw storage
        row = session_a.execute(
            text(
                "SELECT sender_name, sender_address, recipient_address "
                "FROM dispute_letters WHERE id = :id"
            ),
            {"id": str(letter_id)},
        ).one()

        assert row[0] != sender_name, "sender_name stored in plaintext"
        assert row[1] != sender_addr, "sender_address stored in plaintext"
        assert row[2] != recipient_addr, "recipient_address stored in plaintext"

        # ORM decrypts correctly
        session_a.expire(letter)
        assert letter.sender_name == sender_name
        assert letter.sender_address == sender_addr
        assert letter.recipient_address == recipient_addr

    def test_null_pii_stored_as_null(self, rls_session_pair, encryption_key):
        """Nullable PII fields store NULL, not encrypted empty string."""
        session_a, _, user_a, _ = rls_session_pair
        from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus

        d = Dispute(id=uuid.uuid4(), user_id=user_a, error_type="test")
        session_a.add(d)
        session_a.flush()

        inst_id = uuid.uuid4()
        inst = DisputeInstance(
            id=inst_id,
            dispute_id=d.id,
            user_id=user_a,
            bureau=Bureau.TRANSUNION,
            current_state=DisputeStatus.IDENTIFIED,
            account_number_last4=None,  # Explicitly NULL
        )
        session_a.add(inst)
        session_a.flush()

        raw = session_a.execute(
            text("SELECT account_number_last4 FROM dispute_instances WHERE id = :id"),
            {"id": str(inst_id)},
        ).scalar()

        assert raw is None, "NULL PII should be stored as NULL, not encrypted empty"

    def test_unique_ciphertext_per_encryption(self, rls_session_pair, encryption_key):
        """Same plaintext produces different ciphertext (unique nonce)."""
        session_a, _, user_a, _ = rls_session_pair
        from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus

        d = Dispute(id=uuid.uuid4(), user_id=user_a, error_type="dup_test")
        session_a.add(d)
        session_a.flush()

        ids = []
        for _ in range(2):
            inst_id = uuid.uuid4()
            inst = DisputeInstance(
                id=inst_id,
                dispute_id=d.id,
                user_id=user_a,
                bureau=Bureau.EXPERIAN,
                current_state=DisputeStatus.IDENTIFIED,
                account_number_last4="1234",  # Same plaintext
            )
            session_a.add(inst)
            session_a.flush()
            ids.append(inst_id)

        # Raw ciphertexts should differ (unique nonces)
        raw_1 = session_a.execute(
            text("SELECT account_number_last4 FROM dispute_instances WHERE id = :id"),
            {"id": str(ids[0])},
        ).scalar()
        raw_2 = session_a.execute(
            text("SELECT account_number_last4 FROM dispute_instances WHERE id = :id"),
            {"id": str(ids[1])},
        ).scalar()

        assert raw_1 != raw_2, "Same plaintext should produce different ciphertext"
