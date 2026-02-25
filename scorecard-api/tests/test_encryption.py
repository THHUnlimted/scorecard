"""Tests for EncryptionService and EncryptedString TypeDecorator.

Validates:
1. AES-256-GCM round-trip: encrypt then decrypt returns original plaintext
2. Different ciphertexts for same plaintext (unique nonces)
3. None handling for nullable columns
4. Invalid key rejection
5. EncryptedString TypeDecorator bind/result processing
"""

import base64
import os

import pytest

from app.services.encryption import (
    EncryptedString,
    EncryptionService,
    get_encryption_service,
    reset_encryption_service,
)


# Generate a stable test key for this test module
_TEST_KEY = base64.urlsafe_b64encode(os.urandom(32)).decode()


@pytest.fixture(autouse=True)
def _set_test_encryption_key(monkeypatch):
    """Ensure all tests in this module use a test encryption key.

    Patches the settings singleton directly because pydantic-settings reads
    env vars at import time — monkeypatch.setenv alone is too late.
    """
    from app.config import settings

    monkeypatch.setattr(settings, "field_encryption_key", _TEST_KEY)
    reset_encryption_service()
    yield
    reset_encryption_service()


class TestEncryptionService:
    def test_round_trip(self):
        """Encrypt then decrypt must return the original plaintext."""
        svc = EncryptionService(_TEST_KEY)
        plaintext = "1234"
        encrypted = svc.encrypt(plaintext)
        decrypted = svc.decrypt(encrypted)
        assert decrypted == plaintext

    def test_ciphertext_differs_from_plaintext(self):
        """Encrypted output must not contain the original plaintext."""
        svc = EncryptionService(_TEST_KEY)
        plaintext = "1234"
        encrypted = svc.encrypt(plaintext)
        assert plaintext not in encrypted

    def test_unique_nonces_produce_different_ciphertexts(self):
        """Encrypting the same value twice must yield different ciphertexts."""
        svc = EncryptionService(_TEST_KEY)
        plaintext = "1234"
        ct1 = svc.encrypt(plaintext)
        ct2 = svc.encrypt(plaintext)
        assert ct1 != ct2, "Same plaintext encrypted twice must differ (unique nonce)"

    def test_round_trip_unicode(self):
        """Non-ASCII characters must survive the round trip."""
        svc = EncryptionService(_TEST_KEY)
        plaintext = "Sch\u00f6ner Name \u2014 123"
        assert svc.decrypt(svc.encrypt(plaintext)) == plaintext

    def test_empty_key_raises(self):
        """Empty key must raise ValueError."""
        with pytest.raises(ValueError, match="FIELD_ENCRYPTION_KEY is required"):
            EncryptionService("")

    def test_wrong_length_key_raises(self):
        """Key that decodes to wrong length must raise ValueError."""
        short_key = base64.urlsafe_b64encode(os.urandom(16)).decode()
        with pytest.raises(ValueError, match="32 bytes"):
            EncryptionService(short_key)


class TestEncryptedStringTypeDecorator:
    """Test the SQLAlchemy TypeDecorator without a live database."""

    def test_bind_param_encrypts(self):
        """process_bind_param should return an encrypted string, not plaintext."""
        col_type = EncryptedString(length=500)
        result = col_type.process_bind_param("5678", dialect=None)
        assert result is not None
        assert "5678" not in result

    def test_result_value_decrypts(self):
        """process_result_value should decrypt back to original plaintext."""
        svc = get_encryption_service()
        encrypted = svc.encrypt("5678")

        col_type = EncryptedString(length=500)
        result = col_type.process_result_value(encrypted, dialect=None)
        assert result == "5678"

    def test_bind_then_result_round_trip(self):
        """Full TypeDecorator round trip: bind → result → original value."""
        col_type = EncryptedString(length=500)
        bound = col_type.process_bind_param("9999", dialect=None)
        restored = col_type.process_result_value(bound, dialect=None)
        assert restored == "9999"

    def test_none_bind_param(self):
        """None values pass through unchanged (nullable column support)."""
        col_type = EncryptedString(length=500)
        assert col_type.process_bind_param(None, dialect=None) is None

    def test_none_result_value(self):
        """None values pass through unchanged on read (nullable column support)."""
        col_type = EncryptedString(length=500)
        assert col_type.process_result_value(None, dialect=None) is None
