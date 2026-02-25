"""Global exception handlers for structured error responses.

Financial operations must never return generic 500 errors.  Every error
includes a stable error_code, human-readable message, and the request's
correlation_id.

If ``exc.detail`` is a dict, it is passed through as the JSON body with
``correlation_id`` injected.  This allows routers to raise
``HTTPException(status_code=422, detail={"error_code": ..., "message": ...})``
and get a consistent structured response without bypassing the global handler.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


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
            "detail": {"errors": exc.errors()},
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
