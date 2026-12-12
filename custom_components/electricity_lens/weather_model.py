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
SELECTION_TRAIN_DAYS = HISTORY_DAYS - TEST_DAYS - VALIDATION_DAYS
HOURS = 24
MIN_TRAIN = 14
MIN_TEST = 5
MIN_DEGREE_SPREAD = 2.0


class HeatingModel(TypedDict):
    """Nonnegative base demand and temperature sensitivity."""

    base_kwh: float
    kwh_per_degree_day: float
    min_degree_days: float
    max_degree_days: float


class WeatherEstimate(TypedDict):
    """An optional heating model and separate selection and test evidence."""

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
    daily: list[float | None]
    extrapolated_days: list[int]
    total: float | None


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


def weather_estimate(data: Mapping[str, object]) -> WeatherEstimate:
    """Fit a heating-only degree-day model on daily nonnegative demand.

    Past hourly temperatures and daily demand cover 28 UTC days; future
    temperatures cover the following seven UTC days. No missing day is
    filled. The first 14 days fit the weather model and constant-demand
    baseline; the following seven select whether the weather model is useful.
    The final seven days remain untouched for an independent comparison. If
    validation selects the weather model, it is refit on all 28 days for the
    forecast. This is an estimate, not a calibrated uncertainty interval.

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
    demand = _values(data.get("demand"), HISTORY_DAYS, low=0, high=1e9)
    past = _degree_days(
        _values(data.get("past_c"), HISTORY_DAYS * HOURS, low=-90, high=65), base
    )
    future = _degree_days(
        _values(data.get("future_c"), TEST_DAYS * HOURS, low=-90, high=65), base
    )
    selection_training = _pairs(
        demand[:SELECTION_TRAIN_DAYS], past[:SELECTION_TRAIN_DAYS]
    )
    selection = _pairs(
        demand[SELECTION_TRAIN_DAYS:-TEST_DAYS],
        past[SELECTION_TRAIN_DAYS:-TEST_DAYS],
    )
    training = _pairs(demand[:-TEST_DAYS], past[:-TEST_DAYS])
    testing = _pairs(demand[-TEST_DAYS:], past[-TEST_DAYS:])
    selection_model = _fit(selection_training)
    selection_errors: list[float] = []
    selection_baseline: list[float] = []
    if selection_model is not None and selection_training:
        selection_average = mean(y for _, y in selection_training)
        selection_errors = [
            _predict(selection_model, degrees) - observed
            for degrees, observed in selection
        ]
        selection_baseline = [selection_average - observed for _, observed in selection]
    validated = len(selection_errors) >= MIN_TEST and mean(
        map(abs, selection_errors)
    ) <= mean(map(abs, selection_baseline))

    # This final week is measured after selection and does not decide whether
    # the model is enabled.
    held_out = _fit(training)
    errors: list[float] = []
    baseline: list[float] = []
    if held_out is not None and testing:
        average = mean(y for _, y in training)
        errors = [_predict(held_out, x) - y for x, y in testing]
        baseline = [average - y for _, y in testing]
    model = _fit(_pairs(demand, past)) if held_out is not None and validated else None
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
        "train_days": len(training),
        "selection_train_days": len(selection_training),
        "selection_days": len(selection_errors),
        "selection_mae": mean(map(abs, selection_errors)) if selection_errors else None,
        "baseline_selection_mae": mean(map(abs, selection_baseline))
        if selection_baseline
        else None,
        "test_days": len(errors),
        "test_mae": mean(map(abs, errors)) if errors else None,
        "baseline_mae": mean(map(abs, baseline)) if baseline else None,
        "test_rmse": math.hypot(*(error / math.sqrt(len(errors)) for error in errors))
        if errors
        else None,
        "baseline_rmse": math.hypot(
            *(error / math.sqrt(len(baseline)) for error in baseline)
        )
        if baseline
        else None,
        "test_bias": mean(errors) if errors else None,
        "baseline_bias": mean(baseline) if baseline else None,
        "daily": predictions,
        "extrapolated_days": extrapolated,
        "total": sum(value for value in predictions if value is not None)
        if all(value is not None for value in predictions)
        else None,
    }
