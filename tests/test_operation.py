"""Tests for hourly operating period detection and incomplete observations."""

import pytest

from custom_components.electricity_lens.operation import (
    analyze_operation,
    analyze_power_operation,
)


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
    assert result["idle_energy_kwh"] == pytest.approx(0.03)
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
    assert analyze_operation([None], 100)["idle_energy_kwh"] is None
    result = analyze_operation([0.1, 0.1], 100)
    assert result["active_hours"] == 2
    assert result["excluded_periods"] == 1
    assert result["periods"] == []


def test_power_samples_find_time_weighted_bounded_periods() -> None:
    result = analyze_power_operation(
        [(0, 0), (60, 200), (120, 200), (180, 0), (240, 0)], 100
    )
    assert len(result["periods"]) == 1
    assert result["periods"][0]["start_timestamp"] == 60
    assert result["periods"][0]["end_timestamp"] == 180
    assert result["periods"][0]["energy_kwh"] == pytest.approx(0.0066667, abs=1e-7)
    assert result["active_hours"] == pytest.approx(120 / 3600)
    assert result["idle_hours"] == pytest.approx(120 / 3600)
    assert result["idle_energy_kwh"] == 0
    assert result["average_duration_hours"] == pytest.approx(120 / 3600)
    assert result["excluded_periods"] == 0


def test_power_gaps_and_unbounded_runs_are_excluded() -> None:
    gapped = analyze_power_operation([(0, 0), (60, 200), (120, 200), (2000, 0)], 100)
    assert gapped["periods"] == []
    assert gapped["excluded_periods"] == 1
    unbounded = analyze_power_operation([(0, 200), (60, 0), (120, 0)], 100)
    assert unbounded["periods"] == []
    assert unbounded["excluded_periods"] == 1
    open_at_end = analyze_power_operation([(0, 0), (60, 200), (120, 200)], 100)
    assert open_at_end["periods"] == []
    assert open_at_end["excluded_periods"] == 1


def test_power_idle_energy_uses_observed_intervals_only() -> None:
    result = analyze_power_operation([(0, 10), (600, 20), (1200, 20), (3000, 0)], 100)
    assert result["idle_hours"] == pytest.approx(1 / 3)
    assert result["idle_energy_kwh"] == pytest.approx(0.005)


def test_missing_and_out_of_range_power_readings_censor_periods() -> None:
    missing = analyze_power_operation(
        [(0, None), (60, 100), (120, 200), (180, 0), (240, 0)], 100
    )
    assert missing["periods"] == []
    assert missing["excluded_periods"] == 1
    out_of_range = analyze_power_operation([(0, 1_000_001), (60, 0)], 100)
    assert out_of_range["periods"] == []
    assert out_of_range["excluded_periods"] == 1


@pytest.mark.parametrize(
    ("samples", "threshold", "max_gap"),
    [
        ([(1, 0), (1, 1)], 100, 900),
        ([(float("nan"), 0)], 100, 900),
        ([], 0, 900),
        ([], 100, 3601),
    ],
)
def test_invalid_power_samples(
    samples: list[tuple[float, float | None]], threshold: float, max_gap: float
) -> None:
    with pytest.raises(ValueError, match="Invalid"):
        analyze_power_operation(samples, threshold, max_gap_seconds=max_gap)


@pytest.mark.parametrize("threshold", [0, -1, float("nan"), float("inf"), 1e7])
def test_invalid_threshold(threshold: float) -> None:
    with pytest.raises(ValueError, match="Invalid operating threshold"):
        analyze_operation([], threshold)
