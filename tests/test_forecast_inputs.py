"""Forecast input normalization tests."""

import pytest

from custom_components.electricity_lens.forecast_inputs import (
    forecast_inputs,
    solar_estimate,
)
from custom_components.electricity_lens.planning import InputError

START = "2026-10-25T00:00:00+00:00"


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
    result = solar_estimate(
        [{START: 1500}], start=START, hours=1, base_load_watts=500
    )
    assert result["surplus"] == {START: 1}


def test_solar_estimate_invalid_inputs() -> None:
    with pytest.raises(InputError, match="No solar forecasts"):
        solar_estimate([], start=START, hours=1, base_load_watts=0)
    with pytest.raises(InputError, match="Invalid assumed base load"):
        solar_estimate([{}], start=START, hours=1, base_load_watts=-1)
