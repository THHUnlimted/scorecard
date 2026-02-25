"""Shared test fixtures for scorecard-api tests.

Provides a FastAPI TestClient and, when a live database is available,
a scoped DB session for integration tests.
"""

import base64
import os

# Set test env vars BEFORE any app code is imported (module-level).
# This ensures the lazy engine in database.py sees SQLite, not PostgreSQL.
os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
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


import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def app():
    """Create the FastAPI app for testing."""
    from app.main import create_app

    application = create_app()

    # Create tables on the test engine (SQLite) so endpoint tests work
    from app.database import get_engine
    from app.models.base import Base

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
