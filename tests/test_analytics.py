"""Tests for the seasonal baseline, data coverage, and historical comparison."""

import pytest

from custom_components.electricity_lens.analytics import analyze, hourly_totals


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


def test_backtest_excludes_final_week() -> None:
    result = analyze([1.0] * 504 + [2.0] * 168)
    assert result["change_percent"] == 100
    assert result["next_week"] == [30] * 7
    assert result["mae"] == result["rmse"] == 24
    assert result["bias"] == -24


def test_missing_and_nonfinite() -> None:
    result = analyze([None] * 670 + [float("nan"), float("inf")])
    assert result["valid_hours"] == 0
    assert result["recent_week"] is None
    assert result["next_week"] == [None] * 7
    assert result["next_week_total"] is None
    assert result["backtest_days"] == 0
    assert result["mae"] is result["rmse"] is result["bias"] is None


def test_zero_and_negative_values() -> None:
    result = analyze([0.0] * 504 + [-1.0] * 168)
    assert result["previous_week"] == 0
    assert result["recent_week"] == -168
    assert result["change_percent"] is None
    assert result["next_week_total"] == -42


def test_hourly_totals() -> None:
    result = hourly_totals(
        {"a": {0: 2, 3600: 0, 7200: float("inf")}, "b": {0: -1, 3600: 0}},
        ["a", "b"],
        0,
    )
    assert result[:4] == [1, 0, None, None]
    assert len(result) == 672
    assert hourly_totals({}, [], 0) == [None] * 672
    assert (
        hourly_totals({"a": {0: 1e308}, "b": {0: 1e308}}, ["a", "b"], 0)[0] is None
    )


def test_invalid_length() -> None:
    with pytest.raises(ValueError, match="28 complete UTC days"):
        analyze([])
