"""Health check routes."""

from fastapi import APIRouter

from delfos_api.modules.health.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Return a static OK payload (orchestrator-friendly)."""
    return HealthResponse(status="ok")
