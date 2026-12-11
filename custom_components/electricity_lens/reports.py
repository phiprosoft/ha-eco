"""Build local-calendar report windows and aggregate recorded statistics."""

from __future__ import annotations

import csv
import io
import math
from collections.abc import Iterable
from datetime import date, datetime, time, timedelta
from statistics import median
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


class DailyAnomaly(TypedDict):
    """One unusual day and its same-weekday reference distribution."""

    date: str
    value: float
    baseline_median: float
    baseline_mad: float
    baseline_days: int
    robust_z_score: float | None
    direction: str


class AnomalyRun(TypedDict):
    """Consecutive unusual dates in one direction."""

    start: str
    end: str
    days: int
    direction: str


class AnomalyReport(TypedDict):
    """Robust same-weekday anomaly summary for a completed period."""

    method: str
    available: bool
    compared_days: int
    uncompared_days: int
    minimum_baseline_days: int
    lookback_weeks: int
    threshold: float
    anomaly_dates: list[str]
    anomalies: list[DailyAnomaly]
    sustained_runs: list[AnomalyRun]
    new_sustained_runs: list[AnomalyRun]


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


def _hour_starts_for_local_day(start: datetime, end: datetime) -> list[float]:
    """Return UTC-hour statistics whose starts fall within the local day.

    Home Assistant stores hourly statistics on UTC-hour boundaries. Local
    midnight can fall between those boundaries in time zones with a fractional
    hour UTC offset. Start at the first UTC-hour boundary in the requested
    window, matching the recorder query, instead of assuming midnight is itself
    an hourly statistics boundary.
    """
    timestamps: list[float] = []
    timestamp = math.ceil(start.timestamp() / 3600) * 3600
    end_timestamp = end.timestamp()
    while timestamp < end_timestamp:
        timestamps.append(float(timestamp))
        timestamp += 3600
    return timestamps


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
        for hour in _hour_starts_for_local_day(cursor, next_day):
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


def compare_daily_anomalies(
    history: list[DailyReport],
    current: list[DailyReport],
    *,
    lookback_weeks: int = 8,
    minimum_baseline_days: int = 6,
    threshold: float = 3.5,
) -> AnomalyReport:
    """Find unusual daily values against previous occurrences of that weekday.

    The modified z-score uses the median and median absolute deviation (MAD).
    With a zero MAD, deviations above one percent of the baseline are unusual,
    with an absolute tolerance of 1e-9. Incomplete
    days and days with too few comparable observations are unavailable.
    """
    # Current-period observations can serve as history for later days, but
    # date-based lookups below never include the day being evaluated or future days.
    history_by_date = {day["date"]: day for day in [*history, *current]}
    compared_days = 0
    anomalies: list[DailyAnomaly] = []
    for day in current:
        value = day["value"]
        if not day["complete"] or value is None or not math.isfinite(value):
            continue
        current_date = date.fromisoformat(day["date"])
        baseline = [
            previous["value"]
            for weeks in range(1, lookback_weeks + 1)
            if (
                previous := history_by_date.get(
                    (current_date - timedelta(days=7 * weeks)).isoformat()
                )
            )
            is not None
            and previous["complete"]
            and previous["value"] is not None
            and math.isfinite(previous["value"])
        ]
        if len(baseline) < minimum_baseline_days:
            continue

        baseline_median = median(baseline)
        if not math.isfinite(baseline_median):
            continue
        baseline_mad = median(abs(sample - baseline_median) for sample in baseline)
        difference = value - baseline_median
        if not math.isfinite(baseline_mad) or not math.isfinite(difference):
            continue
        compared_days += 1
        if baseline_mad == 0:
            unusual = abs(difference) > max(abs(baseline_median) * 0.01, 1e-9)
            score = None
        else:
            score = 0.6745 * difference / baseline_mad
            # An overflowing score still exceeds a finite threshold; the
            # numerical score itself remains unavailable in the response.
            unusual = abs(score) >= threshold
        if unusual:
            robust_z_score = (
                score if score is not None and math.isfinite(score) else None
            )
            anomalies.append(
                {
                    "date": day["date"],
                    "value": value,
                    "baseline_median": baseline_median,
                    "baseline_mad": baseline_mad,
                    "baseline_days": len(baseline),
                    "robust_z_score": robust_z_score,
                    "direction": "increase" if difference > 0 else "decrease",
                }
            )

    runs: list[AnomalyRun] = []
    run: AnomalyRun | None = None
    for anomaly in sorted(anomalies, key=lambda item: item["date"]):
        if (
            run is not None
            and anomaly["direction"] == run["direction"]
            and date.fromisoformat(anomaly["date"])
            == date.fromisoformat(run["end"]) + timedelta(days=1)
        ):
            run["end"] = anomaly["date"]
            run["days"] += 1
        else:
            if run is not None and run["days"] >= 3:
                runs.append(run)
            run = {
                "start": anomaly["date"],
                "end": anomaly["date"],
                "days": 1,
                "direction": anomaly["direction"],
            }
    if run is not None and run["days"] >= 3:
        runs.append(run)

    return {
        "method": "same_weekday_median_mad",
        "available": compared_days > 0,
        "compared_days": compared_days,
        "uncompared_days": len(current) - compared_days,
        "minimum_baseline_days": minimum_baseline_days,
        "lookback_weeks": lookback_weeks,
        "threshold": threshold,
        "anomaly_dates": [anomaly["date"] for anomaly in anomalies],
        "anomalies": anomalies,
        "sustained_runs": runs,
        "new_sustained_runs": runs,
    }


def new_sustained_anomalies(
    history: list[DailyReport], current: list[DailyReport], start: date
) -> list[AnomalyRun]:
    """Find runs reaching three days during this report, using prior context."""
    context_start = start - timedelta(days=3)
    context = [day for day in history if day["date"] >= context_start.isoformat()]
    extended = compare_daily_anomalies(history, [*context, *current])
    return [
        run
        for run in extended["sustained_runs"]
        if date.fromisoformat(run["start"]) + timedelta(days=2) >= start
    ]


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
