"""Test long-history forecast selection, missing data and final holdout isolation."""

import math

from custom_components.electricity_lens.long_term import long_term_forecast


def _annual_history(days: int = 757) -> list[float]:
    return [
        20 + 10 * math.cos(2 * math.pi * (index % 364) / 364) for index in range(days)
    ]


def test_52_week_adjustment_wins_a_repeating_seasonal_pattern() -> None:
    result = long_term_forecast(_annual_history())

    assert result is not None
    assert result["model"] == "52_week_adjusted"
    assert result["validation_windows"] == 52
    assert result["validation_days"] == 364
    assert (
        result["selection_mae"]["52_week_adjusted"] < result["selection_mae"]["28_day"]
    )
    assert result["test_days"] == 28
    assert result["test_mae"] is not None
    assert result["total"] is not None
    assert all(value is not None for value in result["daily"])
    assert result["interval_test_days"] == 28
    assert result["interval_test_percent"] is not None


def test_recent_28_day_model_wins_a_rising_trend() -> None:
    history = [5 + index / 10 for index in range(757)]

    result = long_term_forecast(history)

    assert result is not None
    assert result["model"] == "28_day"
    assert result["test_days"] == 28


def test_recorder_rounding_noise_does_not_select_a_longer_model() -> None:
    history = [
        sum(
            round((hour + 1) * 0.1, 8) - round(hour * 0.1, 8)
            for hour in range(day * 24, (day + 1) * 24)
        )
        for day in range(757)
    ]

    result = long_term_forecast(history)

    assert result is not None
    assert result["selection_mae"]["180_day"] < result["selection_mae"]["28_day"]
    assert result["model"] == "28_day"


def test_final_holdout_does_not_change_model_selection() -> None:
    history = _annual_history()
    changed_holdout = [*history[:-28], *([500.0] * 28)]

    ordinary = long_term_forecast(history)
    changed = long_term_forecast(changed_holdout)

    assert ordinary is not None
    assert changed is not None
    assert ordinary["model"] == changed["model"]
    assert ordinary["selection_mae"] == changed["selection_mae"]
    assert ordinary["test_mae"] != changed["test_mae"]


def test_missing_validation_week_is_excluded_for_every_model() -> None:
    history: list[float | None] = [*_annual_history()]
    history[365] = None

    result = long_term_forecast(history)

    assert result is not None
    assert result["validation_windows"] == 51
    assert result["validation_days"] == 357
    assert result["test_days"] == 27
    assert result["interval_test_days"] == 27


def test_missing_holdout_day_is_not_replaced_with_zero() -> None:
    history: list[float | None] = [*_annual_history()]
    history[-1] = None

    result = long_term_forecast(history)

    assert result is not None
    assert result["test_days"] == 27
    assert result["test_mae"] is not None


def test_requires_two_seasons_for_independent_validation() -> None:
    assert long_term_forecast(_annual_history(756)) is None


def test_incomplete_history_with_no_validation_coverage_returns_none() -> None:
    assert long_term_forecast([None] * 757) is None
