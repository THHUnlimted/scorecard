"""Clerk JWT verification middleware and FastAPI dependency.

Validates Bearer tokens against Clerk's JWKS endpoint on every request.
Public paths (health, docs) are exempt. Verified user_id is stored in
request.state.user_id and made available via the get_current_user_id()
dependency.

JWKS keys are cached with a 1-hour TTL via PyJWKClient.
"""

import logging

import jwt
from jwt import PyJWKClient
from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import JSONResponse, Response

logger = logging.getLogger(__name__)

# Paths that do not require JWT authentication
PUBLIC_PATHS = frozenset(
    {
        "/api/v1/health",
        "/api/v1/docs",
        "/api/v1/openapi.json",
        "/docs",
        "/openapi.json",
        "/redoc",
    }
)

# Module-level JWKS client — replaceable for tests via set_jwks_client()
_jwks_client: PyJWKClient | None = None


def get_jwks_client() -> PyJWKClient:
    """Return the cached JWKS client, creating it on first use."""
    global _jwks_client
    if _jwks_client is None:
        from app.config import settings

        _jwks_client = PyJWKClient(
            settings.clerk_jwks_url,
            cache_jwk_set=True,
            lifespan=3600,  # 1-hour cache TTL
        )
    return _jwks_client


def set_jwks_client(client: PyJWKClient | None) -> None:
    """Replace the JWKS client (used in tests to inject a mock)."""
    global _jwks_client
    _jwks_client = client


def _unauthorized_response(request: Request, message: str) -> JSONResponse:
    """Build a structured 401 response matching the global error format.

    Security headers are added directly here because SecurityHeadersMiddleware
    runs after JWTAuthMiddleware — when JWT short-circuits with 401, the
    security headers middleware's call_next never reaches the route.
    """
    cid = getattr(request.state, "correlation_id", "unknown")
    response = JSONResponse(
        status_code=401,
        content={
            "error_code": "UNAUTHORIZED",
            "message": message,
            "correlation_id": cid,
        },
    )
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


class JWTAuthMiddleware(BaseHTTPMiddleware):
    """Middleware that validates Clerk JWT on every non-public request.

    A forgotten dependency cannot bypass auth because this runs at the
    middleware level, before any route handler is invoked.
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Skip auth for public paths and CORS preflight
        if request.url.path in PUBLIC_PATHS or request.method == "OPTIONS":
            return await call_next(request)

        # Extract Bearer token
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return _unauthorized_response(
                request, "Missing or invalid Authorization header"
            )

        token = auth_header[7:]  # Strip "Bearer " prefix

        try:
            jwks_client = get_jwks_client()
            signing_key = jwks_client.get_signing_key_from_jwt(token)
            from app.config import settings

            clerk_issuer = settings.clerk_issuer or None
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                issuer=clerk_issuer,
                options={
                    "verify_aud": False,  # Clerk JWTs may not set audience
                    "verify_iss": bool(clerk_issuer),
                },
            )
            request.state.user_id = payload["sub"]

        except jwt.ExpiredSignatureError:
            return _unauthorized_response(request, "Token has expired")
        except jwt.InvalidTokenError as exc:
            logger.warning("JWT validation failed: %s", exc)
            return _unauthorized_response(request, "Invalid token")
        except Exception:
            logger.exception("Unexpected JWT verification error")
            return _unauthorized_response(request, "Authentication failed")

        return await call_next(request)


def get_current_user_id(request: Request) -> str:
    """FastAPI dependency — returns the verified user_id from JWT.

    The JWTAuthMiddleware must have run before this is called. If
    user_id is missing, something bypassed the middleware (should not
    happen in normal operation).
    """
    user_id = getattr(request.state, "user_id", None)
    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail={
                "error_code": "UNAUTHORIZED",
                "message": "Not authenticated",
            },
        )
    return user_id
