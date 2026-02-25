"""Structured error response schemas.

Every API error returns a stable error code, human-readable message,
and the request's correlation_id for tracing.
"""

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Standard error envelope returned by all API error responses."""

    error_code: str
    message: str
    correlation_id: str
    detail: dict | None = None
