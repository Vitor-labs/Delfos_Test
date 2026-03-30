"""Application service: telemetry queries, streaming reads, COPY bulk writes."""

from __future__ import annotations

import json
import random
from collections.abc import AsyncIterator, Iterable
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from delfos_api.core.config import AppSettings
from delfos_api.infrastructure.db.models.telemetry import TelemetryMinute
from delfos_api.infrastructure.db.telemetry_copy import (
    copy_telemetry_tuples_batched,
    dict_rows_to_tuples,
)
from delfos_api.modules.telemetry.domain import TelemetryRecord
from delfos_api.modules.telemetry.ports import TelemetryRepositoryPort
from delfos_api.modules.telemetry.schemas import (
    ALLOWED_METRICS,
    BulkInsertResponse,
    BulkRowIn,
    SeedResponse,
    TelemetryPageResponse,
    TelemetryRowResponse,
)

# PDF-aligned synthetic window (UTC, end-exclusive), documented for delivery.
SEED_INTERVAL_START = datetime(2025, 1, 1, tzinfo=UTC)
SEED_INTERVAL_DAYS = 10


class TelemetryService:
    """Coordinates telemetry use cases (ORM reads, COPY writes, streaming export)."""

    def __init__(
        self,
        repository: TelemetryRepositoryPort,
        engine: AsyncEngine,
        settings: AppSettings,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        self._repo = repository
        self._engine = engine
        self._settings = settings
        self._session_factory = session_factory

    @staticmethod
    def _build_seed_rows() -> list[dict[str, object]]:
        """Generate 1-minute rows for the fixed PDF window."""
        end = SEED_INTERVAL_START + timedelta(days=SEED_INTERVAL_DAYS)
        rows: list[dict[str, object]] = []
        ts = SEED_INTERVAL_START
        step = timedelta(minutes=1)
        while ts < end:
            rows.append(
                {
                    "timestamp": ts,
                    "wind_speed": random.uniform(0.0, 30.0),
                    "power": random.uniform(0.0, 5000.0),
                    "ambient_temprature": random.uniform(-10.0, 45.0),
                },
            )
            ts += step
        return rows

    @staticmethod
    def _record_to_response(
        row: TelemetryRecord,
        variables: Iterable[str],
    ) -> TelemetryRowResponse:
        payload: dict[str, object] = {"timestamp": row.timestamp}
        if "wind_speed" in variables:
            payload["wind_speed"] = row.wind_speed
        if "power" in variables:
            payload["power"] = row.power
        if "ambient_temprature" in variables:
            payload["ambient_temprature"] = row.ambient_temprature
        return TelemetryRowResponse.model_validate(payload)

    async def query_data(
        self,
        *,
        start: datetime,
        end: datetime,
        variables: list[str],
    ) -> list[TelemetryRowResponse]:
        """Return telemetry in ``[start, end]`` projected to requested metrics."""
        rows = await self._repo.fetch_between(start, end)
        return [self._record_to_response(r, variables) for r in rows]

    async def seed(self, *, force: bool) -> SeedResponse:
        """Load synthetic data with batched COPY (single transaction when writing)."""
        count = await self._repo.count_all()
        if count > 0 and not force:
            return SeedResponse(
                skipped=True,
                rows_inserted=0,
                message=(
                    f"Fonte `data` already has {count} rows; "
                    "skipping seed (pass force=true to truncate and reseed)."
                ),
            )
        rows = self._build_seed_rows()
        tuples = dict_rows_to_tuples(rows)
        await copy_telemetry_tuples_batched(
            self._engine,
            tuples_rows=tuples,
            batch_size=self._settings.telemetry_copy_batch_size,
            delete_all_first=force and count > 0,
        )
        end_exclusive = SEED_INTERVAL_START + timedelta(days=SEED_INTERVAL_DAYS)
        return SeedResponse(
            skipped=False,
            rows_inserted=len(rows),
            message=(
                f"Seeded {len(rows)} rows via COPY "
                f"(batch_size={self._settings.telemetry_copy_batch_size}) "
                f"from {SEED_INTERVAL_START.isoformat()} "
                f"to {end_exclusive.isoformat()} (end exclusive), "
                f"{SEED_INTERVAL_DAYS} days at 1-minute resolution."
            ),
        )

    async def bulk_insert(self, rows: list[BulkRowIn]) -> BulkInsertResponse:
        """Append many validated rows using batched COPY (one transaction)."""
        dicts = [r.model_dump() for r in rows]
        tuples = dict_rows_to_tuples(dicts)
        await copy_telemetry_tuples_batched(
            self._engine,
            tuples_rows=tuples,
            batch_size=self._settings.telemetry_copy_batch_size,
            delete_all_first=False,
        )
        return BulkInsertResponse(inserted=len(rows))

    async def page_keyset(
        self,
        *,
        start: datetime,
        end: datetime,
        after: datetime | None,
        limit: int,
        variables: list[str],
    ) -> TelemetryPageResponse:
        """Keyset page: fetch ``limit + 1`` to detect a following page."""
        fetch_limit = limit + 1
        rows = await self._repo.fetch_keyset_page(
            start=start,
            end=end,
            after=after,
            limit=fetch_limit,
        )
        if len(rows) > limit:
            page = rows[:limit]
            next_after = page[-1].timestamp
        else:
            page = rows
            next_after = None
        items = [self._record_to_response(r, variables) for r in page]
        return TelemetryPageResponse(items=items, next_after=next_after)

    async def iter_ndjson(
        self,
        *,
        start: datetime,
        end: datetime,
        variables: list[str],
    ) -> AsyncIterator[bytes]:
        """Stream NDJSON lines with server-side chunked ORM fetch (bounded memory)."""
        var_set = frozenset(variables)
        yield_per = self._settings.telemetry_stream_yield_per
        stmt = (
            select(TelemetryMinute)
            .where(
                TelemetryMinute.timestamp >= start,
                TelemetryMinute.timestamp <= end,
            )
            .order_by(TelemetryMinute.timestamp)
            .execution_options(yield_per=yield_per)
        )

        async with self._session_factory() as session:
            stream = await session.stream_scalars(stmt)
            async for row in stream:
                rec = TelemetryRecord(
                    timestamp=row.timestamp,
                    wind_speed=row.wind_speed,
                    power=row.power,
                    ambient_temprature=row.ambient_temprature,
                )
                payload: dict[str, object] = {
                    "timestamp": rec.timestamp.isoformat().replace("+00:00", "Z"),
                }
                if "wind_speed" in var_set:
                    payload["wind_speed"] = rec.wind_speed
                if "power" in var_set:
                    payload["power"] = rec.power
                if "ambient_temprature" in var_set:
                    payload["ambient_temprature"] = rec.ambient_temprature
                line = json.dumps(payload, separators=(",", ":")) + "\n"
                yield line.encode("utf-8")

    def default_variables(self) -> list[str]:
        """Default metric set when the client omits explicit variables."""
        return sorted(ALLOWED_METRICS)

    @property
    def settings(self) -> AppSettings:
        """Expose tuning knobs for route-level validation."""
        return self._settings
