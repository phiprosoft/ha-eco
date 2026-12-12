"""Local, read-only benchmarks and seasonal forecasts of hourly statistics."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from statistics import mean
from typing import Literal, TypedDict

from .adaptive import AdaptiveForecast, adaptive_forecast
from .long_term import LongTermForecast

HOURS_PER_DAY = 24
DAYS_PER_WEEK = 7
HISTORY_DAYS = 28
HOUR = 3600
MIN_SAMPLES = 2
MIN_INTERVAL_SAMPLES = 14
INTERVAL_LEVEL_PERCENT = 90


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
    rolling_test_windows: int
    rolling_test_days: int
    rolling_mae: float | None
    rolling_rmse: float | None
    rolling_bias: float | None
    coverage_percent: float
    complete_days: int
    daily_history: list[float | None]
    historical_low: list[float | None]
    historical_high: list[float | None]
    backtest_predictions: list[float | None]
    unusual_days: list[int]
    range_test_days: int
    range_test_hits: int
    range_test_percent: float | None
    forecast_interval_level_percent: int
    forecast_interval_samples: int
    forecast_low: list[float | None]
    forecast_high: list[float | None]
    interval_test_days: int
    interval_test_hits: int
    interval_test_percent: float | None
    scenario_30_days: float | None
    scenario_365_days: float | None
    adaptive: AdaptiveForecast | None
    long_term: LongTermForecast | None
    long_term_unavailable_reason: Literal["history", "coverage"] | None


def hourly_totals(
    series: Mapping[str, Mapping[float, float]],
    ids: Sequence[str],
    start: float,
    days: int = HISTORY_DAYS,
) -> list[float | None]:
    """Align hourly statistics without replacing missing data by zero."""
    totals: list[float | None] = []
    for index in range(days * HOURS_PER_DAY):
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
    total = sum(value for value in values if value is not None)
    return total if math.isfinite(total) else None


def _daily(hours: Sequence[float | None]) -> list[float | None]:
    return [
        _complete_sum(hours[index : index + HOURS_PER_DAY])
        for index in range(0, len(hours), HOURS_PER_DAY)
    ]


def daily_totals(hours: Sequence[float | None]) -> list[float | None]:
    """Sum complete UTC days while preserving missing hourly data."""
    return _daily(hours)


def _clean(hours: Sequence[float | None]) -> list[float | None]:
    if len(hours) != HISTORY_DAYS * HOURS_PER_DAY:
        raise ValueError("Expected 28 complete UTC days of hourly slots")
    return [
        value if value is not None and math.isfinite(value) else None for value in hours
    ]


def _sample_bounds(
    days: Sequence[float | None], offset: int
) -> tuple[float | None, float | None]:
    samples = [value for value in days[offset::DAYS_PER_WEEK] if value is not None]
    if len(samples) < MIN_SAMPLES:
        return None, None
    return min(samples), max(samples)


def _forecast(days: Sequence[float | None]) -> list[float | None]:
    result: list[float | None] = []
    for offset in range(DAYS_PER_WEEK):
        samples = [value for value in days[offset::DAYS_PER_WEEK] if value is not None]
        value = mean(samples) if len(samples) >= MIN_SAMPLES else None
        result.append(value if value is not None and math.isfinite(value) else None)
    return result


def _leave_one_out_errors(days: Sequence[float | None]) -> list[float]:
    """Return finite daily errors from forecasts that omit each observation."""
    errors: list[float] = []
    for index, observed in enumerate(days):
        if observed is None:
            continue
        samples = [
            value
            for other_index, value in enumerate(days)
            if other_index % DAYS_PER_WEEK == index % DAYS_PER_WEEK
            and other_index != index
            and value is not None
        ]
        if len(samples) < MIN_SAMPLES:
            continue
        error = abs(observed - mean(samples))
        if math.isfinite(error):
            errors.append(error)
    return errors


def _interval_radius(errors: Sequence[float]) -> float | None:
    """Return a finite-sample 90% absolute-error quantile when supported."""
    if len(errors) < MIN_INTERVAL_SAMPLES:
        return None
    rank = math.ceil((len(errors) + 1) * INTERVAL_LEVEL_PERCENT / 100)
    # The 14-sample minimum guarantees the finite-sample 90% rank is present.
    return sorted(errors)[rank - 1]


def _interval_bounds(
    predictions: Sequence[float | None], radius: float | None
) -> tuple[list[float | None], list[float | None]]:
    """Build symmetric empirical error bounds without emitting infinities."""
    lower: list[float | None] = []
    upper: list[float | None] = []
    for prediction in predictions:
        low = (
            prediction - radius
            if prediction is not None and radius is not None
            else None
        )
        high = (
            prediction + radius
            if prediction is not None and radius is not None
            else None
        )
        if (
            low is not None
            and high is not None
            and math.isfinite(low)
            and math.isfinite(high)
        ):
            lower.append(low)
            upper.append(high)
        else:
            lower.append(None)
            upper.append(None)
    return lower, upper


def _ratio(
    numerator: float | None, denominator: float | None, scale: float
) -> float | None:
    if numerator is None or denominator is None or denominator <= 0:
        return None
    value = numerator / denominator * scale
    return value if math.isfinite(value) else None


def _ratio_series(
    numerator: Sequence[float | None],
    denominator: Sequence[float | None],
    scale: float,
) -> list[float | None]:
    return [
        _ratio(top, bottom, scale)
        for top, bottom in zip(numerator, denominator, strict=True)
    ]


def _paired(
    numerator: Sequence[float | None], denominator: Sequence[float | None]
) -> tuple[list[float | None], list[float | None]]:
    pairs = [
        (top, bottom) if top is not None and bottom is not None else (None, None)
        for top, bottom in zip(numerator, denominator, strict=True)
    ]
    return [top for top, _ in pairs], [bottom for _, bottom in pairs]


def _change(recent: float | None, previous: float | None) -> float | None:
    if recent is None or previous is None or previous == 0:
        return None
    value = (recent - previous) / abs(previous) * 100
    return value if math.isfinite(value) else None


def _scenario(total: float | None, days: int) -> float | None:
    if total is None:
        return None
    value = total / DAYS_PER_WEEK * days
    return value if math.isfinite(value) else None


def _rolling_origin_windows(
    days: Sequence[float | None],
) -> list[tuple[Sequence[float | None], list[float | None]]]:
    """Return week-three and week-four holdouts from expanding histories."""
    return [
        (days[origin : origin + DAYS_PER_WEEK], _forecast(days[:origin]))
        for origin in (2 * DAYS_PER_WEEK, 3 * DAYS_PER_WEEK)
    ]


def _rolling_ratio_windows(
    numerator: Sequence[float | None],
    denominator: Sequence[float | None],
    scale: float,
) -> list[tuple[list[float | None], list[float | None]]]:
    """Forecast ratio holdouts by dividing each expanding component forecast."""
    result: list[tuple[list[float | None], list[float | None]]] = []
    for origin in (2 * DAYS_PER_WEEK, 3 * DAYS_PER_WEEK):
        actual = _ratio_series(
            numerator[origin : origin + DAYS_PER_WEEK],
            denominator[origin : origin + DAYS_PER_WEEK],
            scale,
        )
        predicted = _ratio_series(
            _forecast(numerator[:origin]),
            _forecast(denominator[:origin]),
            scale,
        )
        result.append((actual, predicted))
    return result


def _rolling_metrics(
    windows: Sequence[tuple[Sequence[float | None], Sequence[float | None]]],
) -> tuple[int, int, float | None, float | None, float | None]:
    """Summarize paired errors from multiple out-of-sample forecast windows."""
    errors: list[float] = []
    tested_windows = 0
    for actual, predicted in windows:
        window_errors = [
            forecast - observed
            for forecast, observed in zip(predicted, actual, strict=True)
            if forecast is not None
            and observed is not None
            and math.isfinite(forecast - observed)
        ]
        if window_errors:
            tested_windows += 1
            errors.extend(window_errors)
    return (
        tested_windows,
        len(errors),
        mean(abs(error) for error in errors) if errors else None,
        math.hypot(*(error / math.sqrt(len(errors)) for error in errors))
        if errors
        else None,
        mean(errors) if errors else None,
    )


def _summarize(
    *,
    days: list[float | None],
    valid_hours: int,
    recent: float | None,
    previous: float | None,
    predictions: list[float | None],
    total: float | None,
    held_out: list[float | None],
    rolling_windows: Sequence[tuple[Sequence[float | None], Sequence[float | None]]],
    additive: bool,
) -> Analytics:
    actual = days[-DAYS_PER_WEEK:]
    errors = [
        predicted - observed
        for predicted, observed in zip(held_out, actual, strict=True)
        if predicted is not None
        and observed is not None
        and math.isfinite(predicted - observed)
    ]
    bounds = [_sample_bounds(days, offset) for offset in range(DAYS_PER_WEEK)]
    unusual: list[int] = []
    range_test_days = 0
    for offset, observed in enumerate(actual):
        low, high = _sample_bounds(days[:-DAYS_PER_WEEK], offset)
        if observed is not None and low is not None and high is not None:
            range_test_days += 1
            if not low <= observed <= high:
                unusual.append(offset)
    expected_hours = HISTORY_DAYS * HOURS_PER_DAY
    interval_errors = _leave_one_out_errors(days)
    interval_radius = _interval_radius(interval_errors)
    forecast_low, forecast_high = _interval_bounds(predictions, interval_radius)
    test_errors = _leave_one_out_errors(days[:-DAYS_PER_WEEK])
    test_radius = _interval_radius(test_errors)
    test_low, test_high = _interval_bounds(held_out, test_radius)
    interval_test_pairs = [
        (observed, low, high)
        for observed, low, high in zip(actual, test_low, test_high, strict=True)
        if observed is not None and low is not None and high is not None
    ]
    interval_test_hits = sum(
        low <= observed <= high for observed, low, high in interval_test_pairs
    )
    rolling_windows_tested, rolling_days, rolling_mae, rolling_rmse, rolling_bias = (
        _rolling_metrics(rolling_windows)
    )
    return {
        "valid_hours": valid_hours,
        "expected_hours": expected_hours,
        "recent_week": recent,
        "previous_week": previous,
        "change_percent": _change(recent, previous),
        "next_week": predictions,
        "next_week_total": total,
        "backtest_days": len(errors),
        "mae": mean(abs(error) for error in errors) if errors else None,
        "rmse": math.hypot(*(error / math.sqrt(len(errors)) for error in errors))
        if errors
        else None,
        "bias": mean(errors) if errors else None,
        "rolling_test_windows": rolling_windows_tested,
        "rolling_test_days": rolling_days,
        "rolling_mae": rolling_mae,
        "rolling_rmse": rolling_rmse,
        "rolling_bias": rolling_bias,
        "coverage_percent": valid_hours / expected_hours * 100,
        "complete_days": sum(value is not None for value in days),
        "daily_history": days,
        "historical_low": [low for low, _ in bounds],
        "historical_high": [high for _, high in bounds],
        "backtest_predictions": held_out,
        "unusual_days": unusual,
        "range_test_days": range_test_days,
        "range_test_hits": range_test_days - len(unusual),
        "range_test_percent": (range_test_days - len(unusual)) / range_test_days * 100
        if range_test_days
        else None,
        "forecast_interval_level_percent": INTERVAL_LEVEL_PERCENT,
        "forecast_interval_samples": len(interval_errors),
        "forecast_low": forecast_low,
        "forecast_high": forecast_high,
        "interval_test_days": len(interval_test_pairs),
        "interval_test_hits": interval_test_hits,
        "interval_test_percent": interval_test_hits / len(interval_test_pairs) * 100
        if interval_test_pairs
        else None,
        "scenario_30_days": _scenario(total, 30) if additive else None,
        "scenario_365_days": _scenario(total, 365) if additive else None,
        "adaptive": adaptive_forecast(days) if additive else None,
        "long_term": None,
        "long_term_unavailable_reason": None,
    }


def analyze(hours: Sequence[float | None]) -> Analytics:
    """Compare complete weeks and backtest a seven-day seasonal baseline.

    The 28 consecutive UTC days end at midnight. Backtesting withholds the
    final week. Empirical interval calibration uses weekday leave-one-out
    errors; its test coverage uses only the first three weeks. Longer scenarios
    assume the weekly rate stays unchanged.

    Raises:
        ValueError: The history does not contain exactly 28 days of hours.
    """
    clean = _clean(hours)
    days = _daily(clean)
    predictions = _forecast(days)
    return _summarize(
        days=days,
        valid_hours=sum(value is not None for value in clean),
        recent=_complete_sum(days[-DAYS_PER_WEEK:]),
        previous=_complete_sum(days[-2 * DAYS_PER_WEEK : -DAYS_PER_WEEK]),
        predictions=predictions,
        total=_complete_sum(predictions),
        held_out=_forecast(days[:-DAYS_PER_WEEK]),
        rolling_windows=_rolling_origin_windows(days),
        additive=True,
    )


def analyze_ratio(
    numerator: Sequence[float | None],
    denominator: Sequence[float | None],
    *,
    scale: float = 1.0,
) -> Analytics:
    """Analyze ratios of sums, not unweighted averages of hourly ratios.

    Only matching complete hours count. Weekly forecasts divide the predicted
    numerator by the predicted denominator. No ratio is reported for zero or
    negative denominators. Historical ranges are observed daily ratios, not
    prediction intervals. The empirical error band uses leave-one-out errors
    over these daily ratios.

    Raises:
        ValueError: Either history has a length other than 28 days.
    """
    top, bottom = _paired(_clean(numerator), _clean(denominator))
    top_days, bottom_days = _paired(_daily(top), _daily(bottom))
    top_prediction = _forecast(top_days)
    bottom_prediction = _forecast(bottom_days)
    return _summarize(
        days=_ratio_series(top_days, bottom_days, scale),
        valid_hours=sum(value is not None for value in top),
        recent=_ratio(
            _complete_sum(top_days[-DAYS_PER_WEEK:]),
            _complete_sum(bottom_days[-DAYS_PER_WEEK:]),
            scale,
        ),
        previous=_ratio(
            _complete_sum(top_days[-2 * DAYS_PER_WEEK : -DAYS_PER_WEEK]),
            _complete_sum(bottom_days[-2 * DAYS_PER_WEEK : -DAYS_PER_WEEK]),
            scale,
        ),
        predictions=_ratio_series(top_prediction, bottom_prediction, scale),
        total=_ratio(
            _complete_sum(top_prediction), _complete_sum(bottom_prediction), scale
        ),
        held_out=_ratio_series(
            _forecast(top_days[:-DAYS_PER_WEEK]),
            _forecast(bottom_days[:-DAYS_PER_WEEK]),
            scale,
        ),
        rolling_windows=_rolling_ratio_windows(top_days, bottom_days, scale),
        additive=False,
    )
