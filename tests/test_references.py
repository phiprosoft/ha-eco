"""Tests for source-labelled reference selection and compatible normalization."""

import pytest

from custom_components.electricity_lens.planning import InputError
from custom_components.electricity_lens.references import (
    compare_reference,
    reference_catalog,
)


def test_catalogue() -> None:
    entries = reference_catalog({})["references"]
    assert len(entries) == 5
    assert len({entry["id"] for entry in entries}) == 5
    assert all(
        entry["source"].startswith("https://eprel.ec.europa.eu/") for entry in entries
    )
    assert len(reference_catalog({"query": " MIELE "})["references"]) == 2
    assert reference_catalog({"query": "614075"})["references"][0]["value"] == 0.470
    assert reference_catalog({"query": "unknown"})["references"] == []
    with pytest.raises(InputError, match="Invalid reference query"):
        reference_catalog({"query": True})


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
