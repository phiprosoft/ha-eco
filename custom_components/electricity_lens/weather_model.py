"""Temperature-dependent daily energy estimates with leakage-free validation."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from statistics import mean
from typing import TypedDict, cast

from .planning import InputError

HISTORY_DAYS = 28
TEST_DAYS = 7
VALIDATION_DAYS = 7
WEATHER_WINDOWS = (28, 90, 180, 365)
MAX_HISTORY_DAYS = max(WEATHER_WINDOWS) + TEST_DAYS + VALIDATION_DAYS
HOURS = 24
MIN_TRAIN = 14
MIN_TEST = 5
MIN_DEGREE_SPREAD = 2.0
MIN_TRAIN_COVERAGE = 0.7


class HeatingModel(TypedDict):
    """Nonnegative base demand and temperature sensitivity."""

    base_kwh: float
    kwh_per_degree_day: float
    min_degree_days: float
    max_degree_days: float


class WeatherEstimate(TypedDict):
    """Heating model, selected history window, and walk-forward evidence."""

    model: HeatingModel | None
    train_days: int
    selection_train_days: int
    selection_days: int
    selection_mae: float | None
    baseline_selection_mae: float | None
    test_days: int
    test_mae: float | None
    baseline_mae: float | None
    test_rmse: float | None
    baseline_rmse: float | None
    test_bias: float | None
    baseline_bias: float | None
    best_window_days: int | None
    selected_window_days: int | None
    window_comparisons: list[WeatherWindowComparison]
    daily: list[float | None]
    extrapolated_days: list[int]
    total: float | None


class WeatherWindowComparison(TypedDict):
    """Selection and independent test metrics for one history window."""

    window_days: int
    training_days: int
    training_coverage_percent: float
    test_training_days: int
    test_training_coverage_percent: float
    validation_days: int
    validation_coverage_percent: float
    validation_mae: float | None
    baseline_validation_mae: float | None
    validation_rmse: float | None
    baseline_validation_rmse: float | None
    validation_bias: float | None
    baseline_validation_bias: float | None
    test_days: int
    test_coverage_percent: float
    test_mae: float | None
    baseline_test_mae: float | None
    test_rmse: float | None
    baseline_test_rmse: float | None
    test_bias: float | None
    baseline_test_bias: float | None


def _values(raw: object, size: int, *, low: float, high: float) -> list[float | None]:
    if not isinstance(raw, list):
        raise InputError(f"Expected {size} values")
    values = cast(list[object], raw)
    if len(values) != size:
        raise InputError(f"Expected {size} values")
    return [
        float(value)
        if isinstance(value, int | float)
        and not isinstance(value, bool)
        and low <= value <= high
        else None
        for value in values
    ]


def _degree_days(values: Sequence[float | None], base: float) -> list[float | None]:
    result: list[float | None] = []
    for index in range(0, len(values), HOURS):
        day = values[index : index + HOURS]
        if any(value is None for value in day):
            result.append(None)
        else:
            result.append(
                mean(max(0.0, base - value) for value in day if value is not None)
            )
    return result


def _pairs(
    demand: Sequence[float | None], degrees: Sequence[float | None]
) -> list[tuple[float, float]]:
    return [
        (x, y)
        for y, x in zip(demand, degrees, strict=True)
        if x is not None and y is not None
    ]


def _fit(pairs: Sequence[tuple[float, float]]) -> HeatingModel | None:
    if len(pairs) < MIN_TRAIN:
        return None
    xs = [x for x, _ in pairs]
    ys = [y for _, y in pairs]
    low, high = min(xs), max(xs)
    if high - low < MIN_DEGREE_SPREAD:
        return None
    x_mean, y_mean = mean(xs), mean(ys)
    slope = sum((x - x_mean) * (y - y_mean) for x, y in pairs) / sum(
        (x - x_mean) ** 2 for x in xs
    )
    if slope <= 0:
        return None
    intercept = y_mean - slope * x_mean
    if intercept < 0:
        # With the intercept constrained to zero, refit the slope instead of
        # retaining the unconstrained line's slope at a different intercept.
        slope = sum(x * y for x, y in pairs) / sum(x * x for x in xs)
        intercept = 0.0
    return {
        "base_kwh": intercept,
        "kwh_per_degree_day": slope,
        "min_degree_days": low,
        "max_degree_days": high,
    }


def _predict(model: HeatingModel, degrees: float) -> float:
    return model["base_kwh"] + model["kwh_per_degree_day"] * degrees


def _residuals(
    model: HeatingModel | None,
    training: Sequence[tuple[float, float]],
    observed: Sequence[tuple[float, float]],
) -> tuple[list[float], list[float]]:
    if model is None or not training:
        return [], []
    average = mean(y for _, y in training)
    errors = [_predict(model, degrees) - value for degrees, value in observed]
    baseline = [average - value for _, value in observed]
    return errors, baseline


def _metrics(
    errors: Sequence[float],
) -> tuple[float | None, float | None, float | None]:
    if not errors:
        return None, None, None
    return (
        mean(map(abs, errors)),
        math.hypot(*(error / math.sqrt(len(errors)) for error in errors)),
        mean(errors),
    )


def _compare_window(
    window_days: int,
    *,
    demand: Sequence[float | None],
    temperatures: Sequence[float | None],
    validation: Sequence[tuple[float, float]],
    testing: Sequence[tuple[float, float]],
    validation_start: int,
    test_start: int,
) -> WeatherWindowComparison:
    """Measure one window on common validation and test periods."""
    validation_span = window_days - VALIDATION_DAYS - TEST_DAYS
    validation_from = validation_start - validation_span
    training = _pairs(
        demand[validation_from:validation_start],
        temperatures[validation_from:validation_start],
    )
    training_coverage = len(training) / validation_span
    selection_model = (
        _fit(training)
        if len(training) >= MIN_TRAIN and training_coverage >= MIN_TRAIN_COVERAGE
        else None
    )
    validation_errors, validation_baseline = _residuals(
        selection_model, training, validation
    )

    test_training_span = window_days - TEST_DAYS
    test_training_from = test_start - test_training_span
    test_training = _pairs(
        demand[test_training_from:test_start],
        temperatures[test_training_from:test_start],
    )
    test_training_coverage = len(test_training) / test_training_span
    test_model = (
        _fit(test_training)
        if len(test_training) >= MIN_TRAIN
        and test_training_coverage >= MIN_TRAIN_COVERAGE
        else None
    )
    test_errors, test_baseline = _residuals(test_model, test_training, testing)
    validation_mae, validation_rmse, validation_bias = _metrics(validation_errors)
    baseline_validation_mae, baseline_validation_rmse, baseline_validation_bias = (
        _metrics(validation_baseline)
    )
    test_mae, test_rmse, test_bias = _metrics(test_errors)
    baseline_test_mae, baseline_test_rmse, baseline_test_bias = _metrics(test_baseline)
    return {
        "window_days": window_days,
        "training_days": len(training),
        "training_coverage_percent": training_coverage * 100,
        "test_training_days": len(test_training),
        "test_training_coverage_percent": test_training_coverage * 100,
        "validation_days": len(validation_errors),
        "validation_coverage_percent": len(validation_errors) / VALIDATION_DAYS * 100,
        "validation_mae": validation_mae,
        "baseline_validation_mae": baseline_validation_mae,
        "validation_rmse": validation_rmse,
        "baseline_validation_rmse": baseline_validation_rmse,
        "validation_bias": validation_bias,
        "baseline_validation_bias": baseline_validation_bias,
        "test_days": len(test_errors),
        "test_coverage_percent": len(test_errors) / TEST_DAYS * 100,
        "test_mae": test_mae,
        "baseline_test_mae": baseline_test_mae,
        "test_rmse": test_rmse,
        "baseline_test_rmse": baseline_test_rmse,
        "test_bias": test_bias,
        "baseline_test_bias": baseline_test_bias,
    }


def weather_estimate(data: Mapping[str, object]) -> WeatherEstimate:
    """Compare heating models on shared validation and independent test weeks.

    Daily demand and hourly temperatures can cover up to 379 UTC days. Each
    available 28, 90, 180, or 365-day window ends before the same seven-day
    validation and seven-day test periods. The validation week selects a
    window only when its weather model beats the constant-demand baseline;
    the final week never affects that choice. A validated model is refit on
    the selected number of most recent days for the seven-day forecast. Missing
    values are never filled. This is an estimate, not a calibrated interval.

    Raises:
        InputError: The input lengths or heating base temperature are invalid.
    """
    base = data.get("base_c", 18)
    if (
        isinstance(base, bool)
        or not isinstance(base, int | float)
        or not 5 <= base <= 30
    ):
        raise InputError("Expected heating base temperature between 5 and 30 C")
    raw_demand = data.get("demand")
    if not isinstance(raw_demand, list):
        raise InputError(
            f"Expected between {HISTORY_DAYS} and {MAX_HISTORY_DAYS} demand values"
        )
    raw_demand_values = cast(list[object], raw_demand)
    if not HISTORY_DAYS <= len(raw_demand_values) <= MAX_HISTORY_DAYS:
        raise InputError(
            f"Expected between {HISTORY_DAYS} and {MAX_HISTORY_DAYS} demand values"
        )
    history_days = len(raw_demand_values)
    demand = _values(raw_demand_values, history_days, low=0, high=1e9)
    past = _degree_days(
        _values(data.get("past_c"), history_days * HOURS, low=-90, high=65), base
    )
    future = _degree_days(
        _values(data.get("future_c"), TEST_DAYS * HOURS, low=-90, high=65), base
    )
    validation_start = history_days - VALIDATION_DAYS - TEST_DAYS
    test_start = history_days - TEST_DAYS
    validation = _pairs(
        demand[validation_start:test_start], past[validation_start:test_start]
    )
    testing = _pairs(demand[test_start:], past[test_start:])
    comparisons = [
        _compare_window(
            window_days,
            demand=demand,
            temperatures=past,
            validation=validation,
            testing=testing,
            validation_start=validation_start,
            test_start=test_start,
        )
        for window_days in WEATHER_WINDOWS
        if window_days <= history_days
    ]
    candidates = [
        row
        for row in comparisons
        if row["validation_mae"] is not None
        and row["baseline_validation_mae"] is not None
    ]
    best = (
        min(candidates, key=lambda row: (row["validation_mae"], row["window_days"]))
        if candidates
        else None
    )
    best_window = best["window_days"] if best else None
    selected_window = (
        best_window
        if best
        and best["validation_days"] >= MIN_TEST
        and best["validation_mae"] is not None
        and best["baseline_validation_mae"] is not None
        and best["validation_mae"] <= best["baseline_validation_mae"]
        else None
    )
    selection_training_days = best["training_days"] if best else 0
    test_training_days = best["test_training_days"] if best else 0

    forecast_pairs = (
        _pairs(demand[-selected_window:], past[-selected_window:])
        if selected_window
        else []
    )
    model = (
        _fit(forecast_pairs)
        if selected_window
        and len(forecast_pairs) / selected_window >= MIN_TRAIN_COVERAGE
        else None
    )
    forecast_window = selected_window if model is not None else None
    predictions = [
        _predict(model, x) if model is not None and x is not None else None
        for x in future
    ]
    extrapolated = [
        index
        for index, x in enumerate(future)
        if model is not None
        and x is not None
        and not model["min_degree_days"] <= x <= model["max_degree_days"]
    ]
    return {
        "model": model,
        "train_days": test_training_days,
        "selection_train_days": selection_training_days,
        "selection_days": best["validation_days"] if best else 0,
        "selection_mae": best["validation_mae"] if best else None,
        "baseline_selection_mae": best["baseline_validation_mae"] if best else None,
        "test_days": best["test_days"] if best else 0,
        "test_mae": best["test_mae"] if best else None,
        "baseline_mae": best["baseline_test_mae"] if best else None,
        "test_rmse": best["test_rmse"] if best else None,
        "baseline_rmse": best["baseline_test_rmse"] if best else None,
        "test_bias": best["test_bias"] if best else None,
        "baseline_bias": best["baseline_test_bias"] if best else None,
        "best_window_days": best_window,
        "selected_window_days": forecast_window,
        "window_comparisons": comparisons,
        "daily": predictions,
        "extrapolated_days": extrapolated,
        "total": sum(value for value in predictions if value is not None)
        if all(value is not None for value in predictions)
        else None,
    }
