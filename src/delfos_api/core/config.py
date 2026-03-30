"""Application configuration (environment variables, Pydantic settings)."""

from functools import lru_cache
from urllib.parse import quote_plus

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class FonteDbSettings(BaseSettings):
    """PostgreSQL Fonte (`FONT_PG_*`)."""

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

    def async_database_url(self) -> str:
        """Async SQLAlchemy URL (asyncpg)."""
        u = quote_plus(self.user)
        p = quote_plus(self.password)
        return f"postgresql+asyncpg://{u}:{p}@{self.host}:{self.port}/{self.database}"

    def sync_database_url(self) -> str:
        """Sync SQLAlchemy URL (psycopg) for Alembic."""
        u = quote_plus(self.user)
        p = quote_plus(self.password)
        return f"postgresql+psycopg://{u}:{p}@{self.host}:{self.port}/{self.database}"


class AppSettings(BaseSettings):
    """Cross-cutting application settings (non-DB secrets, feature flags)."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )
    allow_internal_seed: bool = Field(
        default=True, validation_alias="ALLOW_INTERNAL_SEED"
    )
    internal_seed_token: str | None = Field(
        default=None, validation_alias="INTERNAL_SEED_TOKEN"
    )
    # I/O tuning (COPY batches, client bulk caps, streaming fetch size).
    telemetry_copy_batch_size: int = Field(
        default=2048, ge=64, le=65_536, validation_alias="TELEMETRY_COPY_BATCH_SIZE"
    )
    telemetry_bulk_max_rows: int = Field(
        default=5000, ge=1, le=100_000, validation_alias="TELEMETRY_BULK_MAX_ROWS"
    )
    telemetry_stream_yield_per: int = Field(
        default=500, ge=50, le=10_000, validation_alias="TELEMETRY_STREAM_YIELD_PER"
    )
    telemetry_page_default_limit: int = Field(
        default=1000, ge=1, le=20_000, validation_alias="TELEMETRY_PAGE_DEFAULT_LIMIT"
    )
    telemetry_page_max_limit: int = Field(
        default=5000, ge=1, le=50_000, validation_alias="TELEMETRY_PAGE_MAX_LIMIT"
    )


@lru_cache
def get_fonte_db_settings() -> FonteDbSettings:
    """Return cached Fonte DB settings."""
    return FonteDbSettings()


@lru_cache
def get_settings() -> AppSettings:
    """Return cached application settings."""
    return AppSettings()
