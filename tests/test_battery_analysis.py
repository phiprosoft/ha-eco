"""Battery accounting tests, including incomplete and inconsistent observations."""

import pytest

from custom_components.electricity_lens.battery_analysis import battery_analysis
from custom_components.electricity_lens.planning import InputError


def test_complete_balanced_battery() -> None:
    result = battery_analysis(
        {
            "charge": [10] * 28,
            "discharge": [8] * 28,
            "capacity_kwh": 10,
            "start_soc": 50,
            "end_soc": 50,
            "period_saving": 28,
            "investment": 1000,
            "annual_cost": 65,
        }
    )
    assert result["matched_days"] == 28
    assert result["coverage_percent"] == 100
    assert result["charge_kwh"] == 280
    assert result["discharge_kwh"] == 224
    assert result["balance_kwh"] == result["estimated_loss_kwh"] == 56
    assert result["throughput_kwh"] == 504
    assert result["stored_delta_kwh"] == 0
    assert result["balanced_efficiency_percent"] == 80
    assert result["equivalent_cycles"] == 22.4
    assert result["annual_cycle_scenario"] == pytest.approx(292)
    assert result["annual_net_saving"] == 300
    assert result["simple_payback_years"] == pytest.approx(10 / 3)
    assert result["saving_per_discharged_kwh"] == 0.125


def test_storage_change_and_inconsistent_balance() -> None:
    data = {
        "charge": [1] * 28,
        "discharge": [1] * 27 + [0],
        "capacity_kwh": 10,
        "start_soc": 20,
        "end_soc": 25,
    }
    result = battery_analysis(data)
    assert result["stored_delta_kwh"] == 0.5
    assert result["estimated_loss_kwh"] == 0.5
    assert result["balanced_efficiency_percent"] is None
    result = battery_analysis({**data, "end_soc": 50})
    assert result["estimated_loss_kwh"] is None


def test_missing_days_and_negative_values() -> None:
    result = battery_analysis(
        {
            "charge": [1] * 25 + [None, -1, float("inf")],
            "discharge": [0.8] * 28,
            "capacity_kwh": 10,
            "start_soc": 50,
            "end_soc": 50,
            "period_saving": -5,
        }
    )
    assert result["matched_days"] == 25
    assert result["charge_kwh"] == 25
    assert result["discharge_kwh"] == pytest.approx(20)
    assert result["estimated_loss_kwh"] is None
    assert result["annual_cycle_scenario"] is None
    assert result["saving_per_discharged_kwh"] is None
    assert result["simple_payback_years"] is None


def test_no_data_and_zero_charge() -> None:
    result = battery_analysis({"charge": [None] * 28, "discharge": [0] * 28})
    assert result["matched_days"] == 0
    assert result["charge_kwh"] is None
    assert result["discharge_kwh"] is None
    assert result["balance_kwh"] is None
    assert result["throughput_kwh"] is None
    assert result["equivalent_cycles"] is None
    assert result["stored_delta_kwh"] is None
    result = battery_analysis({"charge": [0] * 28, "discharge": [0] * 28})
    assert result["discharge_charge_percent"] is None
    assert result["balanced_efficiency_percent"] is None


@pytest.mark.parametrize(
    ("overrides", "error"),
    [
        ({"charge": None}, "daily energy slots"),
        ({"discharge": []}, "daily energy slots"),
        ({"capacity_kwh": 0}, "capacity_kwh"),
        ({"start_soc": 101}, "start_soc"),
        ({"end_soc": True}, "end_soc"),
        ({"period_saving": float("nan")}, "period_saving"),
        ({"investment": -1}, "investment"),
        ({"annual_cost": "5"}, "annual_cost"),
    ],
)
def test_invalid_inputs(overrides: dict[str, object], error: str) -> None:
    with pytest.raises(InputError, match=error):
        battery_analysis({"charge": [1] * 28, "discharge": [1] * 28, **overrides})
