"""Dagster assets wrapping the daily ETL."""

from dagster import (
    AssetExecutionContext,
    DailyPartitionsDefinition,
    asset,
)

from delfos_etl.dagster_defs.resources import (
    AlvoDatabaseResource,
    FonteApiResource,
    FontePostgresResource,
)
from delfos_etl.etl.pipeline import run_etl_for_partition

daily_partitions = DailyPartitionsDefinition(start_date="2025-01-01")


@asset(partitions_def=daily_partitions, compute_kind="python", group_name="delfos")
def daily_fonte_to_alvo(
    context: AssetExecutionContext,
    fonte_api: FonteApiResource,
    alvo_db: AlvoDatabaseResource,
    fonte_postgres: FontePostgresResource,
) -> int:
    """Pull wind_speed + power from Fonte API, aggregate 10-min, load Alvo.

    ``fonte_postgres`` is the PDF-required Fonte DB resource (extract uses HTTP
    only; the DSN remains available for hooks/health).
    """
    assert fonte_postgres.sqlalchemy_url
    context.log.debug(
        "Fonte Postgres resource attached (ETL read path is HTTP only).",
    )
    partition = context.partition_key
    inserted = run_etl_for_partition(
        partition,
        fonte_api.base_url,
        alvo_db.sqlalchemy_url,
    )
    context.log.info("ETL partition %s → inserted %s Alvo rows", partition, inserted)
    return inserted
