"""Curated appliance reference catalogue with explicit source types.

Records distinguish manufacturer declarations from independent measurements.
The catalogue is a dated snapshot, not a market ranking.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Literal, TypedDict, cast

from .planning import InputError


class ReferenceValidity(TypedDict):
    """Known registration period, or explicit unknown validity."""

    status: Literal["known", "unknown"]
    valid_from: str | None
    valid_through: str | None


class Reference(TypedDict):
    """Energy-label value and its original measurement basis."""

    id: str
    brand: str
    model: str
    category: Literal[
        "washer", "dishwasher", "refrigerator", "tumble_dryer", "washer_dryer"
    ]
    capacity: str
    value: float
    basis: Literal[
        "annual_kwh",
        "eco_40_60_cycle",
        "eco_cold_fill_cycle",
        "weighted_drying_cycle",
        "wash_dry_cycle",
    ]
    energy_class: str | None
    source: str
    checked: str
    test_conditions: str
    test_standard: str | None
    unit: Literal["kWh/year", "kWh/cycle"]
    source_kind: Literal["manufacturer_declaration", "independent_measurement"]
    validity: ReferenceValidity


def _load_catalog() -> tuple[str, tuple[Reference, ...]]:
    """Load the checked, versioned reference snapshot shipped with the integration."""
    raw_payload: object = json.loads(
        (Path(__file__).parent / "data" / "references.json").read_text(encoding="utf-8")
    )
    if not isinstance(raw_payload, dict):
        raise ValueError("Invalid reference catalogue")
    payload = cast(dict[str, object], raw_payload)
    if payload.get("schema_version") != 1 or not isinstance(
        payload.get("catalog_version"), str
    ):
        raise ValueError("Unsupported reference catalogue schema")
    references = payload.get("references")
    if not isinstance(references, list):
        raise ValueError("Invalid reference catalogue")
    return cast(str, payload["catalog_version"]), tuple(
        cast(Reference, item) for item in cast(list[object], references)
    )


CATALOG_VERSION, CATALOG = _load_catalog()


class CatalogResult(TypedDict):
    """Matching appliance references; never a guessed device identity."""

    catalog_version: str
    references: list[Reference]


class Comparison(TypedDict):
    """Comparison against the selected appliance reference at supplied usage."""

    reference: Reference
    expected_week_kwh: float
    observed_week_kwh: float | None
    difference_kwh: float | None
    difference_percent: float | None


class ReferenceMatch(TypedDict):
    """An exact candidate only when the catalogue match is unique."""

    catalog_version: str
    reference: Reference | None
    candidates: int


def match_reference(data: Mapping[str, object]) -> ReferenceMatch:
    """Match manufacturer and model conservatively against the local catalogue.

    Both fields must be complete; case and surrounding or repeated whitespace
    are ignored, but punctuation and model suffixes are significant. Ambiguous
    matches are never selected. A match is a candidate, not proof that the
    energy meter measures that appliance.

    Raises:
        InputError: An identity field is not a supported string.
    """
    brand = data.get("brand")
    model = data.get("model")
    for field in (brand, model):
        if field is not None and (not isinstance(field, str) or len(field) > 200):
            raise InputError("Invalid device identity")
    if not isinstance(brand, str) or not isinstance(model, str):
        return {"catalog_version": CATALOG_VERSION, "reference": None, "candidates": 0}

    def normalized(value: str) -> str:
        return " ".join(value.split()).lower()

    brand_key, model_key = normalized(brand), normalized(model)
    if not brand_key or not model_key:
        return {"catalog_version": CATALOG_VERSION, "reference": None, "candidates": 0}
    matches = [
        item
        for item in CATALOG
        if normalized(item["brand"]) == brand_key
        and normalized(item["model"]) == model_key
    ]
    return {
        "catalog_version": CATALOG_VERSION,
        "reference": matches[0].copy() if len(matches) == 1 else None,
        "candidates": len(matches),
    }


def reference_catalog(data: Mapping[str, object]) -> CatalogResult:
    """Search the dated local catalogue by exact ID or model/brand substring.

    Raises:
        InputError: The search input is invalid.
    """
    query = data.get("query", "")
    if not isinstance(query, str) or len(query) > 200:
        raise InputError("Invalid reference query")
    needle = query.strip().casefold()
    return {
        "catalog_version": CATALOG_VERSION,
        "references": [
            item.copy()
            for item in CATALOG
            if needle in f"{item['brand']} {item['model']}".casefold()
            or needle == item["id"]
        ],
    }


def compare_reference(data: Mapping[str, object]) -> Comparison:
    """Compare a complete measured week with an explicitly chosen reference.

    Cycle labels require a user-confirmed count for the same week and
    comparable eco programme; washer values are weighted over full and
    partial loads. Annual labels use a simple 7/365 conversion.
    No efficiency grade or device identification is inferred from real use.

    Raises:
        InputError: The reference or supplied comparison inputs are invalid.
    """
    selected = data.get("id")
    item = next((entry for entry in CATALOG if entry["id"] == selected), None)
    if item is None:
        raise InputError("Unknown reference")
    if item["basis"] == "annual_kwh":
        expected = item["value"] * 7 / 365
    else:
        cycles = data.get("cycles")
        if (
            isinstance(cycles, bool)
            or not isinstance(cycles, int)
            or not 1 <= cycles <= 1000
        ):
            raise InputError("Expected a confirmed weekly cycle count")
        expected = item["value"] * cycles
    observed = data.get("observed")
    if observed is not None and (
        isinstance(observed, bool)
        or not isinstance(observed, int | float)
        or not 0 <= observed <= 1e9
    ):
        raise InputError("Invalid observed energy")
    actual = float(observed) if observed is not None else None
    difference = actual - expected if actual is not None else None
    return {
        "reference": item.copy(),
        "expected_week_kwh": expected,
        "observed_week_kwh": actual,
        "difference_kwh": difference,
        "difference_percent": difference / expected * 100
        if difference is not None
        else None,
    }
