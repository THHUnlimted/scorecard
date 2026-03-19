"""Global exception handlers and CORS-safe error middleware.

Financial operations must never return generic 500 errors.  Every error
includes a stable error_code, human-readable message, and the request's
correlation_id.

If ``exc.detail`` is a dict, it is passed through as the JSON body with
``correlation_id`` injected.  This allows routers to raise
``HTTPException(status_code=422, detail={"error_code": ..., "message": ...})``
and get a consistent structured response without bypassing the global handler.

``CORSSafeExceptionMiddleware`` is a raw ASGI middleware that catches any
exception propagating from inner middleware (e.g. CorrelationID, JWTAuth)
before it reaches CORSMiddleware.  Without this, an unhandled middleware
exception produces a bare 500 that never passes through
``CORSMiddleware.process_response()``, so the browser rejects it as a CORS
error — masking the real problem.
"""

import json
import logging
import traceback
import uuid

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class CORSSafeExceptionMiddleware:
    """Raw ASGI middleware that catches exceptions from inner middleware.

    Placed INSIDE CORSMiddleware but OUTSIDE all other middleware so that
    any unhandled exception is converted to a structured JSON 500 response
    *before* CORS headers are applied by the outer CORSMiddleware.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        try:
            await self.app(scope, receive, send)
        except Exception as exc:
            # Extract correlation_id if the inner middleware set it
            correlation_id = "unknown"
            if "state" in scope:
                correlation_id = scope["state"].get("correlation_id", "unknown")
            if correlation_id == "unknown":
                correlation_id = str(uuid.uuid4())

            logger.exception(
                "Unhandled middleware exception [correlation_id=%s]",
                correlation_id,
            )

            body = json.dumps({
                "error_code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred. Reference this correlation_id when contacting support.",
                "correlation_id": correlation_id,
            }).encode("utf-8")

            await send({
                "type": "http.response.start",
                "status": 500,
                "headers": [
                    [b"content-type", b"application/json"],
                    [b"content-length", str(len(body)).encode()],
                ],
            })
            await send({
                "type": "http.response.body",
                "body": body,
            })


def _correlation_id(request: Request) -> str:
    return getattr(request.state, "correlation_id", "unknown")


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    cid = _correlation_id(request)

    # If detail is already a structured dict, pass it through with
    # correlation_id injected — this lets routers raise HTTPException
    # with structured payloads instead of using JSONResponse directly.
    if isinstance(exc.detail, dict):
        body = {**exc.detail, "correlation_id": cid}
        return JSONResponse(status_code=exc.status_code, content=body)

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error_code": f"HTTP_{exc.status_code}",
            "message": str(exc.detail),
            "correlation_id": cid,
        },
    )


def _sanitize_errors(errors: list[dict]) -> list[dict]:
    """Make Pydantic v2 error dicts JSON-serializable.

    Pydantic v2 can embed raw exception objects in ``ctx.error`` which
    ``json.dumps`` cannot handle.  Convert them to strings.
    """
    sanitized = []
    for err in errors:
        err = dict(err)
        ctx = err.get("ctx")
        if ctx and isinstance(ctx, dict):
            ctx = {
                k: str(v) if not isinstance(v, (str, int, float, bool, type(None), list, dict)) else v
                for k, v in ctx.items()
            }
            err["ctx"] = ctx
        sanitized.append(err)
    return sanitized


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    cid = _correlation_id(request)
    return JSONResponse(
        status_code=422,
        content={
            "error_code": "VALIDATION_ERROR",
            "message": "Request validation failed",
            "correlation_id": cid,
            "detail": {"errors": _sanitize_errors(exc.errors())},
        },
    )


async def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    cid = _correlation_id(request)
    logger.exception("Unhandled exception [correlation_id=%s]", cid)
    return JSONResponse(
        status_code=500,
        content={
            "error_code": "INTERNAL_ERROR",
            "message": "An unexpected error occurred. Reference this correlation_id when contacting support.",
            "correlation_id": cid,
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach all structured error handlers to the FastAPI app."""
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
