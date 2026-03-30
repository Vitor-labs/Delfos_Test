"""Dagster ``Definitions`` for the Delfos repo (``dagster dev -m …``)."""

import os

from dagster import Definitions, ScheduleDefinition, define_asset_job

from delfos_etl.core.config import get_alvo_db_settings, get_fonte_db_settings
from delfos_etl.dagster_defs.assets import daily_fonte_to_alvo
from delfos_etl.dagster_defs.resources import (
    AlvoDatabaseResource,
    FonteApiResource,
    FontePostgresResource,
)


def build_definitions() -> Definitions:
    """Wire resources from environment (alvo/fonte DSN + API base URL)."""
    alvo = get_alvo_db_settings()
    fonte = get_fonte_db_settings()
    api_url = os.environ.get("API_BASE_URL", "http://localhost:8000")

    daily_etl_job = define_asset_job(
        "daily_etl_job",
        selection=[daily_fonte_to_alvo],
    )
    daily_etl_schedule = ScheduleDefinition(
        name="daily_etl_schedule",
        job=daily_etl_job,
        cron_schedule="0 7 * * *",
    )
    return Definitions(
        assets=[daily_fonte_to_alvo],
        jobs=[daily_etl_job],
        schedules=[daily_etl_schedule],
        resources={
            "fonte_api": FonteApiResource(base_url=api_url),
            "fonte_postgres": FontePostgresResource(
                sqlalchemy_url=fonte.sync_database_url(),
            ),
            "alvo_db": AlvoDatabaseResource(sqlalchemy_url=alvo.sync_database_url()),
        },
    )


defs = build_definitions()
