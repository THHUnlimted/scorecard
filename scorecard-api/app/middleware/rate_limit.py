"""Rate limiting middleware using slowapi.

Tiers:
- Default: 60/minute per user
- AI endpoints (simulation, path generation, diagnostic refresh): 10/minute
- Admin endpoints: 30/minute
- Health check: exempt
"""

import logging

from fastapi import Request, Response
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)

AI_LIMIT = "10/minute"
ADMIN_LIMIT = "30/minute"
DEFAULT_LIMIT = "60/minute"


def _get_user_id_or_ip(request: Request) -> str:
    """Extract user identity for rate limiting.

    Uses JWT user_id if available (set by JWTAuthMiddleware),
    falls back to client IP for unauthenticated requests.
    """
    user_id = getattr(request.state, "user_id", None)
    if user_id:
        return user_id
    return request.client.host if request.client else "unknown"


limiter = Limiter(
    key_func=_get_user_id_or_ip,
    default_limits=[DEFAULT_LIMIT],
)


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> Response:
    """Return standard error format on 429 with Retry-After header."""
    logger.warning(
        "Rate limit exceeded for %s on %s",
        _get_user_id_or_ip(request),
        request.url.path,
    )
    response = JSONResponse(
        status_code=429,
        content={
            "error_code": "RATE_LIMIT_EXCEEDED",
            "message": "Too many requests. Please try again later.",
        },
    )
    # Inject Retry-After and X-RateLimit-* headers via slowapi if available
    view_rate_limit = getattr(request.state, "view_rate_limit", None)
    if view_rate_limit:
        response = request.app.state.limiter._inject_headers(
            response, view_rate_limit
        )
    # Always set Retry-After as a fallback (60 seconds)
    if "Retry-After" not in response.headers:
        response.headers["Retry-After"] = "60"
    return response
