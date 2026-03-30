"""10-minute aggregates (mean, min, max, std) via pandas."""

from typing import Any

import pandas as pd

STAT_ORDER: tuple[str, ...] = ("mean", "min", "max", "std")


def minute_rows_to_10min_long(raw: list[dict[str, Any]]) -> pd.DataFrame:
    """Resample 1-min Fonte rows to 10-min windows; long (timestamp, signal, value)."""
    if not raw:
        return pd.DataFrame(columns=["timestamp", "signal_name", "value"])

    frame = pd.DataFrame(raw)
    if "timestamp" not in frame.columns:
        msg = "Fonte rows must include timestamp"
        raise KeyError(msg)
    for col in ("wind_speed", "power"):
        if col not in frame.columns:
            msg = f"Fonte rows must include {col}"
            raise KeyError(msg)

    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
    frame = frame.set_index("timestamp").sort_index()

    aggregated = frame.resample("10min", label="left", closed="left").agg(
        {
            "wind_speed": list(STAT_ORDER),
            "power": list(STAT_ORDER),
        },
    )
    col_obj = aggregated.columns
    if isinstance(col_obj, pd.MultiIndex):
        aggregated.columns = [f"{a}_{b}" for a, b in col_obj]
    else:
        aggregated.columns = [str(x) for x in col_obj]
    long_frame = aggregated.reset_index().melt(
        id_vars=["timestamp"],
        var_name="signal_name",
        value_name="value",
    )
    nums = pd.to_numeric(long_frame["value"], errors="coerce")
    long_frame["value"] = nums.fillna(0.0)
    return long_frame
