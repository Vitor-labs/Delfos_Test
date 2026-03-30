"""Domain records for telemetry (slice-local, ORM-agnostic)."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class TelemetryRecord:
    """One minute of telemetry aligned with the Fonte schema."""

    timestamp: datetime
    wind_speed: float
    power: float
    ambient_temprature: float
