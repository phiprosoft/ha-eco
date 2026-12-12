"""Tests for source-labelled reference selection and compatible normalization."""

import json
from datetime import date
from pathlib import Path
from unittest.mock import patch

import pytest

from custom_components.electricity_lens.planning import InputError
from custom_components.electricity_lens.references import (
    CATALOG,
    CATALOG_VERSION,
    compare_reference,
    match_reference,
    reference_catalog,
)


def test_catalogue() -> None:
    entries = reference_catalog({})["references"]
    assert len(entries) == 63
    assert len({entry["id"] for entry in entries}) == 63
    assert sum(entry["category"] == "washer" for entry in entries) == 20
    assert sum(entry["category"] == "dishwasher" for entry in entries) == 10
    assert sum(entry["category"] == "refrigerator" for entry in entries) == 19
    assert sum(entry["category"] == "tumble_dryer" for entry in entries) == 11
    assert sum(entry["category"] == "washer_dryer" for entry in entries) == 3
    assert (
        sum(entry["source_kind"] == "independent_measurement" for entry in entries) == 6
    )
    assert reference_catalog({})["catalog_version"] == "2026.12.12"
    assert CATALOG_VERSION == "2026.12.12"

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


def test_catalogue_snapshot_provenance_and_units() -> None:
    data_dir = Path(__file__).parents[1] / "custom_components/electricity_lens/data"
    payload = json.loads((data_dir / "references.json").read_text(encoding="utf-8"))
    schema = json.loads(
        (data_dir / "references.schema.json").read_text(encoding="utf-8")
    )

    assert payload["schema_version"] == schema["properties"]["schema_version"]["const"]
    assert payload["catalog_version"] == CATALOG_VERSION
    assert len(payload["references"]) == len(CATALOG)
    reference_schema = schema["$defs"]["reference"]
    source_rules = reference_schema["allOf"]
    manufacturer_rules = source_rules[0]["then"]["properties"]
    independent_rules = source_rules[1]["then"]["properties"]
    assert reference_schema["properties"]["source"]["pattern"] == "^https://"
    assert manufacturer_rules["source"]["pattern"].startswith("^https://eprel")
    assert manufacturer_rules["test_standard"]["pattern"].startswith("^https://eur-lex")
    assert independent_rules["energy_class"]["type"] == ["string", "null"]
    assert independent_rules["test_standard"]["type"] == ["string", "null"]
    assert all(
        set(entry) == set(schema["$defs"]["reference"]["required"])
        for entry in payload["references"]
    )
    regulations = {
        "washer": "2019/2014",
        "dishwasher": "2019/2017",
        "refrigerator": "2019/2016",
        "tumble_dryer": "2023/2534",
        "washer_dryer": "2019/2014",
    }
    for entry in payload["references"]:
        assert entry["unit"] == (
            "kWh/year" if entry["basis"] == "annual_kwh" else "kWh/cycle"
        )
        assert entry["test_conditions"]
        if entry["source_kind"] == "manufacturer_declaration":
            assert entry["source"].startswith("https://eprel.ec.europa.eu/")
            assert f"/{regulations[entry['category']]}/oj" in entry["test_standard"]
        else:
            assert entry["source"].startswith("https://doi.org/")
            assert entry["energy_class"] is None
            assert entry["test_standard"] is None
        assert date.fromisoformat(entry["checked"]).isoformat() == entry["checked"]
        assert entry["validity"] == {
            "status": "unknown",
            "valid_from": None,
            "valid_through": None,
        }


def test_independent_larco_washer_measurements() -> None:
    expected = {
        "larco-v6-becken-bwm5379ix": ("Becken", "BWM5379 IX", 0.345),
        "larco-v6-becken-bwm5381ix": ("Becken", "BWM5381 IX", 0.563),
        "larco-v6-kubo1-kbwm8321": ("KUBO", "KBWM8321", 0.659),
        "larco-v6-kubo2-kbwm8321": ("KUBO", "KBWM8321", 0.954),
        "larco-v6-kunft-kwm5317": ("Kunft", "KWM5317", 0.908),
        "larco-v6-kunft-kwm5316": ("Kunft", "KWM5316", 0.853),
    }
    for reference_id, (brand, model, value) in expected.items():
        entry = reference_catalog({"query": reference_id})["references"][0]
        assert (entry["brand"], entry["model"], entry["value"]) == (
            brand,
            model,
            value,
        )
        assert entry["source_kind"] == "independent_measurement"
        assert entry["basis"] == "eco_40_60_cycle"
        assert entry["unit"] == "kWh/cycle"
        assert "16 ±2 °C" in entry["test_conditions"]
        assert compare_reference({"id": reference_id, "cycles": 2})[
            "expected_week_kwh"
        ] == pytest.approx(value * 2)

    assert match_reference({"brand": "KUBO", "model": "KBWM8321"}) == {
        "catalog_version": CATALOG_VERSION,
        "reference": None,
        "candidates": 2,
    }


@pytest.mark.parametrize(
    ("registration", "model", "capacity", "energy"),
    [("1562959", "KIV86NSE0", "267 L", 229), ("1233163", "KIR81VFE0G", "310 L", 114)],
)
def test_added_bosch_refrigerators(
    registration: str, model: str, capacity: str, energy: int
) -> None:
    entry = reference_catalog({"query": registration})["references"][0]
    assert (
        entry["model"],
        entry["capacity"],
        entry["value"],
        entry["energy_class"],
    ) == (model, capacity, energy, "E")
    assert entry["source"].endswith(f"Fiche_{registration}_EN.pdf")
    assert compare_reference({"id": registration})[
        "expected_week_kwh"
    ] == pytest.approx(energy * 7 / 365)


@pytest.mark.parametrize(
    ("registration", "brand", "model", "capacity", "declaration"),
    [
        ("1562308", "Bosch", "KIN86NFE0G", "260 L", (234, "E")),
        ("2492872", "AEG", "ORC6M301DV 925993849", "304 L", (194, "D")),
        ("270737", "Liebherr", "ICBN 3324_993053751", "247 L", (224.84, "E")),
    ],
)
def test_additional_refrigerator_sources(
    registration: str,
    brand: str,
    model: str,
    capacity: str,
    declaration: tuple[float, str],
) -> None:
    energy, energy_class = declaration
    entry = reference_catalog({"query": registration})["references"][0]
    assert (
        entry["brand"],
        entry["model"],
        entry["capacity"],
        entry["value"],
        entry["energy_class"],
    ) == (brand, model, capacity, energy, energy_class)
    assert entry["source"].endswith(f"Fiche_{registration}_EN.pdf")
    assert compare_reference({"id": registration})[
        "expected_week_kwh"
    ] == pytest.approx(energy * 7 / 365)


def test_added_bosch_reference_sheets() -> None:
    washer_10kg = reference_catalog({"query": "2074017"})["references"][0]
    assert washer_10kg["model"] == "WGG254FLSN"
    assert washer_10kg["capacity"] == "10 kg"
    assert washer_10kg["value"] == 0.511
    assert washer_10kg["energy_class"] == "A"

    washer_7kg = reference_catalog({"query": "1910914"})["references"][0]
    assert washer_7kg["model"] == "WGE02471"
    assert washer_7kg["value"] == 0.402

    dishwasher = reference_catalog({"query": "365195"})["references"][0]
    assert dishwasher["model"] == "SMD6ZCX60G"
    assert dishwasher["capacity"] == "13 place settings"
    assert dishwasher["value"] == 0.736
    assert dishwasher["basis"] == "eco_cold_fill_cycle"

    slim_dishwasher = reference_catalog({"query": "1462698"})["references"][0]
    assert slim_dishwasher["model"] == "SPS4EKI24E"
    assert slim_dishwasher["capacity"] == "10 place settings"
    assert slim_dishwasher["value"] == 0.593

    fridge = reference_catalog({"query": "260427"})["references"][0]
    assert fridge["model"] == "KGE39AICA"
    assert fridge["capacity"] == "343 L"
    assert fridge["value"] == 149
    assert fridge["energy_class"] == "C"

    large_fridge = reference_catalog({"query": "1259273"})["references"][0]
    assert large_fridge["model"] == "KFD96APEA"
    assert large_fridge["capacity"] == "574 L"
    assert large_fridge["value"] == 327


def test_added_samsung_and_liebherr_refrigerator_sheets() -> None:
    samsung = reference_catalog({"query": "1368059"})["references"][0]
    assert samsung["model"] == "RB34C600DSA"
    assert samsung["capacity"] == "344 L"
    assert samsung["value"] == 204
    assert samsung["energy_class"] == "D"

    liebher = reference_catalog({"query": "1815274"})["references"][0]
    assert liebher["model"] == "Re 1400_091137651"
    assert liebher["capacity"] == "125 L"
    assert liebher["value"] == 90
    assert liebher["energy_class"] == "E"

    samsung_large = reference_catalog({"query": "1509405"})["references"][0]
    assert samsung_large["model"] == "RF59C70TES9"
    assert samsung_large["capacity"] == "649 L"
    assert samsung_large["value"] == 362
    assert samsung_large["energy_class"] == "E"


def test_added_refrigerator_declarations() -> None:
    bosch = reference_catalog({"query": "1432215"})["references"][0]
    assert (
        bosch["model"],
        bosch["capacity"],
        bosch["value"],
        bosch["energy_class"],
    ) == (
        "KGN27NBEAG",
        "255 L",
        229,
        "E",
    )

    samsung = [
        reference_catalog({"query": registration})["references"][0]
        for registration in ("2227715", "1750666", "1501946", "1768848")
    ]
    assert [
        (
            entry["id"],
            entry["model"],
            entry["capacity"],
            entry["value"],
            entry["energy_class"],
        )
        for entry in samsung
    ] == [
        ("2227715", "BRB80F30BES0", "298 L", 229, "E"),
        ("1750666", "RB34C602EWW", "344 L", 254, "E"),
        ("1501946", "RB38C636DB1", "386 L", 211, "D"),
        ("1768848", "RF24BB620EB1", "674 L", 338, "E"),
    ]
    assert all(
        entry["basis"] == "annual_kwh"
        and entry["source"].endswith(f"Fiche_{entry['id']}_EN.pdf")
        for entry in [bosch, *samsung]
    )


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
    assert matched["catalog_version"] == CATALOG_VERSION
    assert matched["reference"] is not None
    assert matched["reference"]["id"] == "2463570"


def test_added_2023_dryer_reference_sheets() -> None:
    bosch = reference_catalog({"query": "2274355"})["references"][0]
    assert (bosch["brand"], bosch["model"], bosch["capacity"]) == (
        "Bosch",
        "WQG233DNPL",
        "8 kg",
    )
    assert bosch["value"] == 1.02
    assert bosch["energy_class"] == "C"

    siemens = reference_catalog({"query": "2114833"})["references"][0]
    assert (siemens["brand"], siemens["model"], siemens["capacity"]) == (
        "Siemens",
        "WT45HVA3",
        "8 kg",
    )
    assert siemens["value"] == 1.32
    assert siemens["energy_class"] == "E"

    electrolux = reference_catalog({"query": "2409814"})["references"][0]
    assert electrolux["model"] == "EW7D495UDE 916900336"
    assert electrolux["capacity"] == "9 kg"
    assert electrolux["value"] == 1.06
    assert electrolux["energy_class"] == "C"

    gorenje = reference_catalog({"query": "2680432"})["references"][0]
    assert gorenje["model"] == "DG2P7E/PL"
    assert gorenje["capacity"] == "7 kg"
    assert gorenje["value"] == 1.25
    assert gorenje["energy_class"] == "E"
    assert all(
        entry["basis"] == "weighted_drying_cycle"
        and entry["source"].startswith(
            "https://eprel.ec.europa.eu/fiches/tumbledryers20232534/"
        )
        for entry in (bosch, siemens, electrolux, gorenje)
    )
    assert compare_reference({"id": "2274355", "cycles": 3})[
        "expected_week_kwh"
    ] == pytest.approx(3.06)


@pytest.mark.parametrize(
    ("registration", "brand", "model", "capacity", "value", "energy_class"),
    [
        (
            "2203466",
            "Whirlpool",
            "FFWDD 107448 WBS IT",
            "10 kg wash / 7 kg dry",
            2.814,
            "C",
        ),
        (
            "2527920",
            "Samsung",
            "WD90HG5U34BE",
            "9 kg wash / 6 kg dry",
            3.078,
            "D",
        ),
        (
            "2205536",
            "Cylinda",
            "FTTK4585D",
            "8 kg wash / 5 kg dry",
            2.657,
            "D",
        ),
    ],
)
def test_washer_dryer_complete_cycle_references(
    *,
    registration: str,
    brand: str,
    model: str,
    capacity: str,
    value: float,
    energy_class: str,
) -> None:
    entry = reference_catalog({"query": registration})["references"][0]
    assert (
        entry["brand"],
        entry["model"],
        entry["capacity"],
        entry["value"],
        entry["energy_class"],
    ) == (brand, model, capacity, value, energy_class)
    assert entry["category"] == "washer_dryer"
    assert entry["basis"] == "wash_dry_cycle"
    assert entry["unit"] == "kWh/cycle"
    assert "full and half loads" in entry["test_conditions"]
    assert compare_reference({"id": registration, "cycles": 2})[
        "expected_week_kwh"
    ] == pytest.approx(value * 2)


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
    assert ambiguous == {
        "catalog_version": CATALOG_VERSION,
        "reference": None,
        "candidates": 2,
    }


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
