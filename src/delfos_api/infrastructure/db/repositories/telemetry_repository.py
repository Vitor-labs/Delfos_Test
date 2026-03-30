"""SQLAlchemy implementation of telemetry persistence (Fonte)."""

from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from delfos_api.infrastructure.db.models.telemetry import TelemetryMinute
from delfos_api.modules.telemetry.domain import TelemetryRecord
from delfos_api.modules.telemetry.ports import TelemetryRepositoryPort


def _to_records(rows: list[TelemetryMinute]) -> list[TelemetryRecord]:
    return [
        TelemetryRecord(
            timestamp=row.timestamp,
            wind_speed=row.wind_speed,
            power=row.power,
            ambient_temprature=row.ambient_temprature,
        )
        for row in rows
    ]


class TelemetryRepository(TelemetryRepositoryPort):
    """Async repository for ``data`` rows."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def count_all(self) -> int:
        """Return total row count in ``data``."""
        result = await self._session.scalar(
            select(func.count()).select_from(TelemetryMinute),
        )
        return int(result or 0)

    async def delete_all(self) -> None:
        """Delete every row in ``data``."""
        await self._session.execute(delete(TelemetryMinute))

    async def fetch_between(
        self,
        start: datetime,
        end: datetime,
    ) -> list[TelemetryRecord]:
        """Return rows with ``start <= timestamp <= end`` ordered by time."""
        stmt = (
            select(TelemetryMinute)
            .where(
                TelemetryMinute.timestamp >= start,
                TelemetryMinute.timestamp <= end,
            )
            .order_by(TelemetryMinute.timestamp)
        )
        result = await self._session.scalars(stmt)
        return _to_records(list(result.all()))

    async def fetch_keyset_page(
        self,
        *,
        start: datetime,
        end: datetime,
        after: datetime | None,
        limit: int,
    ) -> list[TelemetryRecord]:
        """Keyset page on primary key ``timestamp`` (O(1) vs offset)."""
        stmt = select(TelemetryMinute).where(
            TelemetryMinute.timestamp >= start,
            TelemetryMinute.timestamp <= end,
        )
        if after is not None:
            stmt = stmt.where(TelemetryMinute.timestamp > after)
        stmt = stmt.order_by(TelemetryMinute.timestamp.asc()).limit(limit)
        result = await self._session.scalars(stmt)
        return _to_records(list(result.all()))
