"""ETL / Dagster configuration (Alvo DSN + optional Fonte DSN for resources)."""

from functools import lru_cache
from urllib.parse import quote_plus

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class FonteDbSettings(BaseSettings):
    """PostgreSQL Fonte (`FONT_PG_*`) — Dagster resource only; extract uses HTTP."""

    model_config = SettingsConfigDict(
        env_prefix="FONT_PG_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    host: str = Field(default="localhost")
    port: int = Field(default=5433)
    user: str = Field(default="delfos_fonte")
    password: str = Field(default="delfos_fonte_secret")
    database: str = Field(default="delfos_fonte")

    def sync_database_url(self) -> str:
        """Sync SQLAlchemy URL (psycopg)."""
        u = quote_plus(self.user)
        p = quote_plus(self.password)
        return f"postgresql+psycopg://{u}:{p}@{self.host}:{self.port}/{self.database}"


class AlvoDbSettings(BaseSettings):
    """PostgreSQL Alvo / target (`TARGET_PG_*`)."""

    model_config = SettingsConfigDict(
        env_prefix="TARGET_PG_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    host: str = Field(default="localhost")
    port: int = Field(default=5434)
    user: str = Field(default="delfos_alvo")
    password: str = Field(default="delfos_alvo_secret")
    database: str = Field(default="delfos_alvo")

    def sync_database_url(self) -> str:
        """Sync SQLAlchemy URL (psycopg) for ETL and Alembic."""
        u = quote_plus(self.user)
        p = quote_plus(self.password)
        return f"postgresql+psycopg://{u}:{p}@{self.host}:{self.port}/{self.database}"


@lru_cache
def get_fonte_db_settings() -> FonteDbSettings:
    """Return cached Fonte DB settings."""
    return FonteDbSettings()


@lru_cache
def get_alvo_db_settings() -> AlvoDbSettings:
    """Return cached Alvo DB settings."""
    return AlvoDbSettings()
