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

from app.config import settings  # noqa: E402
from app.database import _LazyEngine  # noqa: E402
from app.middleware.auth import JWTAuthMiddleware  # noqa: E402
from app.middleware.correlation import CorrelationIDMiddleware  # noqa: E402
from app.middleware.errors import register_exception_handlers  # noqa: E402
from app.models import Base  # noqa: E402  — triggers model registration
from app.routers import health, letters  # noqa: E402

# Finalize continuum mappings after all models are loaded
from sqlalchemy.orm import configure_mappers  # noqa: E402

configure_mappers()

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown lifecycle for the FastAPI application."""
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

    # --- Middleware (last added = outermost = runs first) ---
    # Execution order: CorrelationID → JWTAuth → CORS → route
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(JWTAuthMiddleware)
    app.add_middleware(CorrelationIDMiddleware)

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

    # Import task modules to register hooks
    import importlib  # noqa: E402

    importlib.import_module("app.tasks.gap_detection")
    importlib.import_module("app.tasks.path_recalculation")
    importlib.import_module("app.tasks.notifications")

    return app


app = create_app()
