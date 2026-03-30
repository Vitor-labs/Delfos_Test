"""Dagster resources (Fonte API, Fonte Postgres, Alvo Postgres)."""

from __future__ import annotations

from dagster import ConfigurableResource


class FonteApiResource(ConfigurableResource["FonteApiResource"]):
    """Base URL for the Fonte FastAPI (ETL extract only via HTTP)."""

    base_url: str = "http://localhost:8000"


class FontePostgresResource(ConfigurableResource["FontePostgresResource"]):
    """Sync SQLAlchemy URL to Fonte Postgres (PDF-required resource)."""

    sqlalchemy_url: str


class AlvoDatabaseResource(ConfigurableResource["AlvoDatabaseResource"]):
    """Sync SQLAlchemy URL to Alvo Postgres."""

    sqlalchemy_url: str
