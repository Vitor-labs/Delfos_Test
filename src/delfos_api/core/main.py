"""FastAPI application entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.gzip import GZipMiddleware

from delfos_api.core.exceptions import register_exception_handlers
from delfos_api.core.logging import configure_logging
from delfos_api.infrastructure.db.session import (
    create_fonte_engine,
    create_fonte_session_factory,
)
from delfos_api.modules.health import router as health_router
from delfos_api.modules.telemetry import router as telemetry_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Bind async engine + session factory to ``app.state``."""
    configure_logging()
    engine = create_fonte_engine()
    app.state.fonte_engine = engine
    app.state.fonte_session_factory = create_fonte_session_factory(engine)
    try:
        yield
    finally:
        await engine.dispose()


def create_app() -> FastAPI:
    """Build the FastAPI app (useful for tests)."""
    app = FastAPI(title="Delfos Fonte API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    register_exception_handlers(app)
    app.include_router(health_router.router)
    app.include_router(telemetry_router.router)
    return app


app = create_app()
