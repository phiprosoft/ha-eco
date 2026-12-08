"""Tests for the explicit planning, tariff, emissions and financial scenarios."""

import pytest

from custom_components.electricity_lens.planning import (
    InputError,
    economics,
    emissions,
    schedule,
    tariffs,
)


def test_schedule_uses_solar_and_opportunity_cost() -> None:
    result = schedule(
        {
            "prices": [0.4, 0.3, 0.2, 0.1],
            "surplus": [0, 0, 1, 1],
            "duration": 2,
            "energy": 2,
            "feed_in": 0.08,
        }
    )
    assert result["best"] == {
        "start_hour": 2,
        "end_hour": 4,
        "cost": pytest.approx(0.16),
        "grid_kwh": 0,
        "solar_kwh": 2,
    }
    assert result["saving"] == pytest.approx(0.54)
    assert result["valid_windows"] == 3


def test_schedule_negative_price_and_gaps() -> None:
    result = schedule({"prices": [None, -0.2, 0.1], "duration": 1, "energy": 1})
    assert result["best"] is not None
    assert result["best"]["start_hour"] == 1
    assert result["best"]["cost"] == -0.2
    assert result["reference"] is None
    assert result["saving"] is None
    assert schedule({"prices": [None], "duration": 1, "energy": 1})["best"] is None


@pytest.mark.parametrize(
    "data",
    [
        {"prices": [], "duration": 1, "energy": 1},
        {"prices": "0.1", "duration": 1, "energy": 1},
        {"prices": [True], "duration": 1, "energy": 1},
        {"prices": [float("nan")], "duration": 1, "energy": 1},
        {"prices": [0.1], "duration": 0, "energy": 1},
        {"prices": [0.1], "duration": 0.5, "energy": 1},
        {"prices": [0.1, 0.2], "duration": 1.5, "energy": 1},
        {"prices": [0.1], "duration": 1, "energy": -1},
        {"prices": [0.1], "duration": 1, "energy": 1, "surplus": [0, 1]},
        {"prices": [0.1], "duration": 1, "energy": 1, "surplus": [-1]},
        {"prices": [0.1], "duration": 1, "energy": 1, "reference_start": 1},
    ],
)
def test_invalid_schedule(data: dict[str, object]) -> None:
    with pytest.raises(InputError):
        schedule(data)


def test_economics_cash_flows_and_payback() -> None:
    result = economics(
        {
            "investment": 1000,
            "grants": 100,
            "annual_saving": 400,
            "annual_cost": 50,
            "years": 4,
            "replacement_year": 3,
            "replacement_cost": 100,
            "discount_pct": 5,
        }
    )
    assert result["cash_flow"] == [-900, 350, 350, 250, 350]
    assert result["nominal_balance"] == [-900, -550, -200, 50, 400]
    assert result["payback_year"] == 3
    assert result["discounted_payback_year"] == 4


def test_economics_growth_and_no_payback() -> None:
    result = economics(
        {
            "investment": 10000,
            "annual_saving": 100,
            "years": 2,
            "growth_pct": 10,
            "degradation_pct": 10,
        }
    )
    assert result["cash_flow"] == pytest.approx([-10000, 100, 99])
    assert result["payback_year"] is result["discounted_payback_year"] is None
    with pytest.raises(InputError):
        economics({"investment": 100, "annual_saving": 10, "replacement_cost": 5})


def test_tariff_comparison() -> None:
    result = tariffs(
        {
            "energy": [1, 3],
            "prices": [0.4, -0.1],
            "fixed_price": 0.3,
            "dynamic_fee": 0.1,
            "fixed_fee": 0.2,
        }
    )
    assert result["energy_kwh"] == 4
    assert result["dynamic_cost"] == pytest.approx(0.2)
    assert result["fixed_cost"] == pytest.approx(1.4)
    assert result["saving"] == pytest.approx(1.2)


def test_emissions() -> None:
    assert emissions({"energy": [1, 2], "intensity": [0.2, 0.4]}) == {
        "energy_kwh": 3,
        "emissions_kg": 1,
    }
    with pytest.raises(InputError):
        emissions({"energy": [1, 2], "intensity": [0.2]})
    with pytest.raises(InputError):
        emissions({"energy": [1, 2], "intensity": [None, 0.2]})
