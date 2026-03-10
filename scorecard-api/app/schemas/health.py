"""Health check response schema."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    correlation_id: str
    version: str = "0.1.0"
    db: bool = False
    redis: bool = False
