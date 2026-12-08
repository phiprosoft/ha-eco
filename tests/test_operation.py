"""Tests for hourly operating period detection and incomplete observations."""

import pytest

from custom_components.electricity_lens.operation import analyze_operation


def test_complete_periods_and_idle_power() -> None:
    result = analyze_operation([0.01, 0.2, 0.3, 0.01, 0.4, 0.01], 100)
    assert result["periods"] == [
        {"start_hour": 1, "end_hour": 3, "energy_kwh": 0.5},
        {"start_hour": 4, "end_hour": 5, "energy_kwh": 0.4},
    ]
    assert result["average_energy_kwh"] == pytest.approx(0.45)
    assert result["median_energy_kwh"] == pytest.approx(0.45)
    assert result["average_duration_hours"] == 1.5
    assert result["idle_average_watts"] == 10
    assert result["valid_hours"] == 6
    assert result["active_hours"] == result["idle_hours"] == 3
    assert result["excluded_periods"] == 0


def test_missing_values_and_edges_censor_periods() -> None:
    result = analyze_operation(
        [0.2, 0, 0.3, None, 0.2, 0, float("nan"), -1, 0, 0.2], 100
    )
    assert result["periods"] == []
    assert result["excluded_periods"] == 4
    assert result["valid_hours"] == 7
    assert result["average_energy_kwh"] is None
    assert result["median_energy_kwh"] is None
    assert result["average_duration_hours"] is None


def test_missing_and_all_active() -> None:
    assert analyze_operation([None], 100)["idle_average_watts"] is None
    result = analyze_operation([0.1, 0.1], 100)
    assert result["active_hours"] == 2
    assert result["excluded_periods"] == 1
    assert result["periods"] == []


@pytest.mark.parametrize("threshold", [0, -1, float("nan"), float("inf"), 1e7])
def test_invalid_threshold(threshold: float) -> None:
    with pytest.raises(ValueError, match="Invalid operating threshold"):
        analyze_operation([], threshold)
