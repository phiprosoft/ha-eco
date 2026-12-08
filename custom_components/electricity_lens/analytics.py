"""Local, read-only benchmarks and seasonal forecasts of hourly statistics."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from statistics import mean
from typing import TypedDict

HOURS_PER_DAY = 24
DAYS_PER_WEEK = 7
HISTORY_DAYS = 28
HOUR = 3600
MIN_SAMPLES = 2


class Analytics(TypedDict):
    """Historical comparisons and forecasts in the statistic's own unit."""

    valid_hours: int
    expected_hours: int
    recent_week: float | None
    previous_week: float | None
    change_percent: float | None
    next_week: list[float | None]
    next_week_total: float | None
    backtest_days: int
    mae: float | None
    rmse: float | None
    bias: float | None


def hourly_totals(
    series: Mapping[str, Mapping[float, float]],
    ids: Sequence[str],
    start: float,
) -> list[float | None]:
    """Align four weeks of statistics without replacing missing data by zero."""
    totals: list[float | None] = []
    for index in range(HISTORY_DAYS * HOURS_PER_DAY):
        hour = start + index * HOUR
        values = [series.get(stat_id, {}).get(hour) for stat_id in ids]
        if values and all(
            value is not None and math.isfinite(value) for value in values
        ):
            total = sum(value for value in values if value is not None)
            totals.append(total if math.isfinite(total) else None)
        else:
            totals.append(None)
    return totals


def _complete_sum(values: Sequence[float | None]) -> float | None:
    if any(value is None for value in values):
        return None
    return sum(value for value in values if value is not None)


def _forecast(days: Sequence[float | None]) -> list[float | None]:
    """Predict each weekday from the preceding observations of that weekday."""
    result: list[float | None] = []
    for offset in range(DAYS_PER_WEEK):
        samples = [value for value in days[offset::DAYS_PER_WEEK] if value is not None]
        result.append(mean(samples) if len(samples) >= MIN_SAMPLES else None)
    return result


def analyze(hours: Sequence[float | None]) -> Analytics:
    """Compare complete weeks and backtest a seven-day seasonal baseline.

    Input spans 28 consecutive UTC days, ending at midnight. Backtesting
    withholds the final week before fitting; no future data enters training.

    Raises:
        ValueError: The history does not contain exactly 28 days of hours.
    """
    if len(hours) != HISTORY_DAYS * HOURS_PER_DAY:
        raise ValueError("Expected 28 complete UTC days of hourly slots")
    clean = [
        value if value is not None and math.isfinite(value) else None for value in hours
    ]
    days = [
        _complete_sum(clean[index : index + HOURS_PER_DAY])
        for index in range(0, len(clean), HOURS_PER_DAY)
    ]
    recent = _complete_sum(days[-DAYS_PER_WEEK:])
    previous = _complete_sum(days[-2 * DAYS_PER_WEEK : -DAYS_PER_WEEK])
    predictions = _forecast(days)
    held_out = _forecast(days[:-DAYS_PER_WEEK])
    errors = [
        predicted - actual
        for predicted, actual in zip(held_out, days[-DAYS_PER_WEEK:], strict=True)
        if predicted is not None and actual is not None
    ]
    return {
        "valid_hours": sum(value is not None for value in clean),
        "expected_hours": len(clean),
        "recent_week": recent,
        "previous_week": previous,
        "change_percent": (recent - previous) / abs(previous) * 100
        if recent is not None and previous is not None and previous != 0
        else None,
        "next_week": predictions,
        "next_week_total": _complete_sum(predictions),
        "backtest_days": len(errors),
        "mae": mean(abs(error) for error in errors) if errors else None,
        "rmse": math.sqrt(mean(error**2 for error in errors)) if errors else None,
        "bias": mean(errors) if errors else None,
    }
