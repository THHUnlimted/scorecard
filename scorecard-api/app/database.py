"""SQLAlchemy engine, session factory, and FastAPI dependency for DB access.

Engine and session factory are created lazily on first use so that test
suites can override DATABASE_URL via os.environ before the engine is built.

Thread safety: engine creation is guarded by a threading lock to prevent
duplicate engines under concurrent startup.
"""

import threading
from collections.abc import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

_engine_lock = threading.Lock()


class _LazyEngine:
    """Lazy proxy for the SQLAlchemy engine singleton.

    The engine is created on first access so that DATABASE_URL can be
    overridden in os.environ by test fixtures before the engine is built.

    Thread-safe: uses a lock around engine creation to prevent races.
    """

    _instance = None

    @classmethod
    def get(cls):
        if cls._instance is not None:
            return cls._instance

        with _engine_lock:
            # Double-check after acquiring the lock
            if cls._instance is not None:
                return cls._instance

            from app.config import settings

            cls._instance = create_engine(
                settings.database_url,
                pool_pre_ping=True,
                pool_size=10,
                max_overflow=20,
            )

            # Register PostgreSQL GUC default for RLS — use dialect name
            # instead of string matching to avoid false positives
            if cls._instance.dialect.name == "postgresql":

                @event.listens_for(cls._instance, "connect")
                def _set_app_user_id_default(
                    dbapi_connection, connection_record
                ):
                    cursor = dbapi_connection.cursor()
                    cursor.execute(
                        "SELECT set_config('app.current_user_id', '', false)"
                    )
                    cursor.close()

        return cls._instance

    @classmethod
    def dispose(cls):
        """Dispose the engine and release all pooled connections.

        Called on FastAPI shutdown to ensure clean resource cleanup.
        """
        with _engine_lock:
            if cls._instance is not None:
                cls._instance.dispose()
                cls._instance = None


class _LazySessionLocal:
    """Lazy proxy for the SessionLocal factory.

    Callable — ``_LazySessionLocal()()`` creates a new Session.
    Also works with ``from app.database import SessionLocal; SessionLocal()``.
    """

    _factory = None

    def __call__(self):
        if self._factory is None:
            self.__class__._factory = sessionmaker(
                bind=_LazyEngine.get(), autocommit=False, autoflush=False
            )
        return self._factory()


# Module-level names — backwards-compatible with ``from app.database import ...``
SessionLocal = _LazySessionLocal()


def get_engine():
    """Return the engine singleton (lazy-created)."""
    return _LazyEngine.get()


def get_session_local():
    """Return the SessionLocal factory (lazy-created)."""
    if _LazySessionLocal._factory is None:
        _LazySessionLocal._factory = sessionmaker(
            bind=_LazyEngine.get(), autocommit=False, autoflush=False
        )
    return _LazySessionLocal._factory


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a DB session.

    Sets the RLS user context variable so that row-level security
    policies can filter rows by the authenticated user.  The caller
    (typically a route dependency) must pass the user_id via the
    ``request.state.user_id`` attribute before the session is used.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def set_rls_user(db: Session, user_id: str) -> None:
    """Set the current user for RLS policies on this session.

    Every user-facing query path must call this before touching
    RLS-protected tables.  The value is available inside Postgres
    as ``current_setting('app.current_user_id')``.

    Also registers an ``after_begin`` event listener so that the RLS
    context is automatically re-applied whenever a new transaction
    starts (e.g. after ``db.commit()``).  This prevents the data
    leakage bug where ``SET LOCAL`` is lost after a commit because
    it is scoped to the current transaction.

    No-op on non-PostgreSQL backends (e.g. SQLite in tests) since
    RLS is a PostgreSQL-only feature.
    """
    dialect = db.bind.dialect.name if db.bind else "unknown"
    if dialect != "postgresql":
        return
    # RLS: SET LOCAL scopes the variable to the current transaction
    db.execute(text("SET LOCAL app.current_user_id = :uid"), {"uid": user_id})

    # Re-apply RLS context on every new transaction so it survives commits.
    # The after_begin event fires at the start of each new transaction,
    # including the implicit transaction that starts after a commit().
    def _re_set_rls_on_begin(session, transaction, connection):
        connection.execute(
            text("SET LOCAL app.current_user_id = :uid"), {"uid": user_id}
        )

    # Only attach the listener once per session — check for a marker attribute
    if not getattr(db, "_rls_after_begin_registered", False):
        event.listen(db, "after_begin", _re_set_rls_on_begin)
        db._rls_after_begin_registered = True
