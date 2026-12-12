"""Tests for weather-dependent daily demand and independent validation."""

import pytest

from custom_components.electricity_lens.planning import InputError
from custom_components.electricity_lens.weather_model import weather_estimate


def _data() -> dict[str, object]:
    temperatures = [2, 4, 6, 8, 10, 12, 14] * 4
    return {
        "demand": [2 + 3 * (18 - t) for t in temperatures],
        "past_c": [t for t in temperatures for _ in range(24)],
        "future_c": [6] * 168,
    }


def test_heating_model() -> None:
    result = weather_estimate(_data())
    assert result["model"] == {
        "base_kwh": 2,
        "kwh_per_degree_day": 3,
        "min_degree_days": 4,
        "max_degree_days": 16,
    }
    assert result["train_days"] == 21
    assert result["selection_train_days"] == 14
    assert result["selection_days"] == 7
    assert result["selection_mae"] == 0
    assert result["baseline_selection_mae"] == pytest.approx(72 / 7)
    assert result["test_days"] == 7
    assert result["test_mae"] == 0
    assert result["baseline_mae"] == pytest.approx(72 / 7)
    assert result["test_rmse"] == 0
    assert result["baseline_rmse"] == pytest.approx(12)
    assert result["test_bias"] == 0
    assert result["baseline_bias"] == 0
    assert result["daily"] == [38] * 7
    assert result["total"] == 266
    assert result["best_window_days"] == 28
    assert result["selected_window_days"] == 28


def test_long_windows_share_the_same_validation_and_test_weeks() -> None:
    temperatures = ([2, 4, 6, 8, 10, 12, 14] * 55)[:379]
    result = weather_estimate(
        {
            "demand": [2 + 3 * (18 - temperature) for temperature in temperatures],
            "past_c": [temperature for temperature in temperatures for _ in range(24)],
            "future_c": [6] * 168,
        }
    )

    assert [row["window_days"] for row in result["window_comparisons"]] == [
        28,
        90,
        180,
        365,
    ]
    for row in result["window_comparisons"]:
        assert row["validation_days"] == 7
        assert row["validation_coverage_percent"] == 100
        assert row["validation_mae"] == pytest.approx(0)
        assert row["test_days"] == 7
        assert row["test_coverage_percent"] == 100
        assert row["test_mae"] == pytest.approx(0)
    assert result["best_window_days"] == 28
    assert result["selected_window_days"] == 28
    assert result["model"] is not None
    assert result["daily"] == [38] * 7


def test_unavailable_long_windows_are_not_reported() -> None:
    temperatures = ([2, 4, 6, 8, 10, 12, 14] * 52)[:364]
    result = weather_estimate(
        {
            "demand": [2 + 3 * (18 - temperature) for temperature in temperatures],
            "past_c": [temperature for temperature in temperatures for _ in range(24)],
            "future_c": [6] * 168,
        }
    )
    assert [row["window_days"] for row in result["window_comparisons"]] == [28, 90, 180]


def test_long_window_with_insufficient_training_coverage_is_not_selected() -> None:
    temperatures = ([2, 4, 6, 8, 10, 12, 14] * 55)[:379]
    demand: list[float | None] = [None] * 379
    demand[-28:] = [2 + 3 * (18 - temperature) for temperature in temperatures[-28:]]
    past: list[float | None] = [None] * (379 * 24)
    past[-28 * 24 :] = [
        temperature for temperature in temperatures[-28:] for _ in range(24)
    ]
    result = weather_estimate({"demand": demand, "past_c": past, "future_c": [6] * 168})

    assert result["best_window_days"] == 28
    assert result["selected_window_days"] == 28
    assert [row["validation_days"] for row in result["window_comparisons"]] == [
        7,
        0,
        0,
        0,
    ]


def test_negative_intercept_refits_slope_at_zero() -> None:
    degrees = [4, 6, 8, 10, 12, 14, 16] * 4
    demand = [degree - 4 for degree in degrees]
    result = weather_estimate(
        {
            "demand": demand,
            "past_c": [18 - degree for degree in degrees for _ in range(24)],
            "future_c": [8] * 168,
        }
    )
    expected_slope = sum(x * y for x, y in zip(degrees, demand, strict=True)) / sum(
        x * x for x in degrees
    )
    assert result["model"] is not None
    assert result["model"]["base_kwh"] == 0
    assert result["model"]["kwh_per_degree_day"] == pytest.approx(expected_slope)
    assert result["daily"] == pytest.approx([10 * expected_slope] * 7)
    old_error = sum((x - y) ** 2 for x, y in zip(degrees, demand, strict=True))
    new_error = sum(
        (expected_slope * x - y) ** 2 for x, y in zip(degrees, demand, strict=True)
    )
    assert new_error < old_error


def test_holdout_and_extrapolation() -> None:
    data = _data()
    data["demand"] = [2 + 3 * (18 - t) for t in [2, 4, 6, 8, 10, 12, 14] * 3] + [
        100
    ] * 7
    data["future_c"] = [-10] * 24 + [None] + [6] * 143
    result = weather_estimate(data)
    assert result["test_mae"] == 68
    assert result["test_bias"] == -68
    assert result["test_rmse"] == pytest.approx((68**2 + 12**2) ** 0.5)
    assert result["extrapolated_days"] == [0]
    assert result["daily"][1] is None
    assert result["total"] is None


def test_weather_selection_does_not_use_the_independent_test_week() -> None:
    temperatures = [2, 4, 6, 8, 10, 12, 14] * 4
    demand = [2 + 3 * (18 - temperature) for temperature in temperatures[:14]]
    demand.extend([32] * 7)
    demand.extend(2 + 3 * (18 - temperature) for temperature in temperatures[21:])
    result = weather_estimate(
        {
            "demand": demand,
            "past_c": [temperature for temperature in temperatures for _ in range(24)],
            "future_c": [6] * 168,
        }
    )
    assert result["test_days"] == 7
    assert result["test_mae"] is not None
    assert result["baseline_mae"] is not None
    assert result["selection_mae"] is not None
    assert result["baseline_selection_mae"] == 0
    assert result["test_rmse"] is not None
    assert result["baseline_rmse"] is not None
    assert result["test_bias"] is not None
    assert result["baseline_bias"] is not None
    # The independent test happens to favor weather, but validation did not.
    assert result["test_mae"] < result["baseline_mae"]
    assert result["model"] is None
    assert result["daily"] == [None] * 7
    assert result["total"] is None


def test_weather_model_needs_five_complete_validation_days() -> None:
    data = _data()
    temperatures: list[float | None] = [
        temperature for temperature in [2, 4, 6, 8, 10, 12, 14] * 4 for _ in range(24)
    ]
    temperatures[14 * 24 : 17 * 24] = [None] * (3 * 24)
    data["past_c"] = temperatures
    result = weather_estimate(data)
    assert result["selection_days"] == 4
    assert result["selection_mae"] is not None
    assert result["test_days"] == 7
    assert result["test_mae"] is not None
    assert result["model"] is None
    assert result["daily"] == [None] * 7
    assert result["total"] is None


def test_weather_errors_use_same_complete_days_and_signed_residuals() -> None:
    data = _data()
    demand = list(data["demand"])  # type: ignore[arg-type]
    demand[-7:] = [55, 42, None, 31, 25, 20, 7]
    data["demand"] = demand
    result = weather_estimate(data)
    # Training mean is 32; omit the missing third holdout day for both models.
    weather_errors = [-5, 2, 1, 1, 0, 7]
    baseline_errors = [-23, -10, 1, 7, 12, 25]
    assert result["test_days"] == 6
    for prefix, errors in (("test", weather_errors), ("baseline", baseline_errors)):
        assert result[f"{prefix}_mae"] == pytest.approx(sum(map(abs, errors)) / 6)
        assert result[f"{prefix}_rmse"] == pytest.approx(
            (sum(error**2 for error in errors) / 6) ** 0.5
        )
        assert result[f"{prefix}_bias"] == pytest.approx(sum(errors) / 6)


def test_insufficient_or_unrelated_training() -> None:
    for past, demand in (
        ([None] * 672, [1] * 28),
        ([10] * 672, [1] * 28),
        (_data()["past_c"], [1] * 28),
    ):
        result = weather_estimate({**_data(), "past_c": past, "demand": demand})
        assert result["model"] is None
        assert result["daily"] == [None] * 7
        assert result["test_mae"] is None


def test_invalid_values_are_missing() -> None:
    result = weather_estimate(
        {**_data(), "future_c": [True, 100, float("nan"), "6"] + [6] * 164}
    )
    assert result["daily"][0] is None
    assert result["total"] is None


@pytest.mark.parametrize(
    ("overrides", "error"),
    [
        ({"base_c": False}, "heating base"),
        ({"base_c": 40}, "heating base"),
        ({"demand": []}, "between 28 and 379 demand values"),
        ({"demand": [1] * 380}, "between 28 and 379 demand values"),
        ({"past_c": None}, "672 values"),
        ({"future_c": []}, "168 values"),
    ],
)
def test_invalid_inputs(overrides: dict[str, object], error: str) -> None:
    with pytest.raises(InputError, match=error):
        weather_estimate({**_data(), **overrides})
