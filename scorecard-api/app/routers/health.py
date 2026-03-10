"""Health check endpoint — /api/v1/health."""

import logging

import redis
from fastapi import APIRouter, Request
from sqlalchemy import text

from app.config import settings
from app.database import SessionLocal
from app.middleware.rate_limit import limiter
from app.schemas.health import HealthResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["health"])


@router.get("/health", response_model=HealthResponse)
@limiter.exempt
def health_check(request: Request) -> HealthResponse:
    """Returns service health with DB and Redis connectivity checks."""
    db_ok = False
    redis_ok = False

    # DB check
    try:
        session = SessionLocal()
        try:
            session.execute(text("SELECT 1"))
            db_ok = True
        finally:
            session.close()
    except Exception:
        logger.warning("Health check: database unreachable")

    # Redis check
    try:
        r = redis.from_url(settings.redis_url, socket_connect_timeout=2)
        r.ping()
        redis_ok = True
    except Exception:
        logger.warning("Health check: Redis unreachable")

    status = "healthy" if db_ok and redis_ok else "degraded"

    return HealthResponse(
        status=status,
        correlation_id=request.state.correlation_id,
        db=db_ok,
        redis=redis_ok,
    )
