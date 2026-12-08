"""Test independent adaptive forecast selection and held-out comparisons."""

import pytest

from custom_components.electricity_lens.adaptive import adaptive_forecast


def test_selects_recent_week_for_rising_demand() -> None:
    result = adaptive_forecast([10.0] * 7 + [20.0] * 7 + [30.0] * 7 + [40.0] * 7)
    assert result["model"] == "last_week"
    assert result["selection_days"] == 7
    assert result["selection_mae"]["mean"] == 15
    assert result["selection_mae"]["last_week"] == 10
    assert result["daily"] == [40] * 7
    assert result["total"] == 280
    assert result["test_days"] == 7
    assert result["test_mae"] == result["test_rmse"] == 10
    assert result["baseline_test_mae"] == 20


def test_selects_weighted_model() -> None:
    result = adaptive_forecast([0.0] * 7 + [3.0] * 7 + [2.0] * 7 + [2.0] * 7)
    assert result["model"] == "recent_weighted"
    assert result["selection_mae"]["recent_weighted"] == 0
    assert result["test_mae"] == pytest.approx(0)


def test_holdout_cannot_change_selection() -> None:
    training = [10.0] * 7 + [20.0] * 7 + [30.0] * 7
    low = adaptive_forecast(training + [0.0] * 7)
    high = adaptive_forecast(training + [100.0] * 7)
    assert low["model"] == high["model"] == "last_week"
    assert low["selection_mae"] == high["selection_mae"]
    assert low["test_mae"] != high["test_mae"]


def test_ties_prefer_baseline() -> None:
    result = adaptive_forecast([5.0] * 28)
    assert result["model"] == "mean"
    assert result["test_mae"] == result["baseline_test_mae"] == 0


def test_missing_validation_uses_baseline_without_fabricated_zeroes() -> None:
    result = adaptive_forecast([None] * 28)
    assert result["model"] == "mean"
    assert result["selection_days"] == 0
    assert result["selection_mae"] == {}
    assert result["test_days"] == 0
    assert result["test_mae"] is None
    assert result["test_rmse"] is None
    assert result["baseline_test_mae"] is None
    assert result["total"] is None
    assert result["daily"] == [None] * 7


def test_common_comparison_days_exclude_missing_week() -> None:
    result = adaptive_forecast(
        [10.0] * 7 + [20.0] * 7 + [30.0] * 7 + [None] + [40.0] * 6
    )
    assert result["model"] == "last_week"
    assert result["test_days"] == 6
    assert result["daily"][0] is None
    assert result["total"] is None


def test_invalid_history_length() -> None:
    with pytest.raises(ValueError, match="28 daily slots"):
        adaptive_forecast([])
