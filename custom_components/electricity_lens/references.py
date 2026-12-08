"""Small, source-checked EU energy-label reference catalogue.

Values are supplier declarations in EPREL, not independent laboratory
measurements. The catalogue is a dated snapshot, not a market ranking.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TypedDict

from .planning import InputError


class Reference(TypedDict):
    """Energy-label value and its original measurement basis."""

    id: str
    brand: str
    model: str
    category: str
    capacity: str
    value: float
    basis: str
    energy_class: str
    source: str
    checked: str


CATALOG: tuple[Reference, ...] = (
    {
        "id": "2035604",
        "brand": "Miele",
        "model": "WWB360 WCS PWash&8kg",
        "category": "washer",
        "capacity": "8 kg",
        "value": 0.378,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_2035604_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "614075",
        "brand": "Miele",
        "model": "WED025 WCS 8kg",
        "category": "washer",
        "capacity": "8 kg",
        "value": 0.470,
        "basis": "eco_40_60_cycle",
        "energy_class": "A",
        "source": "https://eprel.ec.europa.eu/fiches/washingmachines2019/Fiche_614075_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "1409514",
        "brand": "Bosch",
        "model": "SMS4HMW06E",
        "category": "dishwasher",
        "capacity": "14 place settings",
        "value": 0.849,
        "basis": "eco_cold_fill_cycle",
        "energy_class": "D",
        "source": "https://eprel.ec.europa.eu/fiches/dishwashers2019/Fiche_1409514_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "1991365",
        "brand": "Bosch",
        "model": "SKS6ITB00E",
        "category": "dishwasher",
        "capacity": "6 place settings",
        "value": 0.553,
        "basis": "eco_cold_fill_cycle",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/fiches/dishwashers2019/Fiche_1991365_EN.pdf",
        "checked": "2026-12-08",
    },
    {
        "id": "383945",
        "brand": "Liebherr",
        "model": "IRe 5100_098049251",
        "category": "refrigerator",
        "capacity": "308 L",
        "value": 114,
        "basis": "annual_kwh",
        "energy_class": "E",
        "source": "https://eprel.ec.europa.eu/informationsheet/Fiche_383945_EN.pdf",
        "checked": "2026-12-08",
    },
)


class CatalogResult(TypedDict):
    """Matching declarations; never a guessed device identity."""

    references: list[Reference]


class Comparison(TypedDict):
    """Comparison against the selected declaration at the supplied usage."""

    reference: Reference
    expected_week_kwh: float
    observed_week_kwh: float | None
    difference_kwh: float | None
    difference_percent: float | None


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
        "references": [
            item.copy()
            for item in CATALOG
            if needle in f'{item["brand"]} {item["model"]}'.casefold()
            or needle == item["id"]
        ]
    }


def compare_reference(data: Mapping[str, object]) -> Comparison:
    """Compare a complete measured week with an explicitly chosen label.

    Cycle labels require a user-confirmed count for the same week and
    comparable eco programme. Annual labels use a simple 7/365 conversion.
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
