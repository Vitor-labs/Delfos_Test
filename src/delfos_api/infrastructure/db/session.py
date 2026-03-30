"""Async SQLAlchemy engine + session factory (Fonte)."""

from collections.abc import AsyncIterator

from fastapi import Request
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from delfos_api.core.config import FonteDbSettings, get_fonte_db_settings


async def get_fonte_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Yield a request-scoped async SQLAlchemy session."""
    factory: async_sessionmaker[AsyncSession] = request.app.state.fonte_session_factory
    async with factory() as session:
        yield session


def create_fonte_engine(settings: FonteDbSettings | None = None) -> AsyncEngine:
    """Create the async engine for Fonte."""
    cfg = settings or get_fonte_db_settings()
    return create_async_engine(cfg.async_database_url(), pool_pre_ping=True)


def create_fonte_session_factory(
    engine: AsyncEngine,
) -> async_sessionmaker[AsyncSession]:
    """Session factory bound to the engine."""
    return async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
