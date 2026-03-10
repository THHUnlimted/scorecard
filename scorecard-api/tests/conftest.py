"""Shared test fixtures for scorecard-api tests.

Provides a FastAPI TestClient, JWT auth helpers for testing, and when a
live database is available, a scoped DB session for integration tests.
"""

import base64
import os
import time

# Set test env vars BEFORE any app code is imported (module-level).
# This ensures the lazy engine in database.py sees SQLite, not PostgreSQL.
os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("CLERK_JWKS_URL", "https://test.clerk.accounts.dev/.well-known/jwks.json")
os.environ.setdefault("CLERK_ISSUER", "")
os.environ.setdefault("ADMIN_USER_IDS", "admin_user_1,admin_user_2")
os.environ.setdefault("ALLOW_DEV_AUTH", "true")
if not os.environ.get("FIELD_ENCRYPTION_KEY"):
    os.environ["FIELD_ENCRYPTION_KEY"] = base64.urlsafe_b64encode(
        os.urandom(32)
    ).decode()

# Register JSONB -> JSON compilation for SQLite so that in-memory DB
# tests can create tables that use PostgreSQL JSONB columns.
from sqlalchemy.dialects.postgresql import JSONB  # noqa: E402
from sqlalchemy.ext.compiler import compiles  # noqa: E402


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(type_, compiler, **kw):
    return "JSON"


import jwt as pyjwt  # noqa: E402
import pytest  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

# ---------------------------------------------------------------------------
# Test JWT infrastructure
# ---------------------------------------------------------------------------

# RSA key pair generated once per test session
_TEST_PRIVATE_KEY = rsa.generate_private_key(
    public_exponent=65537,
    key_size=2048,
)
_TEST_PUBLIC_KEY = _TEST_PRIVATE_KEY.public_key()


class _MockSigningKey:
    """Mimics the PyJWK object returned by PyJWKClient."""

    def __init__(self, key):
        self.key = key


class MockJWKSClient:
    """Test replacement for PyJWKClient — returns the test RSA public key."""

    def get_signing_key_from_jwt(self, token):
        return _MockSigningKey(_TEST_PUBLIC_KEY)


def create_test_token(user_id: str, expired: bool = False) -> str:
    """Create a JWT signed with the test private key.

    Args:
        user_id: The ``sub`` claim value (Clerk user ID).
        expired: If True, the token's ``exp`` is set in the past.
    """
    now = int(time.time())
    payload = {
        "sub": user_id,
        "iss": "https://test.clerk.accounts.dev",
        "iat": now,
        "exp": now + (-3600 if expired else 3600),
    }
    return pyjwt.encode(
        payload,
        _TEST_PRIVATE_KEY,
        algorithm="RS256",
        headers={"kid": "test-key-id"},
    )


def auth_headers_for(user_id: str) -> dict:
    """Return Authorization headers with a valid test JWT for the given user."""
    return {"Authorization": f"Bearer {create_test_token(user_id)}"}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def app():
    """Create the FastAPI app for testing."""
    from app.main import create_app

    application = create_app()

    # Replace the JWKS client with our mock so JWT verification
    # uses the test RSA key pair instead of hitting Clerk's servers
    from app.middleware.auth import set_jwks_client

    set_jwks_client(MockJWKSClient())

    # Drop + recreate tables on the test engine (SQLite) to eliminate
    # stale schema from a previous test.db on disk
    from app.database import get_engine
    from app.models.base import Base

    Base.metadata.drop_all(get_engine())
    Base.metadata.create_all(get_engine())

    return application


@pytest.fixture(scope="session")
def client(app):
    """HTTP test client bound to the app."""
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def db_session():
    """Yield a live DB session for integration tests.

    Skips if DATABASE_URL points to SQLite (unit-test default).
    For full RLS/audit tests, run with a real Postgres via docker-compose.
    """
    from app.config import settings

    if "sqlite" in settings.database_url:
        pytest.skip("Requires PostgreSQL — run docker-compose up first")

    from app.database import get_session_local

    session = get_session_local()()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
