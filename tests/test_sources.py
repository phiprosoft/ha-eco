"""Tests for reading the energy dashboard and the recorder."""

from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.loader import IntegrationNotFound
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.electricity_lens.sources import (
    Battery,
    EnergyInterfaceError,
    EnergySetup,
    GridSource,
    SolarSource,
    async_best_day,
    async_end_of_data,
    async_first_hour,
    async_get_energy_setup,
    async_hourly_changes,
    async_hourly_values,
    async_listen_energy_updates,
    async_power_changes,
    async_solar_forecast,
    async_solar_hourly_maps,
    battery_area_id,
    category_statistic_id,
    cost_stat,
    parse_preferences,
    saving_statistic_id,
    solar_area_id,
    statistic_category,
    statistic_namespace,
)

from .conftest import PREFS, import_hourly, import_hourly_mean


def test_solar_area_ids_follow_production_statistic() -> None:
    """Solar analytics identities remain stable when their display names change."""
    source = SolarSource("sensor.solar_roof", "Roof")
    renamed = SolarSource("sensor.solar_roof", "House roof")
    other = SolarSource("sensor.solar_garage", "Roof")

    assert solar_area_id(source) == solar_area_id(renamed)
    assert solar_area_id(source) != solar_area_id(other)


def test_battery_area_ids_follow_meter_pair_not_display_name() -> None:
    """Battery analytics identities stay stable when a display name changes."""
    battery = Battery("sensor.discharge", "sensor.charge", "Garage")
    renamed = Battery("sensor.discharge", "sensor.charge", "Home battery")
    other = Battery("sensor.discharge_2", "sensor.charge_2", "Garage")

    assert battery_area_id(battery) == battery_area_id(renamed)
    assert battery_area_id(battery) != battery_area_id(other)


def test_category_statistics_keep_legacy_ids_and_scope_extra_systems() -> None:
    """Additional systems get unique statistics without renaming the first."""
    legacy = "electricity_lens:heat_pump_saving"
    extra = "electricity_lens:heat_pump_a1b2c3d4_saving"

    assert saving_statistic_id("heat_pump") == legacy
    assert saving_statistic_id("heat_pump", "a1b2c3d4") == extra
    assert category_statistic_id("heat_pump", "heat", "a1b2c3d4") == (
        "electricity_lens:heat_pump_a1b2c3d4_heat"
    )
    assert statistic_namespace(legacy) == ("heat_pump", None)
    assert statistic_namespace(extra) == ("heat_pump", "a1b2c3d4")
    assert statistic_category(extra) == "heat_pump"
    assert statistic_namespace("electricity_lens:household_cost") is None


@pytest.mark.usefixtures("energy")
async def test_power_changes_normalize_units_and_invalid_samples(
    hass: HomeAssistant, data_start: datetime
) -> None:
    entity_id = "sensor.washer_power"
    change_time = data_start + timedelta(days=1)
    states = {
        entity_id: [
            SimpleNamespace(
                state="400",
                attributes={"unit_of_measurement": "W"},
                last_changed=change_time + timedelta(minutes=2),
            ),
            SimpleNamespace(
                state="unknown",
                attributes={"unit_of_measurement": "W"},
                last_changed=change_time + timedelta(minutes=1),
            ),
            SimpleNamespace(
                state="0.5",
                attributes={"unit_of_measurement": "kW"},
                last_changed=change_time,
            ),
        ]
    }
    registry = SimpleNamespace(async_get=lambda _entity_id: object())
    with (
        patch(
            "custom_components.electricity_lens.sources.er.async_get",
            return_value=registry,
        ),
        patch(
            "custom_components.electricity_lens.sources.state_changes_during_period",
            return_value=states,
        ) as history_query,
    ):
        samples = await async_power_changes(
            hass,
            entity_id,
            change_time.timestamp(),
            (change_time + timedelta(minutes=2)).timestamp(),
        )
    history_query.assert_called_once()
    assert history_query.call_args.kwargs["limit"] == 100_001
    assert samples == [
        (change_time.timestamp(), 500),
        ((change_time + timedelta(minutes=1)).timestamp(), None),
        ((change_time + timedelta(minutes=2)).timestamp(), 400),
    ]


@pytest.mark.usefixtures("energy")
async def test_power_changes_reject_stale_start_state(
    hass: HomeAssistant, data_start: datetime
) -> None:
    entity_id = "sensor.washer_power"
    states = {
        entity_id: [
            SimpleNamespace(
                state="100",
                attributes={"unit_of_measurement": "W"},
                last_changed=data_start - timedelta(minutes=14),
            ),
            SimpleNamespace(
                state="200",
                attributes={"unit_of_measurement": "W"},
                last_changed=data_start + timedelta(minutes=2),
            ),
        ]
    }
    with (
        patch(
            "custom_components.electricity_lens.sources.er.async_get",
            return_value=SimpleNamespace(async_get=lambda _: object()),
        ),
        patch(
            "custom_components.electricity_lens.sources.state_changes_during_period",
            return_value=states,
        ),
    ):
        samples = await async_power_changes(
            hass,
            entity_id,
            data_start.timestamp(),
            (data_start + timedelta(minutes=3)).timestamp(),
        )
    assert samples[0] == (data_start.timestamp(), None)
    assert samples[1][1] == 200


def test_parse_unified_grid() -> None:
    """The current grid format gives import, export, and prices."""
    setup = parse_preferences(PREFS)
    grid = setup.grid()
    assert grid is not None
    assert grid.import_stat == "sensor.grid_import"
    assert grid.export_stat == "sensor.grid_export"
    assert grid.price == 0.30
    assert grid.export_price == 0.08
    assert setup.solar == ("sensor.solar",)
    assert setup.device("sensor.wallbox") is not None
    assert setup.device("sensor.unknown") is None
    assert setup.is_usable


def test_parse_legacy_grid_and_battery() -> None:
    """The grid format before 2025.12 and batteries are understood."""
    setup = parse_preferences(
        {
            "energy_sources": [
                {
                    "type": "grid",
                    "flow_from": [
                        {
                            "stat_energy_from": "sensor.import",
                            "stat_cost": "sensor.import_cost",
                            "entity_energy_price": None,
                            "number_energy_price": None,
                        }
                    ],
                    "flow_to": [
                        {
                            "stat_energy_to": "sensor.export",
                            "stat_compensation": None,
                            "entity_energy_price": "sensor.feed_in",
                            "number_energy_price": None,
                        }
                    ],
                    "cost_adjustment_day": 0,
                },
                {
                    "type": "battery",
                    "stat_energy_from": "sensor.discharge",
                    "stat_energy_to": "sensor.charge",
                    "name": "Home battery",
                },
                {"type": "gas", "stat_energy_from": "sensor.gas"},
            ],
            "device_consumption": [
                {"stat_consumption": "sensor.heating", "included_in_stat": "sensor.hp"}
            ],
        }
    )
    assert setup.grids[0].import_stat == "sensor.import"
    assert setup.grids[0].cost_stat == "sensor.import_cost"
    assert setup.grids[1].export_stat == "sensor.export"
    assert setup.grids[1].export_price_entity == "sensor.feed_in"
    assert setup.batteries[0].charge_stat == "sensor.charge"
    assert setup.batteries[0].name == "Home battery"
    assert setup.devices[0].included_in == "sensor.hp"


def test_parse_named_solar_sources() -> None:
    """Keep the Energy dashboard's PV names beside their separate statistics."""
    setup = parse_preferences(
        {
            "energy_sources": [
                {
                    "type": "solar",
                    "name": "Roof east",
                    "stat_energy_from": "sensor.roof_east",
                    "config_entry_solar_forecast": None,
                },
                {
                    "type": "solar",
                    "name": "Garage roof",
                    "stat_energy_from": "sensor.garage_roof",
                    "config_entry_solar_forecast": None,
                },
            ],
            "device_consumption": [],
        }
    )

    assert setup.solar == ("sensor.roof_east", "sensor.garage_roof")
    assert setup.solar_sources == (
        SolarSource("sensor.roof_east", "Roof east"),
        SolarSource("sensor.garage_roof", "Garage roof"),
    )


def test_parse_power_sensors() -> None:
    """The power sensors of sources and devices are read as Home Assistant keeps them."""
    # Arrange: the current grid format, a battery, and a device with power sensors.
    grid, solar = PREFS["energy_sources"]
    prefs = {
        **PREFS,
        "energy_sources": [
            {**grid, "stat_rate": "sensor.grid_power"},
            {**solar, "stat_rate": "sensor.solar_power"},
            {
                "type": "battery",
                "stat_energy_from": "sensor.discharge",
                "stat_energy_to": "sensor.charge",
                "stat_rate": "sensor.battery_power",
            },
        ],
        "device_consumption": [
            {"stat_consumption": "sensor.heat_pump", "stat_rate": "sensor.hp_power"},
            {"stat_consumption": "sensor.washer"},
        ],
    }

    # Act
    setup = parse_preferences(prefs)

    # Assert
    assert setup.grid_power == ("sensor.grid_power",)
    assert setup.solar_power == ("sensor.solar_power",)
    assert setup.battery_power == ("sensor.battery_power",)
    assert [device.power for device in setup.devices] == ["sensor.hp_power", None]


def test_parse_legacy_grid_power() -> None:
    """Before 2025.12 the grid's power sensors were a list of their own."""
    setup = parse_preferences(
        {
            "energy_sources": [
                {
                    "type": "grid",
                    "flow_from": [],
                    "flow_to": [],
                    "power": [{"stat_rate": "sensor.grid_power"}, {}],
                    "cost_adjustment_day": 0,
                }
            ],
            "device_consumption": [],
        }
    )
    assert setup.grid_power == ("sensor.grid_power",)


def test_parse_errors() -> None:
    """An unexpected format raises instead of guessing."""
    assert parse_preferences(None) == EnergySetup()
    with pytest.raises(EnergyInterfaceError):
        parse_preferences({"energy_sources": [{"type": "solar"}]})


def test_grid_selection() -> None:
    """The chosen grid is used, or the first one with a price."""
    unpriced = GridSource("sensor.a", None, None, None, None, None, None, None)
    priced = GridSource("sensor.b", None, None, None, None, 0.3, None, None)
    setup = EnergySetup(grids=(unpriced, priced))
    assert setup.grid() is priced
    assert setup.grid("sensor.b") is priced
    assert setup.grid("sensor.a") is priced
    assert EnergySetup().grid() is None


async def test_energy_manager_moved(hass: HomeAssistant) -> None:
    """A moved energy module surfaces as EnergyInterfaceError."""
    with (
        patch.dict("sys.modules", {"homeassistant.components.energy.data": None}),
        pytest.raises(EnergyInterfaceError),
    ):
        await async_get_energy_setup(hass)


async def test_energy_manager_changed(hass: HomeAssistant) -> None:
    """A manager without the expected attributes surfaces as EnergyInterfaceError."""
    with (
        patch(
            "homeassistant.components.energy.data.async_get_manager",
            return_value=object(),
        ),
        pytest.raises(EnergyInterfaceError),
    ):
        await async_get_energy_setup(hass)
    with (
        patch(
            "homeassistant.components.energy.data.async_get_manager",
            return_value=object(),
        ),
        pytest.raises(EnergyInterfaceError),
    ):
        await async_listen_energy_updates(hass, lambda: None)  # type: ignore[arg-type,return-value]


async def test_cost_stat(hass: HomeAssistant) -> None:
    """The energy dashboard's own cost sensor is found, or its default name."""
    assert cost_stat(hass, "sensor.grid", compensation=False) == "sensor.grid_cost"
    assert cost_stat(hass, "external:grid", compensation=True) is None
    assert await async_setup_component(hass, "energy", {})
    hass.data["energy"]["cost_sensors"]["sensor.grid"] = "sensor.renamed_cost"
    assert cost_stat(hass, "sensor.grid", compensation=False) == "sensor.renamed_cost"


async def test_statistics(hass: HomeAssistant, data_start: datetime) -> None:
    """Changes, means, history values, first hour, and end of data."""
    import_hourly(hass, "sensor.meter", data_start + timedelta(hours=2), [0, 1, 2])
    import_hourly_mean(hass, "sensor.price", data_start, [0.3, 0.4])
    await async_wait_recording_done(hass)
    hass.states.async_set("input_number.price", "0.11")
    hass.states.async_set("input_number.broken", "unknown")
    await async_wait_recording_done(hass)

    start = data_start.timestamp()
    end = start + 10 * 3600
    assert await async_hourly_changes(hass, [], start, end) == {}
    changes = await async_hourly_changes(hass, ["sensor.meter"], start, end)
    assert list(changes["sensor.meter"].values())[1:] == [1.0, 2.0]

    assert await async_hourly_values(hass, [], start, end) == {}
    values = await async_hourly_values(
        hass, ["sensor.price", "input_number.price", "input_number.broken"], start, end
    )
    assert values["sensor.price"] == {start: 0.3, start + 3600: 0.4}
    assert values["input_number.broken"] == {}
    # The helper's state only exists from now on, so none of these hours has it.
    assert values["input_number.price"] == {}

    assert await async_first_hour(hass, []) is None
    assert await async_first_hour(hass, ["sensor.none"]) is None
    assert await async_first_hour(hass, ["sensor.meter"]) == start + 2 * 3600
    assert await async_end_of_data(hass, "sensor.none") is None
    assert await async_end_of_data(hass, "sensor.meter") == start + 5 * 3600


async def test_best_day_adds_up_the_statistics_per_day(hass: HomeAssistant) -> None:
    """The best day is the most the statistics measured together on a local day."""
    midnight = dt_util.start_of_local_day() - timedelta(days=3)
    import_hourly(hass, "sensor.roof", midnight, [0] + [1.0] * 23 + [2.0] * 24)
    import_hourly(hass, "sensor.balcony", midnight, [0] + [0.5] * 47)
    await async_wait_recording_done(hass)

    start = midnight.timestamp()
    assert await async_best_day(hass, [], start) is None
    assert await async_best_day(hass, ["sensor.roof", "sensor.balcony"], start) == 60.0
    assert await async_best_day(hass, ["sensor.roof"], start + 4 * 86400) is None


async def test_history_values_step(hass: HomeAssistant) -> None:
    """A helper's value is the state in effect at the start of each hour."""
    hass.states.async_set("input_number.price", "0.11")
    hass.states.async_set("input_number.broken", "0.2")
    await async_wait_recording_done(hass)
    hass.states.async_set("input_number.broken", "unknown")
    await async_wait_recording_done(hass)
    start = dt_util.utcnow().timestamp() + 1
    values = await async_hourly_values(
        hass, ["input_number.price", "input_number.broken"], start, start + 2 * 3600
    )
    assert values["input_number.price"] == {start: 0.11, start + 3600: 0.11}
    assert values["input_number.broken"] == {}


async def test_solar_forecast_adds_up_all_forecasts(hass: HomeAssistant) -> None:
    """Each forecast's energy platform answers; the days add up over all of them.

    Of today only the rest counts: none of the past hour, a quarter of the
    current one at a quarter to one.
    """
    noon = dt_util.now().replace(hour=12, minute=0, second=0, microsecond=0)
    hours = {
        "a": {
            (noon - timedelta(hours=1)).isoformat(): 4000,
            noon.isoformat(): 2000,
            (noon + timedelta(hours=1)).isoformat(): 1000,
            (noon + timedelta(days=1)).isoformat(): 1000,
        },
        "b": {noon.isoformat(): 500, (noon + timedelta(days=2)).isoformat(): 9000},
    }

    async def forecast(_hass: HomeAssistant, entry_id: str) -> dict[str, Any]:
        return {"wh_hours": hours[entry_id]} if entry_id in hours else {}

    platform = SimpleNamespace(async_get_solar_forecast=forecast)
    integration = SimpleNamespace(async_get_platform=AsyncMock(return_value=platform))
    for entry_id in ("a", "b", "silent"):
        MockConfigEntry(domain="forecast_solar", entry_id=entry_id).add_to_hass(hass)
    with (
        patch(
            "custom_components.electricity_lens.sources.async_get_integration",
            AsyncMock(return_value=integration),
        ),
        patch(
            "custom_components.electricity_lens.sources.dt_util.now",
            return_value=noon + timedelta(minutes=45),
        ),
    ):
        assert await async_solar_forecast(hass, ["a", "b", "silent", "gone"]) == (
            pytest.approx(0.25 * 2.5 + 1.0),
            pytest.approx(1.0),
        )
        assert await async_solar_forecast(hass, ["silent"]) is None
    with patch(
        "custom_components.electricity_lens.sources.async_get_integration",
        AsyncMock(side_effect=IntegrationNotFound("forecast_solar")),
    ):
        assert await async_solar_forecast(hass, ["a"]) is None


async def test_solar_hourly_maps(hass: HomeAssistant) -> None:
    hours = {"2026-10-25T00:00:00Z": 1000}

    async def forecast(_hass: HomeAssistant, entry_id: str) -> dict[str, Any]:
        return {"wh_hours": hours} if entry_id == "a" else {}

    platform = SimpleNamespace(async_get_solar_forecast=forecast)
    integration = SimpleNamespace(async_get_platform=AsyncMock(return_value=platform))
    for entry_id in ("a", "silent"):
        MockConfigEntry(domain="forecast_solar", entry_id=entry_id).add_to_hass(hass)
    with patch(
        "custom_components.electricity_lens.sources.async_get_integration",
        AsyncMock(return_value=integration),
    ):
        assert await async_solar_hourly_maps(hass, ["a", "a", "silent", "gone"]) == [
            hours,
            {},
            {},
        ]
    with patch(
        "custom_components.electricity_lens.sources.async_get_integration",
        AsyncMock(side_effect=IntegrationNotFound("forecast_solar")),
    ):
        assert await async_solar_hourly_maps(hass, ["a"]) == [{}]
