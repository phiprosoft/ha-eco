"""Forecast input normalization tests."""

import pytest

from custom_components.electricity_lens.forecast_inputs import (
    forecast_inputs,
    forecast_interval_inputs,
    nordpool_inputs,
    solar_estimate,
)
from custom_components.electricity_lens.planning import InputError

START = "2026-10-25T00:00:00+00:00"


def test_nordpool_response_aligns_rates_and_rejects_overlaps() -> None:
    result = nordpool_inputs(
        {
            "start": START,
            "slots": 8,
            "area": "SE3",
            "per_kwh_fee": 0.02,
            "price_multiplier": 1,
            "response": {
                "SE3": [
                    {"start": START, "end": "2026-10-25T01:00:00Z", "price": 320.5},
                    {
                        "start": "2026-10-25T00:30:00Z",
                        "end": "2026-10-25T00:45:00Z",
                        "price": 100,
                    },
                    {
                        "start": "2026-10-25T01:00:00Z",
                        "end": "2026-10-25T01:15:00Z",
                        "price": -50,
                    },
                    {"start": "2026-10-25T01:15:00Z", "price": 50},
                ]
            },
        }
    )
    assert result["prices"] == [
        pytest.approx(0.3405),
        pytest.approx(0.3405),
        None,
        pytest.approx(0.3405),
        pytest.approx(-0.03),
        None,
        None,
        None,
    ]
    assert result["price_slots"] == 4


def test_nordpool_applies_explicit_spot_factor_before_fee() -> None:
    result = nordpool_inputs(
        {
            "start": START,
            "slots": 2,
            "area": "SE3",
            "per_kwh_fee": 0.02,
            "price_multiplier": 1.2,
            "response": {
                "SE3": [{"start": START, "end": "2026-10-25T00:15:00Z", "price": -50}]
            },
        }
    )
    assert result["prices"] == [pytest.approx(-0.04), None]
    assert result["price_slots"] == 1


def test_nordpool_rejects_invalid_adjustments_and_horizons() -> None:
    base = {"start": START, "area": "SE3", "response": {"SE3": []}}
    for update in (
        {"slots": 673},
        {"price_multiplier": 11},
        {"price_multiplier": True},
        {"per_kwh_fee": "bad"},
    ):
        with pytest.raises(InputError):
            nordpool_inputs({**base, **update})


def test_nordpool_rejects_an_unrepresentable_horizon() -> None:
    with pytest.raises(InputError, match="outside supported dates"):
        nordpool_inputs(
            {
                "start": "9999-12-31T23:45:00Z",
                "slots": 2,
                "area": "SE3",
                "response": {"SE3": []},
            }
        )


def test_nordpool_leaves_malformed_and_out_of_horizon_rows_unavailable() -> None:
    result = nordpool_inputs(
        {
            "start": START,
            "slots": 2,
            "area": "SE3",
            "response": {
                "SE3": [
                    None,
                    {"start": "invalid", "end": "2026-10-25T00:15:00Z", "price": 100},
                    {"start": START, "end": "2026-10-25T00:30:00Z", "price": 100},
                    {"start": START, "end": "2026-10-25T00:15:00Z", "price": 100},
                    {
                        "start": "2026-10-25T00:15:00Z",
                        "end": "2026-10-25T00:30:00Z",
                        "price": True,
                    },
                    {
                        "start": "2026-10-25T01:00:00Z",
                        "end": "2026-10-25T01:15:00Z",
                        "price": 100,
                    },
                ]
            },
        }
    )
    assert result["prices"] == [pytest.approx(0.1), None]
    assert result["price_slots"] == 1


def test_nordpool_rejects_too_many_rows_and_invalid_area_shape() -> None:
    with pytest.raises(InputError, match="Too many"):
        nordpool_inputs(
            {"start": START, "area": "SE3", "response": {"SE3": [None] * 1001}}
        )
    with pytest.raises(InputError, match="unavailable"):
        nordpool_inputs({"start": START, "area": "SE3", "response": {"SE3": {}}})


def test_nordpool_requires_an_explicit_available_area() -> None:
    with pytest.raises(InputError, match="Select one Nord Pool area"):
        nordpool_inputs({"start": START, "response": {}})
    with pytest.raises(InputError, match="area is unavailable"):
        nordpool_inputs({"start": START, "area": "SE3", "response": {}})


def test_quarter_hour_alignment_across_dst_with_duplicates_and_gaps() -> None:
    result = forecast_interval_inputs(
        {
            "start": "2026-10-25T00:45:00Z",
            "slots": 4,
            "price_unit": "cent",
            "surplus_unit": "Wh",
            "prices": {
                "2026-10-25T02:45:00+02:00": 20,
                "2026-10-25T02:00:00+01:00": -5,
                "2026-10-25T01:00:00Z": 10,
                "2026-10-25T01:31:00Z": 3,
            },
            "surplus": {"2026-10-25T01:15:00Z": 250},
        }
    )
    assert result["prices"] == [0.2, None, None, None]
    assert result["surplus"] == [None, None, 0.25, None]
    assert result["price_slots"] == result["surplus_slots"] == 1


def test_quarter_hour_input_validation() -> None:
    with pytest.raises(InputError, match="quarter-hour"):
        forecast_interval_inputs({"start": "2026-10-25T00:10:00Z", "prices": {}})
    with pytest.raises(InputError, match="forecast intervals"):
        forecast_interval_inputs({"start": START, "slots": 673, "prices": {}})
    with pytest.raises(InputError, match="Unsupported forecast unit"):
        forecast_interval_inputs(
            {"start": START, "price_unit": "EUR/MWh", "prices": {}}
        )
    with pytest.raises(InputError, match="outside supported dates"):
        forecast_interval_inputs(
            {"start": "9999-12-31T23:45:00Z", "slots": 2, "prices": {}}
        )


def test_quarter_hour_price_without_surplus() -> None:
    result = forecast_interval_inputs(
        {"start": START, "slots": 1, "prices": {START: 0}}
    )
    assert result["prices"] == [0]
    assert result["surplus"] is None
    assert result["surplus_slots"] is None


def test_quarter_hour_surplus_from_generation_and_base_demand() -> None:
    result = forecast_interval_inputs(
        {
            "start": START,
            "slots": 3,
            "prices": {START: 0.2},
            "generation_unit": "Wh",
            "generation": {START: 600, "2026-10-25T00:15:00Z": 100},
            "base_demand": {
                START: 0.2,
                "2026-10-25T00:15:00Z": 0.3,
                "2026-10-25T00:30:00Z": 0.1,
            },
        }
    )
    assert result["surplus"] == [pytest.approx(0.4), 0, None]
    assert result["surplus_slots"] == 2

    with pytest.raises(InputError, match="both solar generation"):
        forecast_interval_inputs({"start": START, "prices": {}, "generation": {}})
    with pytest.raises(InputError, match="Choose surplus"):
        forecast_interval_inputs(
            {
                "start": START,
                "prices": {},
                "surplus": {},
                "generation": {},
                "base_demand": {},
            }
        )
    with pytest.raises(InputError, match="Unsupported forecast unit"):
        forecast_interval_inputs(
            {
                "start": START,
                "prices": {},
                "generation": {},
                "base_demand": {},
                "base_demand_unit": "W",
            }
        )


def test_quarter_hour_lists_use_explicit_fields_and_keep_duplicates_missing() -> None:
    result = forecast_interval_inputs(
        {
            "start": START,
            "slots": 3,
            "price_timestamp_field": "from",
            "price_value_field": "amount",
            "surplus_timestamp_field": "time",
            "surplus_value_field": "energy",
            "prices": [
                {"from": START, "amount": -0.1},
                {"from": "2026-10-25T00:15:00Z", "amount": 0.2},
                {"from": "2026-10-25T00:15:00Z", "amount": 0.3},
                {"from": "2026-10-25T00:30:00Z"},
                "invalid",
            ],
            "surplus": [{"time": "2026-10-25T00:30:00Z", "energy": 0.5}],
        }
    )
    assert result["prices"] == [-0.1, None, None]
    assert result["surplus"] == [None, None, 0.5]
    assert result["price_slots"] == result["surplus_slots"] == 1
    with pytest.raises(InputError, match="Select timestamp and value"):
        forecast_interval_inputs({"start": START, "prices": []})
    with pytest.raises(InputError, match="Too many forecast"):
        forecast_interval_inputs(
            {
                "start": START,
                "prices": [None] * 1001,
                "price_timestamp_field": "time",
                "price_value_field": "value",
            }
        )


def test_quarter_hour_forecast_accepts_a_full_week() -> None:
    result = forecast_interval_inputs({"start": START, "slots": 672, "prices": {}})
    assert len(result["prices"]) == 672
    assert result["price_slots"] == 0


def test_alignment_across_dst_and_units() -> None:
    result = forecast_inputs(
        {
            "start": START,
            "hours": 4,
            "price_unit": "cent",
            "surplus_unit": "Wh",
            "prices": {
                "2026-10-25T02:00:00+02:00": 25,
                "2026-10-25T02:00:00+01:00": -5,
                "2026-10-25T03:00:00+01:00": 0,
            },
            "surplus": {
                "2026-10-25T01:00:00Z": 500,
                "2026-10-25T02:00:00Z": 0,
                "2026-10-25T03:00:00Z": -1,
            },
        }
    )
    assert result["prices"] == [0.25, -0.05, 0, None]
    assert result["surplus"] == [None, 0.5, 0, None]
    assert result["price_hours"] == 3
    assert result["surplus_hours"] == 2


def test_invalid_and_duplicate_slots_remain_unknown() -> None:
    result = forecast_inputs(
        {
            "start": START,
            "hours": 5,
            "prices": {
                START: 1,
                "2026-10-25T00:00:00Z": 2,
                "2026-10-25T01:00:00Z": True,
                "2026-10-25T02:00:00Z": float("inf"),
                "2026-10-25T03:00:00Z": "0.3",
                "2026-10-25T04:30:00Z": 1,
                "2026-10-25T05:00:00Z": 1,
                "bad": 1,
            },
        }
    )
    assert result["prices"] == [None] * 5
    assert result["surplus"] is None
    assert result["surplus_hours"] is None


@pytest.mark.parametrize(
    ("overrides", "error"),
    [
        ({"start": None}, "ISO timestamp"),
        ({"start": "2026-10-25T00:00:00"}, "Invalid forecast timestamp"),
        ({"start": "bad"}, "Invalid forecast timestamp"),
        ({"start": "2026-10-25T00:01:00Z"}, "complete UTC hour"),
        ({"start": "9999-12-31T23:00:00Z"}, "outside supported dates"),
        ({"hours": True}, "whole forecast hours"),
        ({"hours": 169}, "whole forecast hours"),
        ({"price_unit": "USD/MWh"}, "Unsupported forecast unit"),
        ({"surplus_unit": "W"}, "Unsupported forecast unit"),
        ({"prices": []}, "mapping timestamps"),
        ({"prices": {str(i): 1 for i in range(1001)}}, "Too many forecast"),
    ],
)
def test_invalid_inputs(overrides: dict[str, object], error: str) -> None:
    with pytest.raises(InputError, match=error):
        forecast_inputs({"start": START, "prices": {}, **overrides})


def test_solar_estimate_requires_every_source() -> None:
    result = solar_estimate(
        [
            {START: 500, "2026-10-25T01:00:00Z": 1000},
            {START: 250, "2026-10-25T02:00:00Z": 0},
        ],
        start=START,
        hours=3,
        base_load_watts=800,
    )
    assert result["generation"] == [0.75, None, None]
    assert result["surplus"] == {START: 0}
    assert result["complete_hours"] == 1
    result = solar_estimate([{START: 1500}], start=START, hours=1, base_load_watts=500)
    assert result["surplus"] == {START: 1}


def test_solar_estimate_invalid_inputs() -> None:
    with pytest.raises(InputError, match="No solar forecasts"):
        solar_estimate([], start=START, hours=1, base_load_watts=0)
    with pytest.raises(InputError, match="Invalid assumed base load"):
        solar_estimate([{}], start=START, hours=1, base_load_watts=-1)
