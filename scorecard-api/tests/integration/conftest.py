"""Fixtures for Docker-based integration tests.

These tests run against real PostgreSQL via docker-compose.
Skip automatically if Docker services are unavailable.

Implements savepoint-per-test isolation: each test runs inside a transaction
with a savepoint, rolled back after the test completes.  This prevents
cross-test data contamination without requiring per-test database truncation.
"""

import base64
import os
import uuid

import pytest
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker


# Use the superuser URL for schema setup, but the app role URL for RLS tests.
# The superuser (scorecard) bypasses all RLS — only scorecard_app is subject
# to row-level security policies.
_PG_SUPERUSER_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://scorecard:scorecard_dev@localhost:5432/scorecard",
)
_PG_APP_URL = os.environ.get(
    "DATABASE_APP_URL",
    "postgresql://scorecard_app:scorecard_app_dev@localhost:5432/scorecard",
)
_PG_URL = _PG_SUPERUSER_URL


def _is_postgres_available() -> bool:
    """Check if a real PostgreSQL instance is reachable."""
    if "sqlite" in _PG_URL:
        return False
    try:
        engine = create_engine(_PG_URL, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        engine.dispose()
        return True
    except Exception:
        return False


def _ensure_app_role() -> bool:
    """Ensure scorecard_app role exists with password for RLS testing."""
    try:
        engine = create_engine(_PG_SUPERUSER_URL, pool_pre_ping=True)
        with engine.begin() as conn:
            conn.execute(text(
                "DO $$ BEGIN "
                "IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'scorecard_app') THEN "
                "CREATE ROLE scorecard_app LOGIN PASSWORD 'scorecard_app_dev'; "
                "END IF; END $$"
            ))
            conn.execute(text("ALTER ROLE scorecard_app WITH LOGIN PASSWORD 'scorecard_app_dev'"))
            conn.execute(text("GRANT CONNECT ON DATABASE scorecard TO scorecard_app"))
            conn.execute(text("GRANT USAGE ON SCHEMA public TO scorecard_app"))
            conn.execute(text(
                "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO scorecard_app"
            ))
            conn.execute(text("GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO scorecard_app"))
        engine.dispose()
        return True
    except Exception:
        return False


_pg_available = _is_postgres_available()
if _pg_available:
    _ensure_app_role()


@pytest.fixture(autouse=True)
def _skip_if_no_docker():
    """Skip all integration tests when Docker PostgreSQL is unavailable."""
    if not _pg_available:
        pytest.skip("Docker PostgreSQL not available — run docker-compose up first")


@pytest.fixture(scope="session")
def docker_engine():
    """Create a SQLAlchemy engine connected to the Docker PostgreSQL (superuser)."""
    if not _pg_available:
        pytest.skip("Docker PostgreSQL not available")
    engine = create_engine(_PG_SUPERUSER_URL, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def docker_app_engine():
    """Engine connected as scorecard_app (non-superuser, subject to RLS)."""
    if not _pg_available:
        pytest.skip("Docker PostgreSQL not available")
    engine = create_engine(_PG_APP_URL, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def docker_session_factory(docker_app_engine):
    """Session factory bound to the app role (subject to RLS)."""
    return sessionmaker(bind=docker_app_engine, autocommit=False, autoflush=False)


@pytest.fixture()
def docker_db(docker_session_factory):
    """Yield a DB session with savepoint-per-test isolation.

    Pattern: begin outer transaction -> create savepoint -> yield session
    -> rollback to savepoint on teardown -> rollback outer transaction.

    This ensures each test sees a clean database state without requiring
    TRUNCATE or per-test database recreation.
    """
    session: Session = docker_session_factory()
    session.begin()
    # Create a savepoint
    session.begin_nested()

    # When the session commits, we want to restart the savepoint
    # instead of actually committing the outer transaction
    @event.listens_for(session, "after_transaction_end")
    def restart_savepoint(session, transaction):
        if transaction.nested and not transaction._parent.nested:
            session.begin_nested()

    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture()
def rls_session_pair(docker_session_factory):
    """Yield two DB sessions with different RLS user contexts.

    User A and User B each get their own session with RLS set,
    so tests can verify cross-user isolation at the real database level.
    Both sessions are rolled back after the test.
    """
    user_a_id = f"integ_user_a_{uuid.uuid4().hex[:8]}"
    user_b_id = f"integ_user_b_{uuid.uuid4().hex[:8]}"

    session_a = docker_session_factory()
    session_b = docker_session_factory()

    try:
        session_a.begin()
        session_b.begin()
        session_a.execute(
            text("SET LOCAL app.current_user_id = :uid"), {"uid": user_a_id}
        )
        session_b.execute(
            text("SET LOCAL app.current_user_id = :uid"), {"uid": user_b_id}
        )
        yield session_a, session_b, user_a_id, user_b_id
    finally:
        session_a.rollback()
        session_a.close()
        session_b.rollback()
        session_b.close()


@pytest.fixture()
def encryption_key():
    """Provide a test encryption key and ensure it's set in the environment."""
    key = base64.urlsafe_b64encode(os.urandom(32)).decode()
    old_key = os.environ.get("FIELD_ENCRYPTION_KEY")
    os.environ["FIELD_ENCRYPTION_KEY"] = key

    # Reset the encryption service singleton so it picks up the new key
    from app.services.encryption import reset_encryption_service
    reset_encryption_service()

    yield key

    if old_key is not None:
        os.environ["FIELD_ENCRYPTION_KEY"] = old_key
    else:
        os.environ.pop("FIELD_ENCRYPTION_KEY", None)
    reset_encryption_service()
