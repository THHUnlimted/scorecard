"""FastAPI application factory.

Creates the app with CORS, correlation ID middleware, structured error
handlers, and all v1 routers.

Uses a lifespan context manager to dispose the engine on shutdown.
"""

import logging
from contextlib import asynccontextmanager

import sqlalchemy_continuum
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Initialize sqlalchemy-continuum BEFORE models are imported
# so that versioned tables (_version suffix) are created alongside
# the primary tables during migration.
sqlalchemy_continuum.make_versioned(user_cls=None)

from slowapi import _rate_limit_exceeded_handler as _slowapi_default_handler  # noqa: E402
from slowapi.errors import RateLimitExceeded  # noqa: E402
from slowapi.middleware import SlowAPIMiddleware  # noqa: E402

from app.config import settings  # noqa: E402
from app.database import _LazyEngine  # noqa: E402
from app.middleware.auth import JWTAuthMiddleware  # noqa: E402
from app.middleware.correlation import CorrelationIDMiddleware  # noqa: E402
from app.middleware.errors import CORSSafeExceptionMiddleware, register_exception_handlers  # noqa: E402
from app.middleware.rate_limit import limiter, rate_limit_exceeded_handler  # noqa: E402
from app.middleware.security_headers import SecurityHeadersMiddleware  # noqa: E402
from app.models import Base  # noqa: E402  — triggers model registration
from app.routers import health, letters  # noqa: E402

# Finalize continuum mappings after all models are loaded
from sqlalchemy.orm import configure_mappers  # noqa: E402

configure_mappers()

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
# Silence noisy multipart parser debug logs during file uploads
logging.getLogger("python_multipart.multipart").setLevel(logging.WARNING)


logger = logging.getLogger(__name__)


def _validate_production_config() -> None:
    """Validate critical production configuration on startup.

    Checks that DATABASE_URL uses the non-superuser role and that
    CLERK_ISSUER is set when allow_dev_auth is False (production).
    """
    db_url = settings.database_url

    # Check for superuser role in DATABASE_URL.
    # Positive check: production must use scorecard_app role.
    # SQLite (test) and scorecard_app URLs pass through cleanly.
    is_postgres = db_url.startswith("postgresql")
    uses_app_role = "://scorecard_app:" in db_url
    if is_postgres and not uses_app_role:
        if not settings.allow_dev_auth:
            raise RuntimeError(
                "DATABASE_URL must use scorecard_app role in production "
                "(superuser bypasses all RLS policies)"
            )
        logger.warning(
            "DATABASE_URL does not use scorecard_app role — "
            "acceptable for local dev but unsafe for production"
        )

    # Check for blank Clerk issuer
    if not settings.clerk_issuer:
        if not settings.allow_dev_auth:
            raise RuntimeError(
                "CLERK_ISSUER must be set in production "
                "(JWT verification requires an issuer)"
            )
        logger.warning(
            "CLERK_ISSUER is blank — "
            "acceptable for local dev but required in production"
        )


def _auto_seed_products() -> None:
    """Seed the products table if empty. Non-fatal — logs errors but doesn't prevent startup."""
    try:
        from app.database import get_session_local
        from app.services.product_seed import seed_products

        SessionLocal = get_session_local()
        db = SessionLocal()
        try:
            result = seed_products(db)
            if result.total > 0:
                logger.info("Products table empty — seeded %d products", result.total)
            if result.errors:
                logger.warning("Product seed errors: %s", result.errors)
        finally:
            db.close()
    except Exception:
        logger.exception("Auto-seed failed (non-fatal) — products can be seeded via admin API")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown lifecycle for the FastAPI application."""
    _validate_production_config()
    _auto_seed_products()
    logger.info("CORS origins: %s", settings.cors_origin_list)
    yield
    # Dispose engine on shutdown to release all pooled connections
    _LazyEngine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Scorecard API",
        version="0.1.0",
        docs_url="/api/v1/docs",
        openapi_url="/api/v1/openapi.json",
        lifespan=lifespan,
    )

    # --- Rate limiter state ---
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

    # --- Middleware (last added = outermost = runs first) ---
    # Execution order: CORS → CORSSafe → CorrelationID → JWTAuth → SecurityHeaders → SlowAPI → route
    # CORS must be outermost so it adds Access-Control-Allow-Origin to ALL
    # responses, including 401s from JWTAuthMiddleware. If CORS is inner to
    # JWTAuth, short-circuited 401 responses bypass CORSMiddleware and the
    # browser rejects them as CORS errors.
    # CORSSafeExceptionMiddleware sits inside CORS but outside everything else
    # so that any middleware exception becomes a structured JSON 500 *before*
    # CORSMiddleware adds Access-Control-Allow-Origin headers.
    app.add_middleware(SlowAPIMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(JWTAuthMiddleware)
    app.add_middleware(CorrelationIDMiddleware)
    app.add_middleware(CORSSafeExceptionMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # --- Exception handlers ---
    register_exception_handlers(app)

    # --- Routers ---
    app.include_router(health.router)
    app.include_router(letters.router)

    # Import workflow router here (after models are registered)
    from app.routers import workflow  # noqa: E402

    app.include_router(workflow.router)

    # Step 2e: gaps router + hook registration
    from app.routers import gaps  # noqa: E402

    app.include_router(gaps.router)

    # Step 3b: user profiles, accounts, scores, simulation
    from app.routers import users, accounts, scores, simulation  # noqa: E402

    app.include_router(users.router)
    app.include_router(accounts.router)
    app.include_router(scores.router)
    app.include_router(simulation.router)

    # Step 3c: credit improvement paths
    from app.routers import paths  # noqa: E402

    app.include_router(paths.router)

    # Step 4a: products catalog
    from app.routers import products  # noqa: E402

    app.include_router(products.public_router)
    app.include_router(products.admin_router)

    # Step 4b: credit diagnostic
    from app.routers import diagnostic  # noqa: E402

    app.include_router(diagnostic.router)

    # Step 4e: notifications
    from app.routers import notifications  # noqa: E402

    app.include_router(notifications.router)

    # Step 4f: outcome tracking
    from app.routers import outcomes  # noqa: E402

    app.include_router(outcomes.router)

    # Phase 6: credit report upload/import
    from app.routers import report_import  # noqa: E402

    app.include_router(report_import.router)

    # Import task modules to register hooks
    import importlib  # noqa: E402

    importlib.import_module("app.tasks.gap_detection")
    importlib.import_module("app.tasks.path_recalculation")
    importlib.import_module("app.tasks.notifications")

    return app


app = create_app()
