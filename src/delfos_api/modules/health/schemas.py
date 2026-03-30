"""HTTP schemas for lightweight health checks."""

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    """Minimal liveness payload."""

    model_config = ConfigDict(extra="forbid")

    status: str = Field(description="Service status label.")
