"""Health check endpoint — /api/v1/health."""

from fastapi import APIRouter, Request

from app.schemas.health import HealthResponse

router = APIRouter(prefix="/api/v1", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(request: Request) -> HealthResponse:
    """Returns service health and the request's correlation_id."""
    return HealthResponse(
        status="ok",
        correlation_id=request.state.correlation_id,
    )
