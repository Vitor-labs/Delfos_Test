"""Load aggregated rows into Alvo (SQLAlchemy + psycopg)."""

from datetime import datetime

import pandas as pd
from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from delfos_etl.infrastructure.db.alvo.models import AlvoDataRow, Signal


def delete_alvo_day_window(
    session: Session,
    *,
    day_start: datetime,
    day_end_exclusive: datetime,
) -> None:
    """Remove prior ETL rows for the partition window (idempotent re-run)."""
    session.execute(
        delete(AlvoDataRow).where(
            AlvoDataRow.timestamp >= day_start,
            AlvoDataRow.timestamp < day_end_exclusive,
        ),
    )


def load_signal_name_map(session: Session) -> dict[str, int]:
    """Map ``signal.name`` → ``signal.id``."""
    return {row.name: row.id for row in session.scalars(select(Signal)).all()}


def insert_long_dataframe(
    session: Session, frame: pd.DataFrame, signal_ids: dict[str, int]
) -> int:
    """Insert melted rows with a single Core INSERT … executemany."""
    if frame.empty:
        return 0
    if missing := set(frame["signal_name"].unique()) - set(signal_ids.keys()):
        raise ValueError(f"Alvo DB missing signal names: {sorted(missing)}")

    mappings: list[dict[str, object]] = []
    for _, row in frame.iterrows():
        ts_raw = row["timestamp"]
        ts = ts_raw.to_pydatetime() if hasattr(ts_raw, "to_pydatetime") else ts_raw

        if not isinstance(ts, datetime):
            raise TypeError("Aggregated timestamp must be datetimes")
        if ts.tzinfo is None:
            raise ValueError("Aggregated timestamp must be timezone-aware")
        mappings.append(
            {
                "timestamp": ts,
                "signal_id": signal_ids[str(row["signal_name"])],
                "value": float(row["value"]),
            },
        )
    session.execute(insert(AlvoDataRow), mappings)
    return len(mappings)
