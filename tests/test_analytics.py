"""Tests for the seasonal baseline, data coverage, and historical comparison."""

import pytest

from custom_components.electricity_lens.analytics import (
    analyze,
    analyze_ratio,
    hourly_totals,
)


def test_weekly_pattern() -> None:
    hours = [float(day % 7 + 1) for day in range(28) for _ in range(24)]
    result = analyze(hours)
    assert result["valid_hours"] == 672
    assert result["recent_week"] == result["previous_week"] == 672
    assert result["change_percent"] == 0
    assert result["next_week"] == [24, 48, 72, 96, 120, 144, 168]
    assert result["next_week_total"] == 672
    assert result["backtest_days"] == 7
    assert result["mae"] == result["rmse"] == result["bias"] == 0
    assert result["range_test_days"] == result["range_test_hits"] == 7
    assert result["range_test_percent"] == 100


def test_backtest_excludes_final_week() -> None:
    result = analyze([1.0] * 504 + [2.0] * 168)
    assert result["change_percent"] == 100
    assert result["next_week"] == [30] * 7
    assert result["mae"] == result["rmse"] == 24
    assert result["bias"] == -24


def test_rolling_origin_backtests_include_two_out_of_sample_weeks() -> None:
    hours = [
        value
        for daily in (1.0, 2.0, 3.0, 4.0)
        for _ in range(7)
        for value in [daily] * 24
    ]
    result = analyze(hours)
    assert result["rolling_test_windows"] == 2
    assert result["rolling_test_days"] == 14
    assert result["rolling_mae"] == 42
    assert result["rolling_rmse"] == pytest.approx((1800) ** 0.5)
    assert result["rolling_bias"] == -42


def test_empirical_interval_uses_only_training_errors_for_holdout() -> None:
    result = analyze([1.0] * 504 + [2.0] * 168)
    assert result["forecast_interval_level_percent"] == 90
    assert result["forecast_interval_samples"] == 28
    assert result["forecast_low"] == [6] * 7
    assert result["forecast_high"] == [54] * 7
    assert result["interval_test_days"] == 7
    assert result["interval_test_hits"] == 0
    assert result["interval_test_percent"] == 0


def test_empirical_interval_is_unavailable_without_enough_errors() -> None:
    hours: list[float | None] = [None] * 672
    for day in range(15):
        hours[day * 24 : (day + 1) * 24] = [1.0] * 24
    result = analyze(hours)
    assert result["forecast_interval_samples"] == 3
    assert result["forecast_low"] == [None] * 7
    assert result["forecast_high"] == [None] * 7
    assert result["interval_test_days"] == 0
    assert result["interval_test_percent"] is None


def test_missing_and_nonfinite() -> None:
    result = analyze([None] * 670 + [float("nan"), float("inf")])
    assert result["valid_hours"] == 0
    assert result["recent_week"] is None
    assert result["next_week"] == [None] * 7
    assert result["next_week_total"] is None
    assert result["backtest_days"] == 0
    assert result["mae"] is result["rmse"] is result["bias"] is None
    assert result["range_test_days"] == result["range_test_hits"] == 0
    assert result["range_test_percent"] is None
    assert result["forecast_interval_samples"] == 0
    assert result["forecast_low"] == [None] * 7
    assert result["forecast_high"] == [None] * 7
    assert result["interval_test_percent"] is None


def test_zero_and_negative_values() -> None:
    result = analyze([0.0] * 504 + [-1.0] * 168)
    assert result["previous_week"] == 0
    assert result["recent_week"] == -168
    assert result["change_percent"] is None
    assert result["next_week_total"] == -42


def test_nonfinite_derived_change_and_scenario_are_unavailable() -> None:
    hours = [
        (1e-300 if day < 21 else 1e307) if hour == 0 else 0.0
        for day in range(28)
        for hour in range(24)
    ]
    result = analyze(hours)
    assert result["previous_week"] is not None
    assert result["recent_week"] is not None
    assert result["change_percent"] is None
    assert result["scenario_30_days"] is not None
    assert result["scenario_365_days"] is None


def test_extreme_errors_are_finite_or_excluded() -> None:
    def history(training: float, test: float) -> list[float]:
        return [
            (training if day < 21 else test) if hour == 0 else 0.0
            for day in range(28)
            for hour in range(24)
        ]

    large = analyze(history(0.0, 1e308))
    assert large["backtest_days"] == 7
    assert large["rmse"] == pytest.approx(1e308)
    assert large["adaptive"] is not None
    assert large["adaptive"]["test_rmse"] == pytest.approx(1e308)
    overflow = analyze(history(-1e308, 1e308))
    assert overflow["backtest_days"] == 0
    assert overflow["mae"] is overflow["rmse"] is overflow["bias"] is None
    assert overflow["adaptive"] is not None
    assert overflow["adaptive"]["test_days"] == 0
    assert overflow["adaptive"]["test_rmse"] is None


def test_hourly_totals() -> None:
    result = hourly_totals(
        {"a": {0: 2, 3600: 0, 7200: float("inf")}, "b": {0: -1, 3600: 0}},
        ["a", "b"],
        0,
    )
    assert result[:4] == [1, 0, None, None]
    assert len(result) == 672
    assert hourly_totals({}, [], 0) == [None] * 672
    assert hourly_totals({"a": {0: 1e308}, "b": {0: 1e308}}, ["a", "b"], 0)[0] is None


def test_invalid_length() -> None:
    with pytest.raises(ValueError, match="28 complete UTC days"):
        analyze([])


def test_forecast_details() -> None:
    result = analyze([1.0] * 504 + [2.0] * 168)
    assert result["coverage_percent"] == 100
    assert result["complete_days"] == 28
    assert result["daily_history"] == [24] * 21 + [48] * 7
    assert result["historical_low"] == [24] * 7
    assert result["historical_high"] == [48] * 7
    assert result["backtest_predictions"] == [24] * 7
    assert result["unusual_days"] == list(range(7))
    assert result["range_test_days"] == 7
    assert result["range_test_hits"] == 0
    assert result["range_test_percent"] == 0
    assert result["interval_test_days"] == 7
    assert result["interval_test_hits"] == 0
    assert result["interval_test_percent"] == 0
    assert result["scenario_30_days"] == 900
    assert result["scenario_365_days"] == 10950


def test_range_check_excludes_missing_days_and_insufficient_history() -> None:
    hours: list[float | None] = [1.0] * 672
    hours[0] = hours[7 * 24] = None
    hours[22 * 24] = None
    hours[23 * 24 : 24 * 24] = [2.0] * 24
    result = analyze(hours)
    assert result["range_test_days"] == 5
    assert result["range_test_hits"] == 4
    assert result["range_test_percent"] == 80
    assert result["unusual_days"] == [2]


def test_ratio_is_weighted_by_energy() -> None:
    # Each week contains six days at COP 4 and one high-load day at COP 2.
    numerator = ([4.0] * 144 + [20.0] * 24) * 4
    denominator = ([1.0] * 144 + [10.0] * 24) * 4
    result = analyze_ratio(numerator, denominator)
    assert result["recent_week"] == pytest.approx(44 / 16)
    assert result["next_week_total"] == pytest.approx(44 / 16)
    assert result["next_week"] == [4] * 6 + [2]
    assert result["mae"] == result["rmse"] == 0
    assert result["range_test_days"] == result["range_test_hits"] == 7
    assert result["range_test_percent"] == 100
    assert result["forecast_low"] == result["forecast_high"] == result["next_week"]
    assert result["interval_test_days"] == result["interval_test_hits"] == 7
    assert result["interval_test_percent"] == 100
    assert result["rolling_test_windows"] == 2
    assert result["rolling_test_days"] == 14
    assert (
        result["rolling_mae"] == result["rolling_rmse"] == result["rolling_bias"] == 0
    )
    assert result["scenario_30_days"] is None
    assert result["scenario_365_days"] is None


def test_ratio_missing_and_zero_denominator() -> None:
    result = analyze_ratio([1.0] * 672, [0.0] * 672)
    assert result["recent_week"] is None
    assert result["next_week_total"] is None
    assert result["coverage_percent"] == 100
    result = analyze_ratio([1.0] * 672, [None] * 672)
    assert result["coverage_percent"] == 0
    assert result["historical_low"] == [None] * 7
    assert result["unusual_days"] == []


def test_scaled_ratio() -> None:
    result = analyze_ratio([2.0] * 672, [10.0] * 672, scale=100)
    assert result["recent_week"] == 20
    assert result["next_week_total"] == 20
