"""Telemetry HTTP routes (read, stream, keyset page, internal seed + bulk COPY)."""

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse

from delfos_api.core.security import ensure_seed_allowed
from delfos_api.modules.telemetry.dependencies import get_telemetry_service
from delfos_api.modules.telemetry.schemas import (
    ALLOWED_METRICS,
    BulkInsertRequest,
    BulkInsertResponse,
    SeedRequest,
    SeedResponse,
    TelemetryPageResponse,
    TelemetryRowResponse,
)
from delfos_api.modules.telemetry.service import TelemetryService

router = APIRouter(tags=["telemetry"])


def _ensure_aware_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _parse_variables(
    service: TelemetryService, variable: list[str] | None
) -> list[str]:
    requested = list(variable) if variable is not None else service.default_variables()
    if not requested:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide at least one `variable` query parameter.",
        )
    if unknown := sorted(set(requested) - ALLOWED_METRICS):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unknown variables: {unknown}. Allowed: {sorted(ALLOWED_METRICS)}.",
        )
    return requested


@router.get(
    "/data", response_model=list[TelemetryRowResponse], response_model_exclude_none=True
)
async def query_data(
    start: datetime,
    end: datetime,
    service: Annotated[TelemetryService, Depends(get_telemetry_service)],
    variable: Annotated[
        list[str] | None,
        Query(
            description=(
                "Metric to include; repeat for multiple (e.g. variable=wind_speed)."
            ),
        ),
    ] = None,
) -> list[TelemetryRowResponse]:
    """Query Fonte ``data`` between ``start`` and ``end`` (inclusive)."""
    if (start_utc := _ensure_aware_utc(start)) > (end_utc := _ensure_aware_utc(end)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="`start` must be less than or equal to `end`.",
        )
    return await service.query_data(
        start=start_utc, end=end_utc, variables=_parse_variables(service, variable)
    )


@router.get(
    "/data/page", response_model=TelemetryPageResponse, response_model_exclude_none=True
)
async def query_data_page(
    start: datetime,
    end: datetime,
    service: Annotated[TelemetryService, Depends(get_telemetry_service)],
    after: Annotated[
        datetime | None,
        Query(description="Keyset cursor: return rows with timestamp > after."),
    ] = None,
    limit: Annotated[
        int | None,
        Query(description="Page size (capped by server TELEMETRY_PAGE_MAX_LIMIT)."),
    ] = None,
    variable: Annotated[
        list[str] | None,
        Query(
            description=(
                "Metric to include; repeat for multiple (e.g. variable=wind_speed)."
            ),
        ),
    ] = None,
) -> TelemetryPageResponse:
    """Keyset pagination on ``timestamp`` (avoids OFFSET cost for deep pages)."""
    if (start_utc := _ensure_aware_utc(start)) > (end_utc := _ensure_aware_utc(end)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="`start` must be less than or equal to `end`.",
        )
    cfg = service.settings
    eff_limit = limit if limit is not None else cfg.telemetry_page_default_limit
    if eff_limit > cfg.telemetry_page_max_limit:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"`limit` must be <= {cfg.telemetry_page_max_limit} "
                "(TELEMETRY_PAGE_MAX_LIMIT)."
            ),
        )
    return await service.page_keyset(
        start=start_utc,
        end=end_utc,
        after=_ensure_aware_utc(after) if after is not None else None,
        limit=eff_limit,
        variables=_parse_variables(service, variable),
    )


@router.get("/data/stream")
async def stream_data_ndjson(
    start: datetime,
    end: datetime,
    service: Annotated[TelemetryService, Depends(get_telemetry_service)],
    variable: Annotated[
        list[str] | None,
        Query(
            description=(
                "Metric to include; repeat for multiple (e.g. variable=wind_speed)."
            ),
        ),
    ] = None,
) -> StreamingResponse:
    """Stream rows as NDJSON with chunked server-side fetch (constant memory)."""
    if (start_utc := _ensure_aware_utc(start)) > (end_utc := _ensure_aware_utc(end)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="`start` must be less than or equal to `end`.",
        )
    requested = _parse_variables(service, variable)

    async def ndjson_iter() -> AsyncIterator[bytes]:
        async for chunk in service.iter_ndjson(
            start=start_utc, end=end_utc, variables=requested
        ):
            yield chunk

    return StreamingResponse(
        ndjson_iter(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store"},
    )


@router.post(
    "/internal/seed",
    response_model=SeedResponse,
    dependencies=[Depends(ensure_seed_allowed)],
    include_in_schema=False,
)
async def internal_seed(
    payload: SeedRequest,
    service: Annotated[TelemetryService, Depends(get_telemetry_service)],
) -> SeedResponse:
    """Internal: populate synthetic telemetry via batched COPY."""
    return await service.seed(force=payload.force)


@router.post(
    "/internal/bulk",
    response_model=BulkInsertResponse,
    dependencies=[Depends(ensure_seed_allowed)],
    include_in_schema=False,
)
async def internal_bulk_copy(
    payload: BulkInsertRequest,
    service: Annotated[TelemetryService, Depends(get_telemetry_service)],
) -> BulkInsertResponse:
    """Internal: append many rows using PostgreSQL COPY in tuned batches."""
    if len(payload.rows) > (max_rows := service.settings.telemetry_bulk_max_rows):
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Batch exceeds TELEMETRY_BULK_MAX_ROWS ({max_rows}).",
        )
    return await service.bulk_insert(payload.rows)
