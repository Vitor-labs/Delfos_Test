"""Orchestrate extract → transform → load for one UTC partition day."""

from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from delfos_etl.etl.extract import fetch_fonte_minute_rows
from delfos_etl.etl.load import (
    delete_alvo_day_window,
    insert_long_dataframe,
    load_signal_name_map,
)
from delfos_etl.etl.transform import minute_rows_to_10min_long


def run_etl_for_partition(
    partition_key: str, api_base_url: str, alvo_sync_url: str
) -> int:
    """Run ETL for ``partition_key`` (``YYYY-MM-DD``). Returns rows inserted.

    Fonte is read only via HTTP. Alvo is written with SQLAlchemy sync + pandas
    transform output.
    """
    day = date.fromisoformat(partition_key)
    long_frame = minute_rows_to_10min_long(fetch_fonte_minute_rows(api_base_url, day))
    if long_frame.empty:
        return 0

    engine = create_engine(alvo_sync_url, pool_pre_ping=True)
    session_factory = sessionmaker(engine, expire_on_commit=False, autoflush=False)

    with session_factory() as session:
        with session.begin():
            delete_alvo_day_window(
                session,
                day_start=(day_start := datetime.combine(day, time.min, tzinfo=UTC)),
                day_end_exclusive=day_start + timedelta(days=1),
            )
            name_to_id = load_signal_name_map(session)
            inserted = insert_long_dataframe(session, long_frame, name_to_id)

    engine.dispose()
    return inserted
