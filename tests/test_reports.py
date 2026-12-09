"""Tests for local report periods and missing-data handling."""

from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.components.blueprint.models import (  # pyright: ignore[reportPrivateImportUsage]
    Blueprint,
    BlueprintInputs,
)
from homeassistant.components.blueprint.schemas import BLUEPRINT_SCHEMA
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from homeassistant.util.yaml import load_yaml_dict
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.electricity_lens import services as service_module
from custom_components.electricity_lens.const import DOMAIN
from custom_components.electricity_lens.reports import (
    aggregate_report,
    report_csv,
    report_windows,
)

from .conftest import setup_entry


def test_scheduled_report_blueprint_validates_and_substitutes_inputs() -> None:
    blueprint_path = (
        Path(__file__).parents[1]
        / "blueprints"
        / "automation"
        / "ha_eco"
        / "scheduled_report.yaml"
    )
    blueprint = Blueprint(
        load_yaml_dict(blueprint_path),
        path=str(blueprint_path),
        expected_domain="automation",
        schema=BLUEPRINT_SCHEMA,
    )
    assert blueprint.validate() is None
    inputs = BlueprintInputs(
        blueprint,
        {
            "use_blueprint": {
                "input": {
                    "period": "week",
                    "at": "08:00:00",
                    "area": "household",
                    "figure": "cost",
                    "notification_actions": [],
                }
            }
        },
    )
    inputs.validate()
    automation = inputs.async_substitute()
    assert automation["actions"][0]["action"] == "electricity_lens.report"
    assert automation["actions"][0]["data"]["period"] == "week"
    assert automation["actions"][0]["response_variable"] == "ha_eco_report"
    assert automation["actions"][1]["sequence"] == []


def test_month_report_windows_use_complete_local_calendar_months() -> None:
    now = dt_util.as_local(datetime.fromisoformat("2026-03-15T12:00:00+01:00"))
    start, end, previous = report_windows("month", now)
    assert (start.date().isoformat(), end.date().isoformat()) == (
        "2026-02-01",
        "2026-03-01",
    )
    assert previous.date().isoformat() == "2026-01-01"


@pytest.mark.parametrize(
    ("period", "expected"),
    [
        ("day", ("2026-03-14", "2026-03-15", "2026-03-13")),
        ("week", ("2026-03-02", "2026-03-09", "2026-02-23")),
        ("year", ("2025-01-01", "2026-01-01", "2024-01-01")),
    ],
)
def test_report_windows(period: str, expected: tuple[str, str, str]) -> None:
    now = dt_util.as_local(datetime.fromisoformat("2026-03-15T12:00:00+01:00"))
    windows = report_windows(period, now)
    assert tuple(window.date().isoformat() for window in windows) == expected


def test_report_windows_reject_unsupported_period() -> None:
    now = dt_util.as_local(datetime.fromisoformat("2026-03-15T12:00:00+01:00"))
    with pytest.raises(ValueError, match="Unsupported"):
        report_windows("hour", now)


def test_report_marks_missing_hours_and_never_returns_partial_total() -> None:
    start = dt_util.as_local(datetime.fromisoformat("2026-01-01T00:00:00+01:00"))
    end = dt_util.as_local(datetime.fromisoformat("2026-01-03T00:00:00+01:00"))
    rows = {"energy": {start.timestamp() + index * 3600: 1.0 for index in range(47)}}
    result = aggregate_report(rows, ["energy"], start, end)
    assert result["complete"] is False
    assert result["total"] is None
    assert result["complete_days"] == 1
    assert result["daily"][1]["value"] is None


def test_report_csv_keeps_missing_values_empty() -> None:
    start = dt_util.as_local(datetime.fromisoformat("2026-01-01T00:00:00+01:00"))
    end = dt_util.as_local(datetime.fromisoformat("2026-01-02T00:00:00+01:00"))
    missing = aggregate_report({}, ["energy"], start, end)
    exported = report_csv(missing, missing).splitlines()
    assert exported[0] == "period,date,value,complete"
    local_date = start.date().isoformat()
    assert exported[1] == f"current,{local_date},,False"
    assert exported[2] == f"previous,{local_date},,False"


def test_ratio_report_uses_period_sums() -> None:
    start = dt_util.as_local(datetime.fromisoformat("2026-01-01T00:00:00+01:00"))
    end = dt_util.as_local(datetime.fromisoformat("2026-01-02T00:00:00+01:00"))
    rows = {
        "cost": {start.timestamp() + index * 3600: 2.0 for index in range(24)},
        "energy": {start.timestamp() + index * 3600: 4.0 for index in range(24)},
    }
    result = aggregate_report(
        rows, ["cost"], start, end, denominator_ids=["energy"], scale=1
    )
    assert result["total"] == 0.5


def test_ratio_report_is_unavailable_for_missing_or_zero_denominator() -> None:
    start = dt_util.as_local(datetime.fromisoformat("2026-01-01T00:00:00+01:00"))
    end = dt_util.as_local(datetime.fromisoformat("2026-01-02T00:00:00+01:00"))
    rows = {
        "cost": {start.timestamp() + index * 3600: 2.0 for index in range(24)},
        "energy": {start.timestamp() + index * 3600: 0.0 for index in range(24)},
    }
    result = aggregate_report(rows, ["cost"], start, end, denominator_ids=["energy"])
    assert result["complete"] is True
    assert result["total"] is None
    result_missing = aggregate_report(
        {}, ["cost"], start, end, denominator_ids=["energy"]
    )
    assert result_missing["complete"] is False
    assert result_missing["total"] is None


@pytest.mark.usefixtures("energy")
async def test_report_action_returns_comparison_and_coverage(
    hass, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    previous_start = dt_util.as_local(
        datetime.fromisoformat("2026-01-01T00:00:00+00:00")
    )
    current_start = dt_util.as_local(
        datetime.fromisoformat("2026-01-02T00:00:00+00:00")
    )
    current_end = dt_util.as_local(datetime.fromisoformat("2026-01-03T00:00:00+00:00"))
    rows = {
        "sensor.energy": {
            previous_start.timestamp() + index * 3600: 1.0 for index in range(48)
        }
    }
    with (
        patch.object(
            service_module,
            "report_windows",
            return_value=(current_start, current_end, previous_start),
        ),
        patch.object(service_module, "async_figures", return_value={}),
        patch.object(
            service_module,
            "analytics_selection",
            return_value=(["sensor.energy"], [], 1.0),
        ),
        patch.object(service_module, "async_hourly_changes", return_value=rows),
    ):
        response = await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "household", "figure": "energy", "period": "day"},
            blocking=True,
            return_response=True,
        )
        rows["sensor.energy"].clear()
        incomplete_response = await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "household", "figure": "energy", "period": "day"},
            blocking=True,
            return_response=True,
        )
    assert response["current"]["total"] == 24
    assert response["previous"]["total"] == 24
    assert response["change_percent"] == 0
    assert response["report_id"] == (
        f"household:energy:day:{current_start.date().isoformat()}"
    )
    assert response["csv"].startswith("period,date,value,complete\r\n")
    assert response["csv"].count("\n") == 3
    assert incomplete_response["change_percent"] is None
    assert incomplete_response["current"]["total"] is None


@pytest.mark.usefixtures("energy")
async def test_report_action_rejects_unsupported_period(
    hass, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    with pytest.raises(ServiceValidationError, match="period"):
        await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "household", "figure": "energy", "period": "hour"},
            blocking=True,
            return_response=True,
        )


@pytest.mark.usefixtures("energy")
async def test_report_action_rejects_unknown_figure(
    hass, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    with (
        patch.object(service_module, "async_figures", return_value={}),
        patch.object(service_module, "analytics_selection", return_value=None),
        pytest.raises(ServiceValidationError, match="figure"),
    ):
        await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "not-an-area", "figure": "energy", "period": "day"},
            blocking=True,
            return_response=True,
        )


@pytest.mark.usefixtures("energy")
async def test_report_action_requires_loaded_integration(
    hass, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    with pytest.raises(ServiceValidationError, match="not loaded"):
        await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "household", "figure": "energy", "period": "day"},
            blocking=True,
            return_response=True,
        )


@pytest.mark.parametrize(
    ("saved_budget", "expected_exceeded"), [(60.0, True), (None, None)]
)
@pytest.mark.usefixtures("energy")
async def test_cost_report_scales_saved_budget_and_preserves_unknown(
    hass,
    config_entry: MockConfigEntry,
    saved_budget: float | None,
    expected_exceeded: bool | None,
) -> None:
    await setup_entry(hass, config_entry)
    coordinator = config_entry.runtime_data
    previous_start = dt_util.as_local(
        datetime.fromisoformat("2026-01-01T00:00:00+00:00")
    )
    current_start = dt_util.as_local(
        datetime.fromisoformat("2026-01-02T00:00:00+00:00")
    )
    current_end = dt_util.as_local(datetime.fromisoformat("2026-01-03T00:00:00+00:00"))
    rows = {
        "sensor.cost": {
            previous_start.timestamp() + index * 3600: 1.0 for index in range(48)
        }
    }
    with (
        patch.object(
            service_module,
            "report_windows",
            return_value=(current_start, current_end, previous_start),
        ),
        patch.object(service_module, "async_figures", return_value={}),
        patch.object(
            service_module,
            "analytics_selection",
            return_value=(["sensor.cost"], [], 1.0),
        ),
        patch.object(service_module, "async_hourly_changes", return_value=rows),
        patch.object(
            coordinator.profiles,
            "async_get",
            return_value={"budget": saved_budget} if saved_budget is not None else None,
        ),
    ):
        response = await hass.services.async_call(
            DOMAIN,
            "report",
            {"area": "household", "figure": "cost", "period": "day"},
            blocking=True,
            return_response=True,
        )
    assert response["budget_30_day"] == saved_budget
    assert response["budget"] == (2 if saved_budget is not None else None)
    assert response["budget_exceeded"] is expected_exceeded
