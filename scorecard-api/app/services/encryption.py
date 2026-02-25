"""Application-level field encryption using AES-256-GCM.

Provides EncryptionService for direct encrypt/decrypt operations and
EncryptedString as a SQLAlchemy TypeDecorator for declarative column-level
encryption.  Any column storing PII must use EncryptedString.

Key is loaded from FIELD_ENCRYPTION_KEY environment variable (base64-encoded
32-byte key).  The key must never be logged or included in error responses.
"""

import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import String
from sqlalchemy.types import TypeDecorator


class EncryptionService:
    """AES-256-GCM encryption service for PII field protection.

    The key is a 32-byte AES-256 key provided as a base64-encoded string.
    Each encryption produces a unique nonce, so encrypting the same plaintext
    twice yields different ciphertexts.
    """

    # AES-256-GCM standard nonce size: 96 bits (12 bytes)
    _NONCE_SIZE = 12

    def __init__(self, key_b64: str) -> None:
        if not key_b64:
            raise ValueError(
                "FIELD_ENCRYPTION_KEY is required but not set. "
                "Generate with: python -c \"import base64, os; "
                "print(base64.urlsafe_b64encode(os.urandom(32)).decode())\""
            )
        raw_key = base64.urlsafe_b64decode(key_b64)
        if len(raw_key) != 32:
            raise ValueError(
                f"FIELD_ENCRYPTION_KEY must decode to exactly 32 bytes "
                f"(got {len(raw_key)})"
            )
        self._aesgcm = AESGCM(raw_key)

    def encrypt(self, plaintext: str) -> str:
        """Encrypt a plaintext string and return base64-encoded ciphertext.

        Format: base64(nonce || ciphertext_with_tag)
        The nonce is prepended so decrypt() can extract it.
        """
        nonce = os.urandom(self._NONCE_SIZE)
        ct = self._aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
        return base64.urlsafe_b64encode(nonce + ct).decode("ascii")

    def decrypt(self, token: str) -> str:
        """Decrypt a base64-encoded ciphertext token back to plaintext."""
        raw = base64.urlsafe_b64decode(token)
        nonce = raw[: self._NONCE_SIZE]
        ct = raw[self._NONCE_SIZE :]
        return self._aesgcm.decrypt(nonce, ct, None).decode("utf-8")


# Module-level singleton — initialized lazily on first use
_service: EncryptionService | None = None


def get_encryption_service() -> EncryptionService:
    """Return the module-level EncryptionService singleton.

    Lazily initialized from settings so tests can override the key.
    """
    global _service
    if _service is None:
        from app.config import settings

        _service = EncryptionService(settings.field_encryption_key)
    return _service


def reset_encryption_service() -> None:
    """Reset the singleton (used in tests to inject a test key)."""
    global _service
    _service = None


class EncryptedString(TypeDecorator):
    """SQLAlchemy TypeDecorator that encrypts string values at rest.

    Use this on any column storing PII (account numbers, SSN fragments,
    addresses, etc.).  Values are transparently encrypted on INSERT/UPDATE
    and decrypted on SELECT.

    Handles None gracefully — nullable columns store NULL, not encrypted empty.
    """

    impl = String
    cache_ok = True

    def process_bind_param(self, value: str | None, dialect) -> str | None:
        """Encrypt plaintext before storing in the database."""
        if value is None:
            return None
        return get_encryption_service().encrypt(value)

    def process_result_value(self, value: str | None, dialect) -> str | None:
        """Decrypt ciphertext when reading from the database."""
        if value is None:
            return None
        return get_encryption_service().decrypt(value)
