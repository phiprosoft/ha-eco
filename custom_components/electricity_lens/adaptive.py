"""Compare weekday forecast models without using the final test week to select."""

from __future__ import annotations

import math
from collections.abc import Sequence
from statistics import mean
from typing import Literal, TypedDict

Model = Literal["mean", "recent_weighted", "last_week"]
MODELS: tuple[Model, ...] = ("mean", "recent_weighted", "last_week")
MIN_VALIDATION_DAYS = 5
WEEK = 7


class AdaptiveForecast(TypedDict):
    """Alternative forecast with independent holdout errors and selection evidence."""

    model: Model
    selection_days: int
    selection_mae: dict[Model, float]
    daily: list[float | None]
    total: float | None
    test_days: int
    test_mae: float | None
    test_rmse: float | None
    test_bias: float | None
    baseline_test_mae: float | None
    baseline_test_rmse: float | None
    baseline_test_bias: float | None


def _predict(days: Sequence[float | None], model: Model) -> list[float | None]:
    result: list[float | None] = []
    for offset in range(WEEK):
        observations = days[offset::WEEK]
        samples = [value for value in observations if value is not None]
        if len(samples) < 2:
            result.append(None)
        elif model == "last_week":
            result.append(observations[-1])
        elif model == "recent_weighted":
            # Use elapsed week weights, not the number of available observations.
            weighted = [
                (index, value)
                for index, value in enumerate(observations, start=1)
                if value is not None
            ]
            weight = sum(index for index, _ in weighted)
            result.append(sum(value * (index / weight) for index, value in weighted))
        else:
            result.append(mean(samples))
    return result


def adaptive_forecast(days: Sequence[float | None]) -> AdaptiveForecast:
    """Compare models on week three and evaluate the winner on week four.

    All candidates use exactly the same validation days. At least five common
    days are needed to select a different model; ties favor the baseline.
    The final forecast uses all four weeks, after the independent evaluation.
    This is an alternative forecast, not a calibrated prediction interval.

    Raises:
        ValueError: The history does not contain 28 daily slots.
    """
    if len(days) != 4 * WEEK:
        raise ValueError("Expected 28 daily slots")
    validation = days[2 * WEEK : 3 * WEEK]
    candidates: dict[Model, list[float | None]] = {
        model: _predict(days[: 2 * WEEK], model) for model in MODELS
    }
    comparable = [
        index
        for index, observed in enumerate(validation)
        if observed is not None
        and all(
            prediction is not None and math.isfinite(prediction - observed)
            for predictions in candidates.values()
            for prediction in [predictions[index]]
        )
    ]
    scores: dict[Model, float] = {}
    if len(comparable) >= MIN_VALIDATION_DAYS:
        for model, predictions in candidates.items():
            errors: list[float] = []
            for index in comparable:
                predicted, observed = predictions[index], validation[index]
                assert predicted is not None
                assert observed is not None
                errors.append(abs(predicted - observed))
            scores[model] = mean(errors)
    selected: Model = min(scores, key=lambda model: scores[model]) if scores else "mean"
    actual = days[3 * WEEK :]
    chosen = _predict(days[: 3 * WEEK], selected)
    baseline = _predict(days[: 3 * WEEK], "mean")
    paired_errors: list[float] = []
    baseline_errors: list[float] = []
    for predicted, reference, observed in zip(chosen, baseline, actual, strict=True):
        if (
            predicted is not None
            and reference is not None
            and observed is not None
            and math.isfinite(predicted - observed)
            and math.isfinite(reference - observed)
        ):
            paired_errors.append(predicted - observed)
            baseline_errors.append(reference - observed)
    forecast = _predict(days, selected)
    total = sum(value for value in forecast if value is not None)
    return {
        "model": selected,
        "selection_days": len(comparable),
        "selection_mae": scores,
        "daily": forecast,
        "total": total
        if all(value is not None for value in forecast) and math.isfinite(total)
        else None,
        "test_days": len(paired_errors),
        "test_mae": mean(abs(error) for error in paired_errors)
        if paired_errors
        else None,
        "test_rmse": math.hypot(
            *(error / math.sqrt(len(paired_errors)) for error in paired_errors)
        )
        if paired_errors
        else None,
        "test_bias": mean(paired_errors) if paired_errors else None,
        "baseline_test_mae": mean(abs(error) for error in baseline_errors)
        if baseline_errors
        else None,
        "baseline_test_rmse": math.hypot(
            *(error / math.sqrt(len(baseline_errors)) for error in baseline_errors)
        )
        if baseline_errors
        else None,
        "baseline_test_bias": mean(baseline_errors) if baseline_errors else None,
    }
