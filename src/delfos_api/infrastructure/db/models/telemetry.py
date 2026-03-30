"""Fonte `data` table (PDF column names)."""

from datetime import datetime

from sqlalchemy import DateTime, Double
from sqlalchemy.orm import Mapped, mapped_column

from delfos_api.infrastructure.db.models.base import Base


class TelemetryMinute(Base):
    """One row per minute of synthetic telemetry (Fonte)."""

    __tablename__ = "data"

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        primary_key=True,
    )
    wind_speed: Mapped[float] = mapped_column(Double)
    power: Mapped[float] = mapped_column(Double)
    ambient_temprature: Mapped[float] = mapped_column(Double)
