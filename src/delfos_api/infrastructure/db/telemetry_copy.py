"""High-throughput writes: PostgreSQL COPY via asyncpg (SQLAlchemy raw connection)."""

from collections.abc import Sequence

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

DATA_TABLE = "data"
DATA_COLUMNS: tuple[str, ...] = (
    "timestamp",
    "wind_speed",
    "power",
    "ambient_temprature",
)


def dict_rows_to_tuples(rows: Sequence[dict[str, object]]) -> list[tuple[object, ...]]:
    """Map ORM-shaped dicts to COPY row tuples (column order fixed)."""
    return [
        (
            r["timestamp"],
            r["wind_speed"],
            r["power"],
            r["ambient_temprature"],
        )
        for r in rows
    ]


async def _copy_batch_on_connection(
    conn: AsyncConnection, batch: Sequence[tuple[object, ...]]
) -> None:
    """Run COPY for one batch using the underlying asyncpg connection."""
    if not batch:
        return
    if (pg_conn := (await conn.get_raw_connection()).driver_connection) is None:
        raise RuntimeError("Async driver connection is not available for COPY")
    await pg_conn.copy_records_to_table(
        DATA_TABLE, records=list(batch), columns=list(DATA_COLUMNS)
    )


async def copy_telemetry_tuples_batched(
    engine: AsyncEngine,
    *,
    tuples_rows: Sequence[tuple[object, ...]],
    batch_size: int,
    delete_all_first: bool,
) -> None:
    """COPY rows in batches inside a single DB transaction.

    Uses asyncpg's binary COPY path for minimal round-trips. Optional
    ``DELETE FROM data`` runs in the same transaction when loading replaces
    the full table (seed with ``force``).
    """
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1")

    rows_list = list(tuples_rows)
    async with engine.begin() as conn:
        if delete_all_first:
            await conn.execute(text(f'DELETE FROM "{DATA_TABLE}"'))
        for i in range(0, len(rows_list), batch_size):
            await _copy_batch_on_connection(conn, rows_list[i : i + batch_size])
