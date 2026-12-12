"""Select longer weekday forecast windows with rolling, independent validation."""

from __future__ import annotations

import math
from collections.abc import Sequence
from statistics import mean
from typing import Literal, TypedDict

HORIZONS = (28, 90, 180, 365)
ANNUAL_DAYS = 364
DAYS_PER_WEEK = 7
VALIDATION_WEEKS = 52
MIN_VALIDATION_WEEKS = 26
TEST_DAYS = 28
FORECAST_DAYS = 7
MIN_HISTORY_DAYS = 365 + VALIDATION_WEEKS * DAYS_PER_WEEK + TEST_DAYS
MIN_WEEKDAY_SAMPLES = 2
MIN_RELATIVE_IMPROVEMENT = 0.05
ROUNDING_NOISE_ULPS = 128

ForecastModel = Literal["28_day", "90_day", "180_day", "365_day", "52_week_adjusted"]
MODELS: tuple[ForecastModel, ...] = (
    "28_day",
    "90_day",
    "180_day",
    "365_day",
    "52_week_adjusted",
)


class LongTermForecast(TypedDict):
    """Validation evidence and an optional alternative seven-day forecast."""

    model: ForecastModel
    history_days: int
    validation_windows: int
    validation_days: int
    coverage_percent: float
    selection_mae: dict[ForecastModel, float]
    daily: list[float | None]
    total: float | None
    test_days: int
    test_mae: float | None
    test_rmse: float | None
    test_bias: float | None
    baseline_test_mae: float | None
    baseline_test_rmse: float | None
    baseline_test_bias: float | None
    interval_level_percent: int
    interval_samples: int
    interval_test_days: int
    interval_test_hits: int
    interval_test_percent: float | None
    low: list[float | None]
    high: list[float | None]


def _weekday_mean(
    days: Sequence[float | None], origin: int, target: int, window: int
) -> float | None:
    """Average finite observations for the target weekday before the origin."""
    start = max(0, origin - window)
    samples = [
        value
        for index in range(start, origin)
        if index % DAYS_PER_WEEK == target % DAYS_PER_WEEK
        and (value := days[index]) is not None
        and math.isfinite(value)
    ]
    if len(samples) < MIN_WEEKDAY_SAMPLES:
        return None
    forecast = mean(samples)
    return forecast if math.isfinite(forecast) else None


def _predict(
    days: Sequence[float | None], origin: int, model: ForecastModel, horizon: int
) -> list[float | None]:
    """Forecast a window using only values before its origin."""
    predictions: list[float | None] = []
    for offset in range(horizon):
        target = origin + offset
        if model == "52_week_adjusted":
            recent = _weekday_mean(days, origin, target, 28)
            annual_index = target - ANNUAL_DAYS
            annual = days[annual_index] if 0 <= annual_index < origin else None
            if recent is not None and annual is not None and math.isfinite(annual):
                value = (recent + annual) / 2
                predictions.append(value if math.isfinite(value) else None)
            else:
                predictions.append(None)
        else:
            window = int(model.removesuffix("_day"))
            predictions.append(_weekday_mean(days, origin, target, window))
    return predictions


def _metrics(
    errors: Sequence[float],
) -> tuple[float | None, float | None, float | None]:
    if not errors:
        return None, None, None
    return (
        mean(abs(error) for error in errors),
        math.hypot(*(error / math.sqrt(len(errors)) for error in errors)),
        mean(errors),
    )


def long_term_forecast(days: Sequence[float | None]) -> LongTermForecast | None:
    """Compare 28/90/180/365-day and 52-week-adjusted weekday forecasts.

    The latest four weeks are a final holdout. Before that, models are compared
    on up to 52 rolling weekly origins. Every model sees each origin's past only,
    and all models are scored on the same complete weeks. A longer lookback is
    selected only when its validation MAE improves by at least five percent
    over the 28-day baseline. The final holdout never affects model selection.
    At least half a year of common validation weeks is required.

    Returns:
        Validation and holdout evidence plus the selected model's next-week
        forecast, or ``None`` when history or common validation coverage is
        insufficient.
    """
    if len(days) < MIN_HISTORY_DAYS:
        return None
    clean = [
        value if value is not None and math.isfinite(value) else None for value in days
    ]
    holdout_start = len(clean) - TEST_DAYS
    validation_start = holdout_start - VALIDATION_WEEKS * DAYS_PER_WEEK
    if validation_start < 365:
        return None

    scores: dict[ForecastModel, list[float]] = {model: [] for model in MODELS}
    windows = 0
    for origin in range(validation_start, holdout_start, DAYS_PER_WEEK):
        actual = clean[origin : origin + DAYS_PER_WEEK]
        candidates: dict[ForecastModel, list[float | None]] = {
            model: _predict(clean, origin, model, DAYS_PER_WEEK) for model in MODELS
        }
        if len(actual) != DAYS_PER_WEEK or any(value is None for value in actual):
            continue
        if any(
            len(prediction) != DAYS_PER_WEEK
            or any(value is None for value in prediction)
            for prediction in candidates.values()
        ):
            continue
        windows += 1
        for model, prediction in candidates.items():
            scores[model].extend(
                predicted - observed
                for predicted, observed in zip(prediction, actual, strict=True)
                if predicted is not None and observed is not None
            )
    if windows < MIN_VALIDATION_WEEKS:
        return None

    selection_mae: dict[ForecastModel, float] = {
        model: metrics[0]
        for model, errors in scores.items()
        if (metrics := _metrics(errors))[0] is not None
    }
    baseline = selection_mae.get("28_day")
    model: ForecastModel = "28_day"
    if baseline is not None and baseline > 0:
        best: ForecastModel = min(selection_mae, key=selection_mae.__getitem__)
        best_score = selection_mae[best]
        typical_value = mean(abs(value) for value in clean if value is not None)
        minimum_gain = max(
            baseline * MIN_RELATIVE_IMPROVEMENT,
            ROUNDING_NOISE_ULPS * math.ulp(typical_value),
        )
        if best != "28_day" and baseline - best_score >= minimum_gain:
            model = best

    test_actual = clean[holdout_start:]
    selected_test = _predict(clean, holdout_start, model, TEST_DAYS)
    baseline_test = _predict(clean, holdout_start, "28_day", TEST_DAYS)
    paired_test = [
        (index, selected - observed, baseline - observed)
        for index, (selected, baseline, observed) in enumerate(
            zip(selected_test, baseline_test, test_actual, strict=True)
        )
        if selected is not None and baseline is not None and observed is not None
    ]
    paired_indices = {index for index, _, _ in paired_test}
    selected_errors = [selected for _, selected, _ in paired_test]
    baseline_errors = [baseline for _, _, baseline in paired_test]
    future = _predict(clean, len(clean), model, FORECAST_DAYS)
    total = sum(value for value in future if value is not None)
    validation_errors = scores[model]
    interval_radius = (
        sorted(abs(error) for error in validation_errors)[
            math.ceil((len(validation_errors) + 1) * 0.9) - 1
        ]
        if len(validation_errors) >= 9
        else None
    )
    tested_bounds = [
        (observed, prediction - interval_radius, prediction + interval_radius)
        for index, (observed, prediction) in enumerate(
            zip(test_actual, selected_test, strict=True)
        )
        if index in paired_indices
        and observed is not None
        and prediction is not None
        and interval_radius is not None
    ]
    future_low = [
        value - interval_radius
        if value is not None and interval_radius is not None
        else None
        for value in future
    ]
    future_high = [
        value + interval_radius
        if value is not None and interval_radius is not None
        else None
        for value in future
    ]
    selected_mae, selected_rmse, selected_bias = _metrics(selected_errors)
    baseline_mae, baseline_rmse, baseline_bias = _metrics(baseline_errors)
    return {
        "model": model,
        "history_days": len(clean),
        "validation_windows": windows,
        "validation_days": len(scores[model]),
        "coverage_percent": sum(value is not None for value in clean)
        / len(clean)
        * 100,
        "selection_mae": selection_mae,
        "daily": future,
        "total": total if all(value is not None for value in future) else None,
        "test_days": len(selected_errors),
        "test_mae": selected_mae,
        "test_rmse": selected_rmse,
        "test_bias": selected_bias,
        "baseline_test_mae": baseline_mae,
        "baseline_test_rmse": baseline_rmse,
        "baseline_test_bias": baseline_bias,
        "interval_level_percent": 90,
        "interval_samples": len(validation_errors),
        "interval_test_days": len(tested_bounds),
        "interval_test_hits": sum(
            low <= observed <= high for observed, low, high in tested_bounds
        ),
        "interval_test_percent": (
            sum(low <= observed <= high for observed, low, high in tested_bounds)
            / len(tested_bounds)
            * 100
            if tested_bounds
            else None
        ),
        "low": future_low,
        "high": future_high,
    }
