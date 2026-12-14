"""Tests for the explicit planning, tariff, emissions and financial scenarios."""

import pytest

from custom_components.electricity_lens.planning import (
    InputError,
    economics,
    emissions,
    schedule,
    schedule_intervals,
    tariffs,
)
from custom_components.electricity_lens.portfolio import simulate_portfolio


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


def test_hourly_schedule_grid_only_choice_preserves_legacy_api_behavior() -> None:
    data = {"prices": [0.2], "duration": 1, "energy": 1}
    # Requests predating the choice keep their established zero-surplus behavior.
    legacy = schedule(data)["best"]
    grid_only = schedule({**data, "grid_only": True})["best"]
    assert legacy is not None
    assert grid_only is not None
    assert legacy["cost"] == 0.2
    assert grid_only["cost"] == 0.2
    with pytest.raises(InputError, match="explicitly select grid-only"):
        schedule({**data, "grid_only": False})
    with pytest.raises(InputError, match="boolean"):
        schedule({**data, "grid_only": "true"})
    with pytest.raises(InputError, match="not both"):
        schedule({**data, "surplus": [0], "grid_only": True})


def test_quarter_hour_schedule_accounts_for_energy_and_missing_slots() -> None:
    result = schedule_intervals(
        {
            "slot_minutes": 15,
            "prices": [0.4, None, -0.2, 0.1, 0.3],
            "surplus": [0, 0, 0, 0.5, 0],
            "duration_slots": 2,
            "energy": 1,
            "feed_in": 0.05,
        }
    )
    assert result["slot_minutes"] == 15
    assert result["valid_windows"] == 2
    assert result["reference"] is None
    assert result["saving"] is None
    assert result["best"] == {
        "start_slot": 2,
        "end_slot": 4,
        "cost": pytest.approx(-0.075),
        "grid_kwh": 0.5,
        "solar_kwh": 0.5,
    }


def test_portfolio_optimizes_combined_devices_inside_comfort_windows() -> None:
    result = simulate_portfolio(
        {
            "slot_minutes": 60,
            "prices": [0.4, 0.1, 0.3, 0.2],
            "grid_only": True,
            "feed_in": 0.05,
            "devices": [
                {
                    "id": "washer",
                    "profile": [0.5, 0.5],
                    "earliest_slot": 0,
                    "latest_slot": 4,
                    "reference_start_slot": 0,
                },
                {
                    "id": "dishwasher",
                    "profile": [1],
                    "earliest_slot": 1,
                    "latest_slot": 4,
                    "reference_start_slot": 2,
                },
            ],
        }
    )

    assert result["best"] is not None
    assert result["best"]["starts"] == {"washer": 1, "dishwasher": 1}
    assert result["best"]["grid_kwh"] == pytest.approx(2)
    assert result["best"]["cost"] == pytest.approx(0.3)
    assert result["reference"]["starts"] == {"washer": 0, "dishwasher": 2}
    assert result["saving"] == pytest.approx(0.25)
    assert result["evaluated_schedules"] <= 9
    assert result["search"] == "coordinate_descent"


def test_portfolio_limits_combined_device_power_and_exposes_invalid_reference() -> None:
    data = {
        "slot_minutes": 60,
        "prices": [0.1, 0.4],
        "grid_only": True,
        "max_device_power_kw": 1,
        "devices": [
            {"id": "washer", "profile": [1], "reference_start_slot": 0},
            {"id": "dryer", "profile": [1], "reference_start_slot": 0},
        ],
    }
    result = simulate_portfolio(data)

    assert result["best"] is not None
    assert set(result["best"]["starts"].values()) == {0, 1}
    assert result["best"]["peak_device_power_kw"] == pytest.approx(1)
    assert result["best"]["cost"] == pytest.approx(0.5)
    assert result["reference"]["limit_excess_kwh"] == pytest.approx(1)
    assert result["saving"] is None

    impossible = simulate_portfolio({**data, "max_device_power_kw": 0.5})
    assert impossible["best"] is None
    assert impossible["saving"] is None


def test_portfolio_storage_obeys_power_capacity_losses_and_cost() -> None:
    result = simulate_portfolio(
        {
            "slot_minutes": 15,
            "prices": [0.5, 0.5],
            "surplus": [2, 0],
            "feed_in": 0.05,
            "devices": [
                {
                    "id": "heater",
                    "profile": [1],
                    "earliest_slot": 1,
                    "latest_slot": 2,
                }
            ],
            "storage": {
                "capacity_kwh": 2,
                "initial_soc_kwh": 0,
                "reserve_kwh": 0,
                "charge_power_kw": 4,
                "discharge_power_kw": 4,
                "round_trip_efficiency": 0.81,
            },
        }
    )

    assert result["best"] is not None
    assert result["best"]["battery_charge_kwh"] == pytest.approx(1)
    assert result["best"]["battery_discharge_kwh"] == pytest.approx(0.81)
    assert result["best"]["battery_loss_kwh"] == pytest.approx(0.19)
    assert result["best"]["grid_kwh"] == pytest.approx(0.19)
    assert result["best"]["final_soc_kwh"] == pytest.approx(0)
    assert result["best"]["cost"] == pytest.approx(0.145)


def test_portfolio_can_save_stored_energy_for_expensive_intervals() -> None:
    result = simulate_portfolio(
        {
            "slot_minutes": 60,
            "prices": [0.1, 0.5],
            "grid_only": True,
            "feed_in": 0.05,
            "devices": [{"id": "load", "profile": [1, 1]}],
            "storage": {
                "capacity_kwh": 1,
                "initial_soc_kwh": 1,
                "charge_power_kw": 1,
                "discharge_power_kw": 1,
                "round_trip_efficiency": 1,
            },
        }
    )

    assert result["reference"]["battery_strategy"] == "self_consumption"
    assert result["reference"]["cost"] == pytest.approx(0.55)
    assert result["best"] is not None
    assert result["best"]["battery_strategy"] == "price_threshold"
    assert result["best"]["battery_discharge_slots"] == pytest.approx([0, 1])
    assert result["best"]["cost"] == pytest.approx(0.15)
    assert result["saving"] == pytest.approx(0.4)


def test_portfolio_threshold_handles_negative_prices_and_reserve() -> None:
    result = simulate_portfolio(
        {
            "slot_minutes": 60,
            "prices": [-0.1, 0.5],
            "grid_only": True,
            "feed_in": 0.05,
            "devices": [{"id": "load", "profile": [1, 1]}],
            "storage": {
                "capacity_kwh": 1,
                "initial_soc_kwh": 1,
                "reserve_kwh": 0.5,
                "charge_power_kw": 1,
                "discharge_power_kw": 1,
                "round_trip_efficiency": 1,
            },
        }
    )

    assert result["best"] is not None
    assert result["best"]["battery_strategy"] == "price_threshold"
    assert result["best"]["battery_discharge_slots"] == pytest.approx([0, 0.5])
    assert result["best"]["final_soc_kwh"] == pytest.approx(0.5)
    assert result["best"]["cost"] == pytest.approx(0.175)


def test_portfolio_alternative_starting_plans_escape_local_minimum() -> None:
    result = simulate_portfolio(
        {
            "slot_minutes": 60,
            "prices": [0.5] * 5,
            "surplus": [1, 1, 0.5, 1, 0.5],
            "feed_in": 0.05,
            "devices": [
                {"id": "washer", "profile": [1, 0.5], "reference_start_slot": 3},
                {"id": "dryer", "profile": [1, 0.5], "reference_start_slot": 2},
                {"id": "dishwasher", "profile": [1, 1], "reference_start_slot": 2},
            ],
        }
    )

    assert result["best"] is not None
    assert result["best"]["cost"] == pytest.approx(0.7)
    assert result["best"]["cost"] < result["reference"]["cost"]


def test_portfolio_storage_respects_capacity_and_reserve() -> None:
    capacity_limited = simulate_portfolio(
        {
            "slot_minutes": 15,
            "prices": [0.2, 0.4],
            "surplus": [2, 0],
            "feed_in": 0.05,
            "devices": [
                {"id": "heater", "profile": [1], "earliest_slot": 1, "latest_slot": 2}
            ],
            "storage": {
                "capacity_kwh": 0.5,
                "initial_soc_kwh": 0,
                "reserve_kwh": 0,
                "charge_power_kw": 4,
                "discharge_power_kw": 4,
                "round_trip_efficiency": 1,
            },
        }
    )
    reserve_limited = simulate_portfolio(
        {
            "slot_minutes": 15,
            "prices": [0.4],
            "surplus": [0],
            "feed_in": 0.05,
            "devices": [{"id": "heater", "profile": [1], "latest_slot": 1}],
            "storage": {
                "capacity_kwh": 1,
                "initial_soc_kwh": 1,
                "reserve_kwh": 0.5,
                "charge_power_kw": 4,
                "discharge_power_kw": 4,
                "round_trip_efficiency": 1,
            },
        }
    )

    assert capacity_limited["best"] is not None
    assert reserve_limited["best"] is not None
    assert capacity_limited["best"]["battery_charge_kwh"] == pytest.approx(0.5)
    assert capacity_limited["best"]["battery_discharge_kwh"] == pytest.approx(0.5)
    assert capacity_limited["best"]["grid_kwh"] == pytest.approx(0.5)
    assert reserve_limited["best"]["battery_discharge_kwh"] == pytest.approx(0.5)
    assert reserve_limited["best"]["final_soc_kwh"] == pytest.approx(0.5)


def test_portfolio_values_energy_left_in_storage_consistently() -> None:
    result = simulate_portfolio(
        {
            "slot_minutes": 60,
            "prices": [0.2, 0.2],
            "surplus": [0, 1],
            "feed_in": 0.1,
            "devices": [
                {
                    "id": "washer",
                    "profile": [1],
                    "reference_start_slot": 0,
                }
            ],
            "storage": {
                "capacity_kwh": 1,
                "initial_soc_kwh": 0,
                "charge_power_kw": 1,
                "discharge_power_kw": 1,
                "round_trip_efficiency": 1,
            },
        }
    )

    assert result["reference"]["final_soc_kwh"] == pytest.approx(1)
    assert result["reference"]["cost"] == pytest.approx(0.2)
    assert result["best"] is not None
    assert result["best"]["cost"] == pytest.approx(0.1)
    assert result["saving"] == pytest.approx(0.1)


def test_portfolio_rejects_missing_tariffs_and_uncomfortable_reference() -> None:
    base = {
        "slot_minutes": 60,
        "prices": [0.2, None],
        "grid_only": True,
        "devices": [{"id": "heater", "profile": [1], "latest_slot": 2}],
    }
    with pytest.raises(InputError, match="Complete tariff"):
        simulate_portfolio(base)

    with pytest.raises(InputError, match="Reference start"):
        simulate_portfolio(
            {
                **base,
                "prices": [0.2, 0.1],
                "devices": [
                    {
                        "id": "heater",
                        "profile": [1, 1],
                        "earliest_slot": 0,
                        "latest_slot": 2,
                        "reference_start_slot": 1,
                    }
                ],
            }
        )


@pytest.mark.parametrize(
    ("devices", "message"),
    [
        ([], "Supply between"),
        (None, "Supply between"),
        (
            [{"id": f"device-{index}", "profile": [1]} for index in range(9)],
            "Supply between",
        ),
        ([None], "Each device"),
        ([{"id": "", "profile": [1]}], "short unique ID"),
        (
            [{"id": "heater", "profile": [1]}, {"id": "heater", "profile": [1]}],
            "unique",
        ),
        ([{"id": "heater"}], "hourly list"),
        ([{"id": "heater", "profile": [None]}], "profiles must be complete"),
        ([{"id": "heater", "profile": [0]}], "must use energy"),
        (
            [{"id": "heater", "profile": [1, 1], "latest_slot": 1}],
            "shorter than its profile",
        ),
        (
            [
                {
                    "id": "heater",
                    "profile": [1, 1],
                    "latest_slot": 2,
                    "reference_start_slot": 1,
                }
            ],
            "Reference start",
        ),
        ([{"id": "heater", "profile": [1], "earliest_slot": -1}], "outside"),
    ],
)
def test_portfolio_rejects_invalid_device_schedules(
    devices: object, message: str
) -> None:
    with pytest.raises(InputError, match=message):
        simulate_portfolio(
            {
                "slot_minutes": 60,
                "prices": [0.2, 0.1],
                "grid_only": True,
                "devices": devices,
            }
        )


@pytest.mark.parametrize(
    ("updates", "message"),
    [
        ({"slot_minutes": 30}, "15- or 60-minute"),
        ({"prices": [0.2, None]}, "Complete tariff"),
        ({"grid_only": "true"}, "Supply PV surplus"),
        ({"grid_only": False}, "Supply PV surplus"),
        ({"surplus": [0], "grid_only": False}, "equally sized"),
        ({"surplus": [0, None], "grid_only": False}, "Complete and equally sized"),
        ({"surplus": [0, 0], "grid_only": True}, "Choose PV surplus"),
        ({"storage": []}, "Storage must be an object"),
        (
            {
                "storage": {
                    "capacity_kwh": 2,
                    "initial_soc_kwh": 0,
                    "reserve_kwh": 1,
                    "charge_power_kw": 2,
                    "discharge_power_kw": 2,
                    "round_trip_efficiency": 0.9,
                }
            },
            "reserve cannot exceed",
        ),
        (
            {
                "storage": {
                    "capacity_kwh": 2,
                    "initial_soc_kwh": 0,
                    "reserve_kwh": 0,
                    "charge_power_kw": 2,
                    "discharge_power_kw": 2,
                    "round_trip_efficiency": 0.4,
                }
            },
            "outside the supported range",
        ),
    ],
)
def test_portfolio_rejects_invalid_inputs(
    updates: dict[str, object], message: str
) -> None:
    data: dict[str, object] = {
        "slot_minutes": 60,
        "prices": [0.2, 0.1],
        "grid_only": True,
        "devices": [{"id": "heater", "profile": [1], "latest_slot": 2}],
    }
    data.update(updates)
    with pytest.raises(InputError, match=message):
        simulate_portfolio(data)


def test_interval_schedule_requires_explicit_pv_assumption() -> None:
    data = {"slot_minutes": 15, "prices": [0.2], "duration_slots": 1, "energy": 1}
    with pytest.raises(InputError, match="explicitly select grid-only"):
        schedule_intervals(data)
    best = schedule_intervals({**data, "grid_only": True})["best"]
    assert best is not None
    assert best["cost"] == 0.2
    assert schedule_intervals({**data, "surplus": [None]})["best"] is None
    with pytest.raises(InputError, match="Choose surplus"):
        schedule_intervals({**data, "grid_only": True, "surplus": [0]})
    with pytest.raises(InputError, match="15- or 60-minute"):
        schedule_intervals({**data, "slot_minutes": 30, "grid_only": True})
    with pytest.raises(InputError, match="explicitly select grid-only"):
        schedule_intervals({**data, "grid_only": "true"})


def test_hourly_interval_schedule_agrees_with_existing_mode() -> None:
    data = {"prices": [0.4, 0.1], "duration": 1, "energy": 2, "surplus": [0, 1]}
    old = schedule(data)
    new = schedule_intervals({**data, "duration_slots": 1, "slot_minutes": 60})
    assert old["best"] is not None
    assert new["best"] is not None
    assert new["best"]["start_slot"] == old["best"]["start_hour"]
    assert new["best"]["cost"] == old["best"]["cost"]
    assert new["saving"] == old["saving"]


def test_quarter_hour_schedule_accepts_a_week_and_rejects_longer() -> None:
    data = {
        "slot_minutes": 15,
        "prices": [0.2] * 672,
        "duration_slots": 4,
        "energy": 1,
        "grid_only": True,
    }
    assert schedule_intervals(data)["valid_windows"] == 669
    with pytest.raises(InputError, match="672"):
        schedule_intervals({**data, "prices": [0.2] * 673})
    with pytest.raises(InputError, match="168"):
        schedule_intervals({**data, "slot_minutes": 60})


def test_interval_schedule_respects_complete_operating_window() -> None:
    data = {
        "slot_minutes": 15,
        "prices": [0, 0.4, 0.3, 0.2, 0],
        "duration_slots": 2,
        "energy": 2,
        "grid_only": True,
        "earliest_slot": 1,
        "latest_slot": 4,
        "reference_start_slot": 1,
    }
    result = schedule_intervals(data)
    assert result["best"] is not None
    assert result["best"]["start_slot"] == 2
    assert result["best"]["end_slot"] == 4
    assert result["valid_windows"] == 2
    assert result["saving"] == pytest.approx(0.2)
    assert schedule_intervals({**data, "latest_slot": 2})["best"] is None
    assert schedule_intervals({**data, "reference_start_slot": 0})["reference"] is None
    with pytest.raises(InputError, match="end after"):
        schedule_intervals({**data, "earliest_slot": 3, "latest_slot": 3})
    with pytest.raises(InputError):
        schedule_intervals({**data, "earliest_slot": -1})


def test_interval_schedule_uses_each_load_profile_slot() -> None:
    data = {
        "slot_minutes": 15,
        "prices": [0.1, 0.8, 0.2],
        "surplus": [0, 0, 0.5],
        "feed_in": 0.05,
        "duration_slots": 2,
        "load_profile": [0, 1],
    }
    result = schedule_intervals(data)
    assert result["best"] is not None
    assert result["best"]["start_slot"] == 1
    assert result["best"]["grid_kwh"] == 0.5
    assert result["best"]["solar_kwh"] == 0.5
    assert result["best"]["cost"] == pytest.approx(0.125)
    assert result["reference"] is not None
    assert result["reference"]["cost"] == pytest.approx(0.8)


@pytest.mark.parametrize("profile", [[0], [0, None], [0, -1], [0, True]])
def test_interval_schedule_rejects_invalid_load_profiles(profile: list[object]) -> None:
    data = {
        "slot_minutes": 15,
        "prices": [0.1, 0.2],
        "duration_slots": 2,
        "grid_only": True,
    }
    with pytest.raises(InputError):
        schedule_intervals({**data, "load_profile": profile})
    with pytest.raises(InputError, match="not both"):
        schedule_intervals({**data, "load_profile": [0, 1], "energy": 1})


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
    assert result["net_present_value"] == result["discounted_balance"][-1]
    assert result["assumed_lifecycle_cost"] == 1200
    assert result["financing"] is None


def test_economics_financing_keeps_project_returns_separate() -> None:
    # Arrange: 600 of a 900 net investment is repaid over two annual periods.
    result = economics(
        {
            "investment": 1000,
            "grants": 100,
            "annual_saving": 400,
            "annual_cost": 50,
            "years": 3,
            "replacement_year": 2,
            "replacement_cost": 100,
            "loan_amount": 600,
            "loan_interest_pct": 10,
            "loan_years": 2,
            "pessimistic_annual_saving": 300,
            "optimistic_annual_saving": 500,
        }
    )

    # Assert: the original project cash flow is unchanged; debt affects equity.
    assert result["cash_flow"] == [-900, 350, 250, 350]
    assert result["assumed_lifecycle_cost"] == 1150
    financing = result["financing"]
    assert financing is not None
    assert financing["annual_payment"] == pytest.approx(345.7142857143)
    assert financing["total_interest"] == pytest.approx(91.4285714286)
    assert financing["cash_flow"] == pytest.approx(
        [-300, 350 - 345.7142857143, 250 - 345.7142857143, 350]
    )
    assert sum(financing["cash_flow"]) == pytest.approx(
        sum(result["cash_flow"]) + 600 - 600 - financing["total_interest"]
    )
    assert financing["payback_year"] is None
    scenarios = result["scenarios"]
    assert scenarios is not None
    assert scenarios["realistic"]["financing"] == financing
    assert scenarios["pessimistic"]["financing"] is not None
    assert (
        scenarios["pessimistic"]["financing"]["nominal_balance"][-1]
        < financing["nominal_balance"][-1]
    )
    assert scenarios["optimistic"]["financing"] is not None
    assert (
        scenarios["optimistic"]["financing"]["nominal_balance"][-1]
        > financing["nominal_balance"][-1]
    )


@pytest.mark.parametrize(
    ("loan", "message"),
    [
        ({"loan_amount": 101, "loan_years": 1}, "outside the supported range"),
        ({"loan_amount": 50}, "repayment term"),
        ({"loan_years": 1}, "needs a loan amount"),
        ({"loan_interest_pct": 5}, "needs a loan amount"),
        ({"loan_amount": 50, "loan_years": 2}, "outside the supported range"),
    ],
)
def test_economics_rejects_unfunded_or_incomplete_loan(
    loan: dict[str, object], message: str
) -> None:
    with pytest.raises(InputError, match=message):
        economics({"investment": 100, "annual_saving": 20, "years": 1, **loan})


def test_economics_zero_interest_loan_has_no_finance_cost() -> None:
    result = economics(
        {
            "investment": 120,
            "annual_saving": 80,
            "years": 2,
            "loan_amount": 60,
            "loan_years": 2,
        }
    )
    financing = result["financing"]
    assert financing is not None
    assert financing["annual_payment"] == 30
    assert financing["total_interest"] == 0
    assert financing["cash_flow"] == [-60, 50, 50]


def test_internal_rate_of_return_and_ambiguous_cash_flows() -> None:
    positive = economics({"investment": 100, "annual_saving": 110, "years": 1})
    negative = economics({"investment": 100, "annual_saving": 50, "years": 1})
    assert positive["irr_percent"] == pytest.approx(10)
    assert negative["irr_percent"] == pytest.approx(-50)
    assert economics({"investment": 100, "annual_saving": 1100, "years": 1})[
        "irr_percent"
    ] == pytest.approx(1000)
    assert economics({"investment": 1, "annual_saving": 1 - 0.999, "years": 1})[
        "irr_percent"
    ] == pytest.approx(-99.9)
    multi_year = economics({"investment": 100, "annual_saving": 60, "years": 2})
    assert multi_year["irr_percent"] is not None
    factor = 1 + multi_year["irr_percent"] / 100
    assert -100 + 60 / factor + 60 / factor**2 == pytest.approx(0, abs=1e-9)
    assert (
        economics({"investment": 100, "annual_saving": 0, "years": 1})["irr_percent"]
        is None
    )
    assert (
        economics({"investment": 100, "annual_saving": 2000, "years": 1})["irr_percent"]
        is None
    )
    assert (
        economics(
            {
                "investment": 100,
                "annual_saving": 230,
                "years": 2,
                "replacement_year": 2,
                "replacement_cost": 264,
            }
        )["irr_percent"]
        is None
    )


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


def test_economics_optional_sensitivity_cases_preserve_realistic_result() -> None:
    result = economics(
        {
            "investment": 1000,
            "annual_saving": 150,
            "pessimistic_annual_saving": 120,
            "optimistic_annual_saving": 225,
            "annual_cost": 10,
            "years": 10,
            "discount_pct": 5,
        }
    )
    scenarios = result["scenarios"]
    assert scenarios is not None
    assert list(scenarios) == ["pessimistic", "realistic", "optimistic"]
    assert scenarios["realistic"]["annual_saving"] == 150
    assert scenarios["realistic"]["cash_flow"] == result["cash_flow"]
    assert scenarios["pessimistic"]["payback_year"] == 10
    assert scenarios["optimistic"]["payback_year"] == 5
    assert (
        scenarios["pessimistic"]["nominal_balance"][-1] < result["nominal_balance"][-1]
    )
    assert (
        scenarios["optimistic"]["discounted_balance"][-1]
        > result["discounted_balance"][-1]
    )

    with pytest.raises(InputError, match="both pessimistic and optimistic"):
        economics(
            {"investment": 100, "annual_saving": 20, "pessimistic_annual_saving": 10}
        )
    with pytest.raises(InputError, match="pessimistic <= realistic <= optimistic"):
        economics(
            {
                "investment": 100,
                "annual_saving": 20,
                "pessimistic_annual_saving": 25,
                "optimistic_annual_saving": 30,
            }
        )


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
