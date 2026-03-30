"""HTTP schemas for the telemetry slice."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

ALLOWED_METRICS: frozenset[str] = frozenset(
    {"wind_speed", "power", "ambient_temprature"},
)


class TelemetryRowResponse(BaseModel):
    """Telemetry payload with optional keys omitted when not requested."""

    model_config = ConfigDict(extra="forbid")

    timestamp: datetime
    wind_speed: float | None = None
    power: float | None = None
    ambient_temprature: float | None = None


class SeedRequest(BaseModel):
    """Internal seed trigger (PDF interval is fixed server-side)."""

    model_config = ConfigDict(extra="forbid")

    force: bool = False


class SeedResponse(BaseModel):
    """Outcome of an internal seed operation."""

    model_config = ConfigDict(extra="forbid")

    skipped: bool
    rows_inserted: int
    message: str


class BulkRowIn(BaseModel):
    """One row accepted by the internal bulk COPY endpoint."""

    model_config = ConfigDict(extra="forbid")

    timestamp: datetime
    wind_speed: float
    power: float
    ambient_temprature: float


class BulkInsertRequest(BaseModel):
    """Batch payload for high-throughput ingestion (bounded by server settings)."""

    model_config = ConfigDict(extra="forbid")

    rows: list[BulkRowIn] = Field(min_length=1)


class BulkInsertResponse(BaseModel):
    """Result of a bulk COPY ingest."""

    model_config = ConfigDict(extra="forbid")

    inserted: int


class TelemetryPageResponse(BaseModel):
    """Keyset page of telemetry (stable under concurrent inserts)."""

    model_config = ConfigDict(extra="forbid")

    items: list[TelemetryRowResponse]
    next_after: datetime | None = Field(
        description="Pass as `after` on the next request; null when no further pages.",
    )
