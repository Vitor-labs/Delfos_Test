"""HTTP extract from Fonte API (wind_speed + power, one UTC calendar day)."""

from datetime import UTC, date, datetime, time, timedelta
from typing import Any

import httpx


def utc_day_bounds_inclusive_end_minute(d: date) -> tuple[datetime, datetime]:
    """Return [start, end] inclusive for minute telemetry covering ``d`` in UTC."""
    start = datetime.combine(d, time.min, tzinfo=UTC)
    return start, start + timedelta(days=1) - timedelta(minutes=1)


def fetch_fonte_minute_rows(
    base_url: str, day: date, *, timeout: float = 120.0
) -> list[dict[str, Any]]:
    """GET ``/data`` for wind_speed and power on the given UTC date."""
    start, end = utc_day_bounds_inclusive_end_minute(day)
    with httpx.Client(timeout=timeout) as client:
        data = (
            client.get(
                base_url.rstrip("/") + "/data",
                params=httpx.QueryParams(
                    [
                        ("start", start.isoformat()),
                        ("end", end.isoformat()),
                        ("variable", "wind_speed"),
                        ("variable", "power"),
                    ],
                ),
            )
            .raise_for_status()
            .json()
        )
    if not isinstance(data, list):
        raise TypeError("Fonte API /data must return a JSON array")
    return data
