"""Wiring: repository + service construction for the telemetry slice."""

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from delfos_api.core.config import get_settings
from delfos_api.infrastructure.db.repositories.telemetry_repository import (
    TelemetryRepository,
)
from delfos_api.infrastructure.db.session import get_fonte_session
from delfos_api.modules.telemetry.ports import TelemetryRepositoryPort
from delfos_api.modules.telemetry.service import TelemetryService


def get_telemetry_repository(
    session: Annotated[AsyncSession, Depends(get_fonte_session)],
) -> TelemetryRepositoryPort:
    """Bind the SQLAlchemy repository to the request session."""
    return TelemetryRepository(session)


def get_telemetry_service(
    repository: Annotated[TelemetryRepositoryPort, Depends(get_telemetry_repository)],
    request: Request,
) -> TelemetryService:
    """Application service with engine + session factory for COPY and streaming."""
    return TelemetryService(
        repository,
        request.app.state.fonte_engine,
        get_settings(),
        request.app.state.fonte_session_factory,
    )
