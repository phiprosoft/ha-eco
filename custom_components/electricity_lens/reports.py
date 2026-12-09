"""Build local-calendar report windows and aggregate recorded statistics."""

from __future__ import annotations

import csv
import io
import math
from collections.abc import Iterable
from datetime import date, datetime, time, timedelta
from typing import TypedDict

from homeassistant.util import dt as dt_util


class DailyReport(TypedDict):
    """One local day in a report period."""

    date: str
    value: float | None
    complete: bool


class PeriodReport(TypedDict):
    """Daily values and completeness summary for one period."""

    total: float | None
    complete: bool
    expected_days: int
    complete_days: int
    coverage_percent: float
    daily: list[DailyReport]


def _finite_sum(values: Iterable[float]) -> float | None:
    """Return a finite sum, or ``None`` when it cannot be represented."""
    values = tuple(values)
    if not all(math.isfinite(value) for value in values):
        return None
    try:
        total = math.fsum(values)
    except OverflowError, ValueError:
        return None
    return total if math.isfinite(total) else None


def _finite_ratio(numerator: float, denominator: float, scale: float) -> float | None:
    """Return a finite scaled ratio, or ``None`` when it is undefined."""
    if denominator == 0:
        return None
    value = numerator / denominator * scale
    return value if math.isfinite(value) else None


def report_windows(period: str, now: datetime) -> tuple[datetime, datetime, datetime]:
    """Return the previous and current completed local calendar windows.

    Raises:
        ValueError: The period is not day, week, month or year.
    """
    local_now = dt_util.as_local(now)
    today = local_now.date()
    if period == "day":
        end_date = today
        start_date = end_date - timedelta(days=1)
        previous_start = start_date - timedelta(days=1)
    elif period == "week":
        end_date = today - timedelta(days=today.weekday())
        start_date = end_date - timedelta(days=7)
        previous_start = start_date - timedelta(days=7)
    elif period == "month":
        end_date = today.replace(day=1)
        start_date = (end_date - timedelta(days=1)).replace(day=1)
        previous_start = (start_date - timedelta(days=1)).replace(day=1)
    elif period == "year":
        end_date = today.replace(month=1, day=1)
        start_date = date(end_date.year - 1, 1, 1)
        previous_start = date(start_date.year - 1, 1, 1)
    else:
        raise ValueError(f"Unsupported report period: {period}")
    tz = local_now.tzinfo
    assert tz is not None

    def midnight(day: date) -> datetime:
        return datetime.combine(day, time.min, tzinfo=tz)

    return (
        midnight(start_date),
        midnight(end_date),
        midnight(previous_start),
    )


def aggregate_report(
    rows: dict[str, dict[float, float]],
    ids: list[str],
    start: datetime,
    end: datetime,
    *,
    denominator_ids: list[str] | None = None,
    scale: float = 1,
) -> PeriodReport:
    """Aggregate a period without treating missing hourly values as zero."""
    denominator_ids = denominator_ids or []
    cursor = start
    daily: list[DailyReport] = []
    period_numerator = 0.0
    period_denominator = 0.0
    period_complete = True
    while cursor < end:
        next_day = min(cursor + timedelta(days=1), end)
        hourly: list[float | None] = []
        hourly_denominator: list[float | None] = []
        hour = cursor.timestamp()
        while hour < next_day.timestamp():
            values = [rows.get(stat_id, {}).get(hour) for stat_id in ids]
            hourly.append(
                _finite_sum(value for value in values if value is not None)
                if values and all(value is not None for value in values)
                else None
            )
            if denominator_ids:
                values_den = [
                    rows.get(stat_id, {}).get(hour) for stat_id in denominator_ids
                ]
                hourly_denominator.append(
                    _finite_sum(value for value in values_den if value is not None)
                    if values_den and all(value is not None for value in values_den)
                    else None
                )
            hour += 3600
        complete = all(value is not None and math.isfinite(value) for value in hourly)
        numerator = (
            _finite_sum(value for value in hourly if value is not None)
            if complete
            else None
        )
        if denominator_ids:
            denominator_complete = all(
                value is not None and math.isfinite(value)
                for value in hourly_denominator
            )
            denominator = (
                _finite_sum(value for value in hourly_denominator if value is not None)
                if denominator_complete
                else None
            )
            if denominator is None:
                denominator_complete = False
            value = (
                _finite_ratio(numerator, denominator, scale)
                if numerator is not None and denominator is not None
                else None
            )
            complete = complete and denominator_complete
            if complete and numerator is not None and denominator is not None:
                next_period_numerator = _finite_sum((period_numerator, numerator))
                next_period_denominator = _finite_sum((period_denominator, denominator))
                if next_period_numerator is None or next_period_denominator is None:
                    period_complete = False
                else:
                    period_numerator = next_period_numerator
                    period_denominator = next_period_denominator
            else:
                period_complete = False
        else:
            value = numerator
        daily.append(
            {"date": cursor.date().isoformat(), "value": value, "complete": complete}
        )
        cursor = next_day
    complete_days = sum(day["complete"] for day in daily)
    all_complete = complete_days == len(daily)
    if denominator_ids:
        total = (
            _finite_ratio(period_numerator, period_denominator, scale)
            if all_complete and period_complete and period_denominator != 0
            else None
        )
    else:
        total = (
            _finite_sum(day["value"] for day in daily if day["value"] is not None)
            if all_complete and all(day["value"] is not None for day in daily)
            else None
        )
    return {
        "total": total,
        "complete": all_complete,
        "expected_days": len(daily),
        "complete_days": complete_days,
        "coverage_percent": round(100 * complete_days / len(daily), 1) if daily else 0,
        "daily": daily,
    }


def report_csv(current: PeriodReport, previous: PeriodReport) -> str:
    """Export daily values without converting missing readings to zero."""
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("period", "date", "value", "complete"))
    for label, period in (("current", current), ("previous", previous)):
        for day in period["daily"]:
            writer.writerow(
                (
                    label,
                    day["date"],
                    day["value"] if day["value"] is not None else "",
                    day["complete"],
                )
            )
    return output.getvalue()
