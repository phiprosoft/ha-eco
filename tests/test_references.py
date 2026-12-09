"""Tests for source-labelled reference selection and compatible normalization."""

from unittest.mock import patch

import pytest

from custom_components.electricity_lens.planning import InputError
from custom_components.electricity_lens.references import (
    compare_reference,
    match_reference,
    reference_catalog,
)


def test_catalogue() -> None:
    entries = reference_catalog({})["references"]
    assert len(entries) == 31
    assert len({entry["id"] for entry in entries}) == 31
    assert sum(entry["category"] == "tumble_dryer" for entry in entries) == 7
    assert all(
        entry["source"].startswith("https://eprel.ec.europa.eu/") for entry in entries
    )
    assert len(reference_catalog({"query": " MIELE "})["references"]) == 2
    siemens_2024 = reference_catalog({"query": "1942205"})["references"][0]
    assert siemens_2024["model"] == "SN63EX04TE"
    assert siemens_2024["capacity"] == "13 place settings"
    assert siemens_2024["value"] == 0.635
    assert siemens_2024["energy_class"] == "B"
    assert siemens_2024["basis"] == "eco_cold_fill_cycle"
    assert reference_catalog({"query": "614075"})["references"][0]["value"] == 0.470
    electrolux = reference_catalog({"query": "2176163"})["references"][0]
    assert electrolux["model"] == "EW2F428BP 914912593"
    assert electrolux["value"] == 0.471
    assert electrolux["basis"] == "eco_40_60_cycle"
    hotpoint = reference_catalog({"query": "2371469"})["references"][0]
    assert hotpoint["value"] == 0.442
    assert hotpoint["energy_class"] == "A"
    bosch = reference_catalog({"query": "2015235"})["references"][0]
    assert bosch["model"] == "SMS2ITW09E"
    assert bosch["value"] == 0.937
    siemens = reference_catalog({"query": "2015243"})["references"][0]
    assert siemens["capacity"] == "10 kg"
    assert siemens["value"] == 0.511
    electrolux_dw = reference_catalog({"query": "2184043"})["references"][0]
    assert electrolux_dw["energy_class"] == "A"
    assert electrolux_dw["value"] == 0.488
    powerpoint = reference_catalog({"query": "1718615"})["references"][0]
    assert powerpoint["capacity"] == "231 L"
    assert powerpoint["value"] == 220
    assert (
        reference_catalog({"query": "P35149SKW-A"})["references"][0]["value"] == 0.494
    )
    assert reference_catalog({"query": "unknown"})["references"] == []
    with pytest.raises(InputError, match="Invalid reference query"):
        reference_catalog({"query": True})


def test_samsung_and_siemens_reference_sheets() -> None:
    samsung_11kg = reference_catalog({"query": "1853560"})["references"][0]
    assert samsung_11kg["model"] == "WW11DG6B85LB"
    assert samsung_11kg["capacity"] == "11 kg"
    assert samsung_11kg["value"] == 0.477
    assert samsung_11kg["energy_class"] == "A"

    samsung_efficiency = reference_catalog({"query": "1936846"})["references"][0]
    assert samsung_efficiency["model"] == "WW11DB8B95GB"
    assert samsung_efficiency["value"] == 0.318
    assert samsung_efficiency["basis"] == "eco_40_60_cycle"

    samsung_9kg = reference_catalog({"query": "1936861"})["references"][0]
    assert samsung_9kg["model"] == "WW90DG6U85LK"
    assert samsung_9kg["capacity"] == "9 kg"
    assert samsung_9kg["value"] == 0.444

    siemens_14 = reference_catalog({"query": "1450863"})["references"][0]
    assert siemens_14["model"] == "SN55ZS07CE"
    assert siemens_14["capacity"] == "14 place settings"
    assert siemens_14["value"] == 0.645
    assert siemens_14["energy_class"] == "B"

    siemens_10 = reference_catalog({"query": "1574047"})["references"][0]
    assert siemens_10["model"] == "SR63HX74ME"
    assert siemens_10["capacity"] == "10 place settings"
    assert siemens_10["value"] == 0.755
    assert siemens_10["energy_class"] == "E"


def test_cycle_reference() -> None:
    result = compare_reference({"id": "2035604", "cycles": 5, "observed": 2})
    assert result["expected_week_kwh"] == pytest.approx(1.89)
    assert result["difference_kwh"] == pytest.approx(0.11)
    assert result["difference_percent"] == pytest.approx(0.11 / 1.89 * 100)


def test_annual_reference_and_unavailable_observation() -> None:
    result = compare_reference({"id": "383945"})
    assert result["expected_week_kwh"] == pytest.approx(114 * 7 / 365)
    assert result["difference_kwh"] is None
    assert result["difference_percent"] is None
    assert compare_reference({"id": "2148940"})["expected_week_kwh"] == pytest.approx(
        212 * 7 / 365
    )


def test_added_cycle_declarations() -> None:
    assert compare_reference({"id": "2176163", "cycles": 2})[
        "expected_week_kwh"
    ] == pytest.approx(0.942)
    assert compare_reference({"id": "2040766", "cycles": 2})[
        "expected_week_kwh"
    ] == pytest.approx(0.988)
    assert compare_reference({"id": "1288108", "cycles": 2})[
        "expected_week_kwh"
    ] == pytest.approx(1.61)
    assert compare_reference({"id": "2042398", "cycles": 2})[
        "expected_week_kwh"
    ] == pytest.approx(0.944)


def test_weighted_dryer_cycle_declarations() -> None:
    assert compare_reference({"id": "2215345", "cycles": 3})[
        "expected_week_kwh"
    ] == pytest.approx(2.88)
    assert compare_reference({"id": "2251449", "cycles": 2})[
        "expected_week_kwh"
    ] == pytest.approx(2.8)
    matched = match_reference({"brand": "Candy", "model": "GD 9N2-80"})
    assert matched["reference"] is not None
    assert matched["reference"]["id"] == "2463570"


def test_model_match_requires_unique_complete_identity() -> None:
    match = match_reference({"brand": "  BEKO ", "model": "BDIS36120Q   7671502635"})
    assert match["candidates"] == 1
    assert match["reference"] is not None
    assert match["reference"]["id"] == "1288108"
    assert (
        match_reference({"brand": "Beko", "model": "BDIS36120Q"})["reference"] is None
    )
    assert (
        match_reference({"brand": "Other", "model": "BDIS36120Q 7671502635"})[
            "reference"
        ]
        is None
    )
    assert match_reference({"brand": "Beko"})["reference"] is None
    assert match_reference({"brand": " ", "model": "BDIS36120Q"})["reference"] is None
    with pytest.raises(InputError, match="identity"):
        match_reference({"brand": True, "model": "A"})
    with pytest.raises(InputError, match="identity"):
        match_reference({"brand": "x" * 201, "model": "A"})
    with patch(
        "custom_components.electricity_lens.references.CATALOG",
        (match["reference"], match["reference"]),
    ):
        ambiguous = match_reference({"brand": "Beko", "model": "BDIS36120Q 7671502635"})
    assert ambiguous == {"reference": None, "candidates": 2}


@pytest.mark.parametrize(
    ("payload", "error"),
    [
        ({"id": "unknown"}, "Unknown reference"),
        ({"id": "2035604"}, "weekly cycle count"),
        ({"id": "2035604", "cycles": True}, "weekly cycle count"),
        ({"id": "2035604", "cycles": 0}, "weekly cycle count"),
        ({"id": "383945", "observed": -1}, "Invalid observed energy"),
        ({"id": "383945", "observed": float("nan")}, "Invalid observed energy"),
    ],
)
def test_invalid_comparison(payload: dict[str, object], error: str) -> None:
    with pytest.raises(InputError, match=error):
        compare_reference(payload)
