"""Ports (interfaces) the telemetry slice depends on."""

from datetime import datetime
from typing import Protocol

from delfos_api.modules.telemetry.domain import TelemetryRecord


class TelemetryRepositoryPort(Protocol):
    """Persistence for Fonte telemetry rows."""

    async def count_all(self) -> int:
        """Count rows in ``data``."""
        ...

    async def delete_all(self) -> None:
        """Remove all rows."""
        ...

    async def fetch_between(
        self,
        start: datetime,
        end: datetime,
    ) -> list[TelemetryRecord]:
        """Query inclusive window, ordered by timestamp."""
        ...

    async def fetch_keyset_page(
        self,
        *,
        start: datetime,
        end: datetime,
        after: datetime | None,
        limit: int,
    ) -> list[TelemetryRecord]:
        """Return up to ``limit`` rows with ``timestamp > after`` (keyset)."""
        ...
