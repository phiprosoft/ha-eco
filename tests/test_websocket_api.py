"""Tests for the websocket command that tells the cards which figures exist."""

from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from datetime import timedelta
from typing import Any, cast
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.electricity_lens.const import CONF_SYSTEM_ID, DOMAIN
from custom_components.electricity_lens.sources import (
    EnergyInterfaceError,
    async_statistic_ids,
)
from custom_components.electricity_lens.websocket_api import async_read_analytics_batch

from .conftest import (
    HEAT_PUMP_DATA,
    PREFS,
    PV_DATA,
    WALLBOX_DATA,
    make_entry,
    set_energy_prefs,
    setup_entry,
)


def test_long_term_batch_reads_extended_history_and_keeps_recent_analytics() -> None:
    requested: tuple[float, float] | None = None

    async def read(
        _hass: HomeAssistant, ids: list[str], start: float, end: float
    ) -> dict[str, dict[float, float]]:
        nonlocal requested
        requested = (start, end)
        hours = [start + index * 3600 for index in range(round((end - start) / 3600))]
        return {statistic_id: dict.fromkeys(hours, 1 / 24) for statistic_id in ids}

    async def scenario() -> dict[str, Any]:
        start = 1_000_000.0
        days = 757
        with patch(
            "custom_components.electricity_lens.websocket_api.async_hourly_changes",
            side_effect=read,
        ):
            return await async_read_analytics_batch(
                cast(HomeAssistant, object()),
                {"household:energy": (["sensor.energy"], [], 1.0)},
                start,
                start + days * 86_400,
                long_term_days=days,
            )

    result = asyncio.run(scenario())["household:energy"]
    forecast = result["long_term"]
    assert requested is not None
    assert requested[1] - requested[0] == 757 * 86_400
    assert result["valid_hours"] == 672
    assert result["next_week_total"] == 7
    assert forecast is not None
    assert forecast["history_days"] == 757
    assert forecast["validation_windows"] == 52
    assert forecast["coverage_percent"] == 100


def test_long_term_batch_reports_insufficient_history() -> None:
    async def read(
        _hass: HomeAssistant, ids: list[str], _start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        return {statistic_id: {} for statistic_id in ids}

    async def scenario() -> dict[str, Any]:
        with patch(
            "custom_components.electricity_lens.websocket_api.async_hourly_changes",
            side_effect=read,
        ):
            return await async_read_analytics_batch(
                cast(HomeAssistant, object()),
                {"household:energy": (["sensor.energy"], [], 1.0)},
                1_000_000.0,
                1_000_000.0 + 757 * 86_400,
                long_term_days=757,
            )

    result = asyncio.run(scenario())["household:energy"]
    assert result["long_term"] is None
    assert result["long_term_unavailable_reason"] == "history"


def test_long_term_batch_distinguishes_history_from_coverage() -> None:
    async def read(
        _hass: HomeAssistant, ids: list[str], start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        first_day = [start + index * 3600 for index in range(24)]
        return {statistic_id: dict.fromkeys(first_day, 1 / 24) for statistic_id in ids}

    async def scenario() -> dict[str, Any]:
        with patch(
            "custom_components.electricity_lens.websocket_api.async_hourly_changes",
            side_effect=read,
        ):
            return await async_read_analytics_batch(
                cast(HomeAssistant, object()),
                {"household:energy": (["sensor.energy"], [], 1.0)},
                1_000_000.0,
                1_000_000.0 + 757 * 86_400,
                long_term_days=757,
            )

    result = asyncio.run(scenario())["household:energy"]
    assert result["long_term"] is None
    assert result["long_term_unavailable_reason"] == "coverage"


async def _figures(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> Any:
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "electricity_lens/figures"})
    return await client.receive_json()


async def test_analytics_batch_reads_union_once() -> None:
    start = 1_704_067_200.0
    requested: list[str] = []

    async def hourly(
        _hass: HomeAssistant, ids: list[str], first: float, _end: float
    ) -> dict[str, dict[float, float]]:
        requested.extend(ids)
        return {
            statistic_id: {
                first + hour * 3600: (2.0 if statistic_id == "energy" else 1.0)
                for hour in range(672)
            }
            for statistic_id in ids
        }

    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ):
        results = await async_read_analytics_batch(
            cast(HomeAssistant, object()),
            {
                "energy": (["energy"], [], 1.0),
                "ratio": (["ratio"], ["energy"], 2.0),
            },
            start,
            start + 28 * 24 * 3600,
        )

    assert requested == ["energy", "ratio"]
    assert results["energy"]["next_week_total"] == 336
    assert results["ratio"]["next_week_total"] == 1


@pytest.mark.usefixtures("energy")
async def test_figures(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    """Each area lists where its figures are kept."""
    entry = make_entry(
        ("pv", PV_DATA),
        ("heat_pump", {**HEAT_PUMP_DATA, "heat_meters": ["sensor.heat"]}),
    )
    await setup_entry(hass, entry)
    response = await _figures(hass, hass_ws_client)
    assert response["success"]
    result = response["result"]
    assert result["calculating"] is False
    assert result["progress"] is None
    # A flat price has no levels, so no statistics of cheap grid power.
    assert result["levels"] == {"cheap": None, "expensive": None}
    areas = {area["id"]: area for area in result["areas"]}
    assert list(areas) == [
        "household",
        "grid",
        "solar",
        "heat_pump",
        "device_sensor_heat_pump",
        "device_sensor_wallbox",
        "device_sensor_washer",
        "other",
    ]
    assert areas["household"]["name"] == "Household"
    assert areas["household"]["statistics"] == {
        "energy": ["electricity_lens:household_energy"],
        "solar": ["electricity_lens:household_solar"],
        "cost": ["electricity_lens:household_cost"],
        "solar_cost": ["electricity_lens:household_solar_cost"],
        "hours": ["electricity_lens:grid_hours"],
    }
    assert areas["grid"]["statistics"] == {
        "energy": ["sensor.grid_import"],
        "export": ["sensor.grid_export"],
        "cost": ["electricity_lens:grid_cost"],
        "import_cost": ["electricity_lens:grid_import_cost"],
        "feed_in": ["electricity_lens:grid_feed_in"],
        "standing_charge": ["electricity_lens:grid_standing_charge"],
    }
    assert areas["solar"]["statistics"]["saving"] == ["electricity_lens:pv_saving"]
    assert areas["solar"]["forecast"] is False
    assert areas["solar"]["investment"] is True
    assert areas["heat_pump"]["investment"] is True
    assert areas["heat_pump"]["statistics"] == {
        "energy": ["sensor.heat_pump"],
        "solar": ["electricity_lens:device_sensor_heat_pump_solar"],
        "cost": ["electricity_lens:device_sensor_heat_pump_cost"],
        "solar_cost": ["electricity_lens:device_sensor_heat_pump_solar_cost"],
        "saving": ["electricity_lens:heat_pump_saving"],
        "heat": ["electricity_lens:heat_pump_heat"],
        "alternative_cost": ["electricity_lens:heat_pump_alternative_cost"],
        "solar_saving": ["electricity_lens:heat_pump_solar_saving"],
        "heat_meters": ["sensor.heat"],
    }
    washer = areas["device_sensor_washer"]
    assert washer["name"] == "Washer"
    assert washer["kind"] == "device"
    assert washer["top_level"] is True
    # A device's consumption is its own statistic.
    assert washer["statistics"]["energy"] == ["sensor.washer"]
    assert washer["statistics"]["cost"] == [
        "electricity_lens:device_sensor_washer_cost"
    ]
    # Without power sensors in the energy dashboard there is nothing to show now.
    assert washer["power"] == []
    assert result["power"] == {"grid": [], "solar": [], "battery": []}
    profiles = {profile["name"]: profile for profile in result["economic_profiles"]}
    assert set(profiles) == {"pv", "heat_pump"}
    assert profiles["pv"]["status"] == "history_missing"
    assert profiles["pv"]["annual_saving"] is None


@pytest.mark.usefixtures("energy")
async def test_economic_profiles_use_existing_values_without_invented_bounds(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """Use stored investment and supported annual rates for each selected area."""
    entry = make_entry(("pv", PV_DATA), ("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    coordinator = entry.runtime_data
    by_category = {config.category: key for key, config in coordinator.configs.items()}
    solar_id = by_category["pv"]
    heat_id = by_category["heat_pump"]
    coordinator.data.categories[solar_id] = replace(
        coordinator.data.categories[solar_id],
        per_year=480.0,
        projected_per_year=999.0,
        projection_days=120,
    )
    coordinator.data.categories[heat_id] = replace(
        coordinator.data.categories[heat_id],
        per_year=None,
        projected_per_year=300.0,
        projection_days=120,
    )

    result = (await _figures(hass, hass_ws_client))["result"]
    profiles = {profile["id"]: profile for profile in result["economic_profiles"]}
    assert (
        profiles[solar_id]["investment"]
        == coordinator.configs[solar_id].total_investment
    )
    assert profiles[solar_id]["annual_saving"] == 480.0
    assert profiles[solar_id]["source"] == "full_history"
    assert profiles[solar_id]["basis_days"] is None
    assert profiles[solar_id]["status"] == "ready"
    assert profiles[heat_id]["annual_saving"] == 300.0
    assert profiles[heat_id]["source"] == "annualized"
    assert profiles[heat_id]["basis_days"] == 120
    assert profiles[heat_id]["status"] == "ready"

    coordinator.data.categories[heat_id] = replace(
        coordinator.data.categories[heat_id], calculating=True
    )
    pending = (await _figures(hass, hass_ws_client))["result"]["economic_profiles"]
    assert (
        next(profile for profile in pending if profile["id"] == heat_id)["status"]
        == "calculating"
    )


@pytest.mark.usefixtures("energy")
async def test_figures_levels(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """A level the grid price had brings its statistics and the tariff saving."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    entry.runtime_data.household_state.levels = {"cheap": 1_700_000_000.0}

    result = (await _figures(hass, hass_ws_client))["result"]

    assert result["levels"] == {"cheap": 1_700_000_000.0, "expensive": None}
    areas = {area["id"]: area for area in result["areas"]}
    assert areas["household"]["statistics"]["cheap"] == [
        "electricity_lens:household_cheap"
    ]
    assert "expensive" not in areas["household"]["statistics"]
    assert areas["household"]["statistics"]["cheap_hours"] == [
        "electricity_lens:grid_cheap_hours"
    ]
    assert areas["grid"]["statistics"]["cheap_saving"] == [
        "electricity_lens:grid_cheap_saving"
    ]
    analytics_areas = {area["id"]: area for area in result["analytics_areas"]}
    assert "cheap_saving" in analytics_areas["grid"]["figures"]
    assert areas["heat_pump"]["statistics"]["cheap_cost"] == [
        "electricity_lens:device_sensor_heat_pump_cheap_cost"
    ]


@pytest.mark.usefixtures("energy")
async def test_figures_keep_multiple_heat_pumps_separate(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """Two heat pumps expose distinct areas and preserve the first statistic IDs."""
    system_id = "a1b2c3d4"
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="HA Eco",
        data={},
        version=1,
        minor_version=4,
        subentries_data=[
            ConfigSubentryData(
                subentry_type="heat_pump",
                title="Heat pump",
                data=HEAT_PUMP_DATA,
                unique_id="heat_pump",
            ),
            ConfigSubentryData(
                subentry_type="heat_pump",
                title="Heat pump · Wallbox",
                data={
                    **HEAT_PUMP_DATA,
                    "meters": ["sensor.wallbox"],
                    CONF_SYSTEM_ID: system_id,
                },
                unique_id=f"heat_pump_{system_id}",
            ),
        ],
    )
    await setup_entry(hass, entry)

    response = await _figures(hass, hass_ws_client)
    assert response["success"]
    areas = {area["id"]: area for area in response["result"]["areas"]}
    assert areas["heat_pump"]["statistics"]["saving"] == [
        "electricity_lens:heat_pump_saving"
    ]
    assert areas[f"heat_pump_{system_id}"]["statistics"]["saving"] == [
        f"electricity_lens:heat_pump_{system_id}_saving"
    ]
    assert areas[f"heat_pump_{system_id}"]["statistics"]["energy"] == ["sensor.wallbox"]
    statistic_ids = await async_statistic_ids(hass)
    assert "electricity_lens:heat_pump_saving" in statistic_ids
    assert f"electricity_lens:heat_pump_{system_id}_saving" in statistic_ids


@pytest.mark.usefixtures("energy")
async def test_figures_power(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """The energy dashboard's power sensors are passed on by source and consumer."""
    # Arrange: power sensors for the grid, the PV plant, and two devices.
    grid, solar = PREFS["energy_sources"]
    await set_energy_prefs(
        hass,
        {
            **PREFS,
            "energy_sources": [
                {**grid, "power_config": {"stat_rate": "sensor.grid_power"}},
                {**solar, "stat_rate": "sensor.solar_power"},
            ],
            "device_consumption": [
                {
                    "stat_consumption": "sensor.heat_pump",
                    "stat_rate": "sensor.hp_power",
                },
                {"stat_consumption": "sensor.wallbox"},
                {
                    "stat_consumption": "sensor.washer",
                    "stat_rate": "sensor.washer_power",
                },
            ],
        },
    )
    await setup_entry(hass, make_entry(("heat_pump", HEAT_PUMP_DATA)))

    # Act
    response = await _figures(hass, hass_ws_client)

    # Assert
    result = response["result"]
    assert result["power"] == {
        "grid": ["sensor.grid_power"],
        "solar": ["sensor.solar_power"],
        "battery": [],
    }
    areas = {area["id"]: area for area in result["areas"]}
    assert areas["heat_pump"]["power"] == ["sensor.hp_power"]
    assert areas["device_sensor_heat_pump"]["power"] == ["sensor.hp_power"]
    assert areas["device_sensor_wallbox"]["power"] == []
    assert areas["device_sensor_washer"]["power"] == ["sensor.washer_power"]


async def test_figures_not_loaded(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """Without a loaded entry the command fails."""
    from homeassistant.setup import async_setup_component  # noqa: PLC0415

    assert await async_setup_component(hass, "electricity_lens", {})
    response = await _figures(hass, hass_ws_client)
    assert not response["success"]
    assert response["error"]["code"] == "not_loaded"


@pytest.mark.usefixtures("energy")
async def test_figures_pair_heat_meters_with_devices(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """A heat meter per device gives each device its heat and saving."""
    entry = make_entry(
        (
            "heat_pump",
            {
                **HEAT_PUMP_DATA,
                "meters": ["sensor.heat_pump", "sensor.washer"],
                "heat_meters": ["sensor.heating", "sensor.hot_water"],
            },
        )
    )
    await setup_entry(hass, entry)
    response = await _figures(hass, hass_ws_client)
    areas = {area["id"]: area for area in response["result"]["areas"]}
    assert areas["device_sensor_heat_pump"]["statistics"]["heat"] == ["sensor.heating"]
    assert areas["device_sensor_washer"]["statistics"]["heat"] == ["sensor.hot_water"]
    assert "saving" in areas["device_sensor_washer"]["statistics"]


@pytest.mark.usefixtures("energy")
async def test_figures_without_former_heating(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """Without a former heating the heat pump has its heat, but no saving."""
    entry = make_entry(
        (
            "heat_pump",
            {
                **HEAT_PUMP_DATA,
                "heating": "none",
                "investment": None,
                "meters": ["sensor.heat_pump", "sensor.washer"],
                "heat_meters": ["sensor.heating", "sensor.hot_water"],
                "before": {"scop": 4.0},
                "current": {"scop": 4.0},
            },
        )
    )
    await setup_entry(hass, entry)
    response = await _figures(hass, hass_ws_client)
    areas = {area["id"]: area for area in response["result"]["areas"]}
    statistics = areas["heat_pump"]["statistics"]
    assert statistics["heat"] == ["electricity_lens:heat_pump_heat"]
    assert not {"saving", "alternative_cost", "solar_saving"} & set(statistics)
    assert areas["heat_pump"]["investment"] is False
    washer = areas["device_sensor_washer"]["statistics"]
    assert washer["heat"] == ["sensor.hot_water"]
    assert "saving" not in washer


@pytest.mark.usefixtures("energy")
async def test_figures_car_without_comparison(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """A car compared with nothing has its costs and mix, but no distance."""
    entry = make_entry(
        ("wallbox", {**WALLBOX_DATA, "comparison": "none", "before": {}, "current": {}})
    )
    await setup_entry(hass, entry)
    response = await _figures(hass, hass_ws_client)
    areas = {area["id"]: area for area in response["result"]["areas"]}
    statistics = areas["wallbox"]["statistics"]
    assert statistics["cost"]
    assert not {"saving", "distance", "alternative_cost", "solar_saving"} & set(
        statistics
    )


@pytest.mark.usefixtures("energy")
async def test_figures_interface_error(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """A changed energy interface is reported, not raised."""
    await setup_entry(hass, make_entry(("pv", PV_DATA)))
    with patch(
        "custom_components.electricity_lens.websocket_api.async_figures",
        side_effect=EnergyInterfaceError("changed"),
    ):
        response = await _figures(hass, hass_ws_client)
    assert not response["success"]
    assert response["error"]["code"] == "energy_interface"


@pytest.mark.usefixtures("energy")
async def test_figures_battery_part_of_the_pv_plant(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """With a battery, the PV plant's area names the statistic of its part."""
    battery = {
        "type": "battery",
        "stat_energy_from": "sensor.discharge",
        "stat_energy_to": "sensor.charge",
    }
    await set_energy_prefs(
        hass, {**PREFS, "energy_sources": [*PREFS["energy_sources"], battery]}
    )
    await setup_entry(hass, make_entry(("pv", {**PV_DATA, "battery_investment": 4000})))
    response = await _figures(hass, hass_ws_client)
    areas = {area["id"]: area for area in response["result"]["areas"]}
    assert areas["solar"]["statistics"]["battery_saving"] == [
        "electricity_lens:pv_battery_saving"
    ]
    assert areas["solar"]["investment"] is True


async def _analytics(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    area: str = "household",
    figure: str = "energy",
    reference: str | None = None,
    **options: str | bool,
) -> Any:
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {
            "type": "electricity_lens/analytics",
            "area": area,
            "figure": figure,
            **({"reference": reference} if reference is not None else {}),
            **options,
        }
    )
    return await client.receive_json()


async def _weather_history(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    area: str = "household",
    figure: str = "energy",
) -> Any:
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {
            "type": "electricity_lens/weather_history",
            "area": area,
            "figure": figure,
        }
    )
    return await client.receive_json()


@pytest.mark.usefixtures("energy")
async def test_weather_history_returns_complete_utc_days(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass, make_entry(("pv", PV_DATA)))
    requested: dict[str, Any] = {}

    async def hourly(
        _hass: HomeAssistant, ids: list[str], start: float, end: float
    ) -> dict[str, dict[float, float]]:
        requested.update(ids=ids, start=start, end=end)
        return {
            "sensor.energy": {
                start + index * 3600: 1.0 for index in range(379 * 24) if index != 24
            }
        }

    with (
        patch(
            "custom_components.electricity_lens.websocket_api.async_figures",
            return_value={"calculating": False},
        ),
        patch(
            "custom_components.electricity_lens.websocket_api.analytics_selection",
            return_value=(["sensor.energy"], [], 1.0),
        ),
        patch(
            "custom_components.electricity_lens.websocket_api.computed_hourly_query",
            side_effect=lambda ids, _coordinator: (ids, {}),
        ),
        patch(
            "custom_components.electricity_lens.websocket_api.async_hourly_changes",
            side_effect=hourly,
        ),
    ):
        response = await _weather_history(hass, hass_ws_client)

    assert response["success"]
    result = response["result"]
    assert requested["ids"] == ["sensor.energy"]
    assert requested["end"] - requested["start"] == 379 * 24 * 3600
    assert result["expected_days"] == 379
    assert result["complete_days"] == 378
    assert len(result["daily_demand"]) == 379
    assert result["daily_demand"][:3] == [24, None, 24]


@pytest.mark.usefixtures("energy")
async def test_weather_history_rejects_ratio_figures(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass, make_entry(("pv", PV_DATA)))
    with (
        patch(
            "custom_components.electricity_lens.websocket_api.async_figures",
            return_value={"calculating": False},
        ),
        patch(
            "custom_components.electricity_lens.websocket_api.analytics_selection",
            return_value=(["sensor.cost"], ["sensor.energy"], 1.0),
        ),
    ):
        response = await _weather_history(hass, hass_ws_client, figure="cost_per_kwh")

    assert response["error"]["code"] == "unsupported_figure"


async def test_weather_history_not_loaded(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    from homeassistant.setup import async_setup_component  # noqa: PLC0415

    assert await async_setup_component(hass, "electricity_lens", {})
    response = await _weather_history(hass, hass_ws_client)

    assert response["error"]["code"] == "not_loaded"


@pytest.mark.usefixtures("energy")
@pytest.mark.parametrize(
    ("figure_error", "is_calculating", "error_code"),
    [
        (True, False, "energy_interface"),
        (False, True, "calculating"),
    ],
)
async def test_weather_history_reports_unavailable_inputs(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    figure_error: bool,
    is_calculating: bool,
    error_code: str,
) -> None:
    await setup_entry(hass, make_entry(("pv", PV_DATA)))
    with (
        patch(
            "custom_components.electricity_lens.websocket_api.async_figures",
            side_effect=EnergyInterfaceError("Energy preferences unavailable")
            if figure_error
            else None,
            return_value={"calculating": is_calculating},
        ),
        patch(
            "custom_components.electricity_lens.websocket_api.analytics_selection",
            return_value=(["sensor.energy"], [], 1.0),
        ),
    ):
        response = await _weather_history(hass, hass_ws_client)

    assert response["error"]["code"] == error_code


async def test_analytics_not_loaded(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    from homeassistant.setup import async_setup_component  # noqa: PLC0415

    assert await async_setup_component(hass, "electricity_lens", {})
    response = await _analytics(hass, hass_ws_client)
    assert response["error"]["code"] == "not_loaded"


@pytest.mark.usefixtures("energy")
async def test_analytics(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass, make_entry(("pv", PV_DATA)))

    async def hourly(
        _hass: HomeAssistant, ids: list[str], start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        assert set(ids) == {
            "electricity_lens:household_energy",
            "electricity_lens:grid_hours",
            "sensor.grid_import",
            "sensor.grid_export",
            "sensor.solar",
        }
        hours = [start + hour * 3600 for hour in range(672)]
        changed = {hour: 1.0 for hour in hours if (hour - start) % 43200 == 0}
        return {
            "electricity_lens:household_energy": changed,
            "electricity_lens:grid_hours": dict.fromkeys(hours, 1.0),
            "sensor.grid_import": dict.fromkeys(hours, 0.0) | changed,
            "sensor.grid_export": dict.fromkeys(hours, 0.0),
            "sensor.solar": dict.fromkeys(hours, 0.0),
        }

    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ):
        response = await _analytics(hass, hass_ws_client, reference="100")
    assert response["success"]
    result = response["result"]
    assert result["reference"] == 100
    assert result["reference_difference"] == -86
    assert result["valid_hours"] == 672
    assert result["next_week"] == [2] * 7
    assert result["next_week_total"] == 14
    assert result["mae"] == 0
    assert result["model"] == "weekday_mean"

    response = await _analytics(hass, hass_ws_client, figure="unsupported")
    assert response["error"]["code"] == "unknown_figure"
    response = await _analytics(hass, hass_ws_client, quantity="0")
    assert response["error"]["code"] == "invalid_input"
    response = await _analytics(hass, hass_ws_client, budget="1")
    assert response["error"]["code"] == "invalid_input"
    response = await _analytics(hass, hass_ws_client, reference="nan")
    assert response["error"]["code"] == "invalid_reference"
    response = await _analytics(hass, hass_ws_client, reference="invalid")
    assert response["error"]["code"] == "invalid_reference"

    with patch(
        "custom_components.electricity_lens.websocket_api.async_figures",
        side_effect=EnergyInterfaceError("moved"),
    ):
        response = await _analytics(hass, hass_ws_client)
    assert response["error"]["code"] == "energy_interface"

    with patch(
        "custom_components.electricity_lens.websocket_api.async_figures",
        return_value={
            "calculating": True,
            "areas": [{"id": "household", "statistics": {"energy": ["sensor.meter"]}}],
        },
    ):
        response = await _analytics(hass, hass_ws_client)
    assert response["error"]["code"] == "calculating"


@pytest.mark.usefixtures("energy")
async def test_long_term_analytics_is_opt_in_and_keeps_recent_view(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass, make_entry(("pv", PV_DATA)))

    async def hourly(
        _hass: HomeAssistant, ids: list[str], start: float, end: float
    ) -> dict[str, dict[float, float]]:
        hours = [start + index * 3600 for index in range(round((end - start) / 3600))]
        return {stat_id: dict.fromkeys(hours, 1 / 24) for stat_id in ids}

    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ):
        response = await _analytics(hass, hass_ws_client, long_term=True)

    assert response["success"]
    result = response["result"]
    assert result["valid_hours"] == 672
    assert (
        result["history_start"]
        == (
            dt_util.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
            - timedelta(days=28)
        ).isoformat()
    )
    assert result["long_term"]["history_days"] == 757
    assert result["long_term"]["coverage_percent"] == 100
    assert result["long_term"]["validation_windows"] == 52
    assert result["long_term"]["test_days"] == 28


@pytest.mark.usefixtures("energy")
async def test_long_term_ratio_is_rejected(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass, make_entry(("heat_pump", HEAT_PUMP_DATA)))

    response = await _analytics(
        hass, hass_ws_client, "heat_pump", "cop", long_term=True
    )

    assert response["error"]["code"] == "invalid_input"
    assert "additive statistic" in response["error"]["message"]


@pytest.mark.usefixtures("energy")
async def test_analytics_ratio(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass, make_entry(("heat_pump", HEAT_PUMP_DATA)))

    async def hourly(
        _hass: HomeAssistant, ids: list[str], start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        return {
            stat: {
                start + hour * 3600: 4.0 if stat.endswith("_heat") else 1.0
                for hour in range(672)
            }
            for stat in ids
        }

    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ):
        response = await _analytics(hass, hass_ws_client, "heat_pump", "cop")
    assert response["success"]
    assert response["result"]["model"] == "weekday_ratio"
    assert response["result"]["next_week_total"] == 4


@pytest.mark.usefixtures("energy")
async def test_analytics_tariff_saving_uses_existing_grid_statistic(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    entry = make_entry(("pv", PV_DATA))
    await setup_entry(hass, entry)
    entry.runtime_data.household_state.levels = {"cheap": 1_700_000_000.0}

    async def hourly(
        _hass: HomeAssistant, ids: list[str], start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        assert set(ids) == {
            "electricity_lens:grid_cheap_saving",
            "electricity_lens:grid_hours",
        }
        tariff_saving = {start + hour * 3600: 0.1 for hour in range(672)}
        calculated_hours = {
            start + hour * 3600: 1.0 for hour in range(672) if hour != 2
        }
        return {
            "electricity_lens:grid_cheap_saving": tariff_saving,
            "electricity_lens:grid_hours": calculated_hours,
        }

    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ):
        response = await _analytics(hass, hass_ws_client, "grid", "cheap_saving")

    assert response["success"]
    result = response["result"]
    assert result["figure"] == "cheap_saving"
    assert result["valid_hours"] == 671
    assert result["complete_days"] == 27
    assert result["daily_history"][0] is None
    assert result["recent_week"] == pytest.approx(16.8)
    assert result["next_week_total"] == pytest.approx(16.8)
    assert result["scenario_30_days"] == pytest.approx(72)


@pytest.mark.usefixtures("energy")
async def test_analytics_battery(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    battery = {
        "type": "battery",
        "stat_energy_from": "sensor.discharge",
        "stat_energy_to": "sensor.charge",
    }
    await set_energy_prefs(
        hass, {**PREFS, "energy_sources": [*PREFS["energy_sources"], battery]}
    )
    await setup_entry(hass, make_entry(("pv", PV_DATA)))

    async def hourly(
        _hass: HomeAssistant, ids: list[str], start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        return {
            stat: {
                start + hour * 3600: 0.8 if stat == "sensor.discharge" else 1.0
                for hour in range(672)
            }
            for stat in ids
        }

    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ):
        response = await _analytics(
            hass, hass_ws_client, "battery", "battery_throughput_ratio"
        )
    assert response["success"]
    assert response["result"]["next_week_total"] == pytest.approx(80)


@pytest.mark.usefixtures("energy")
async def test_analytics_exposes_each_battery_and_keeps_aggregate(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    batteries = [
        {
            "type": "battery",
            "name": "Garage battery",
            "stat_energy_from": "sensor.discharge_garage",
            "stat_energy_to": "sensor.charge_garage",
        },
        {
            "type": "battery",
            "name": "House battery",
            "stat_energy_from": "sensor.discharge_house",
            "stat_energy_to": "sensor.charge_house",
        },
    ]
    await set_energy_prefs(
        hass, {**PREFS, "energy_sources": [*PREFS["energy_sources"], *batteries]}
    )
    await setup_entry(hass, make_entry())

    figures = await _figures(hass, hass_ws_client)
    battery_areas = [
        area
        for area in figures["result"]["analytics_areas"]
        if area["kind"] == "battery"
    ]
    aggregate = next(area for area in battery_areas if area["id"] == "battery")
    individual = {
        area["name"]: area for area in battery_areas if area["id"] != "battery"
    }
    assert aggregate["figures"] == ["charge", "discharge", "battery_throughput_ratio"]
    assert set(individual) == {"Garage battery", "House battery"}
    assert len({area["id"] for area in individual.values()}) == 2

    requested: list[str] = []

    async def hourly(
        _hass: HomeAssistant, ids: list[str], start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        requested.extend(ids)
        return {
            statistic: {start + hour * 3600: 0.25 for hour in range(672)}
            for statistic in ids
        }

    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ):
        aggregate_response = await _analytics(hass, hass_ws_client, "battery", "charge")

    assert aggregate_response["success"]
    assert requested == ["sensor.charge_garage", "sensor.charge_house"]
    assert aggregate_response["result"]["next_week_total"] == pytest.approx(84)

    requested.clear()
    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ):
        response = await _analytics(
            hass, hass_ws_client, individual["House battery"]["id"], "charge"
        )

    assert response["success"]
    assert requested == ["sensor.charge_house"]
    assert response["result"]["next_week_total"] == pytest.approx(42)


@pytest.mark.usefixtures("energy")
async def test_analytics_exposes_each_pv_source_and_keeps_aggregate(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """Solar analysis separates production meters and preserves their total."""
    sources = [
        {
            "type": "solar",
            "name": "Main roof",
            "stat_energy_from": "sensor.solar",
            "config_entry_solar_forecast": None,
        },
        {
            "type": "solar",
            "name": "Garage roof",
            "stat_energy_from": "sensor.solar_garage",
            "config_entry_solar_forecast": None,
        },
    ]
    await set_energy_prefs(
        hass,
        {
            **PREFS,
            "energy_sources": [
                source
                for source in PREFS["energy_sources"]
                if source["type"] != "solar"
            ]
            + sources,
        },
    )
    await setup_entry(hass, make_entry())

    figures = await _figures(hass, hass_ws_client)
    pv_areas = [
        area for area in figures["result"]["analytics_areas"] if area["kind"] == "solar"
    ]
    aggregate = next(area for area in pv_areas if area["id"] == "solar")
    individual = {area["name"]: area for area in pv_areas if area["id"] != "solar"}
    assert aggregate["figures"] == ["energy"]
    assert set(individual) == {"Main roof", "Garage roof"}
    assert len({area["id"] for area in individual.values()}) == 2

    requested: list[str] = []

    async def hourly(
        _hass: HomeAssistant, ids: list[str], start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        requested.extend(ids)
        return {
            statistic: {start + hour * 3600: 0.25 for hour in range(672)}
            for statistic in ids
        }

    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ):
        aggregate_response = await _analytics(hass, hass_ws_client, "solar", "energy")

    assert aggregate_response["success"]
    assert requested == ["sensor.solar", "sensor.solar_garage"]
    assert aggregate_response["result"]["next_week_total"] == pytest.approx(84)

    requested.clear()
    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ):
        response = await _analytics(
            hass,
            hass_ws_client,
            individual["Garage roof"]["id"],
            "energy",
        )

    assert response["success"]
    assert requested == ["sensor.solar_garage"]
    assert response["result"]["next_week_total"] == pytest.approx(42)


async def test_decision_command(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    from homeassistant.setup import async_setup_component  # noqa: PLC0415

    assert await async_setup_component(hass, "electricity_lens", {})
    client = await hass_ws_client(hass)

    await client.send_json_auto_id(
        {
            "type": "electricity_lens/decision",
            "mode": "schedule",
            "payload": '{"prices":[0.4,0.1],"duration":1,"energy":2}',
        }
    )
    response = await client.receive_json()
    assert response["success"]
    assert response["result"]["result"]["best"]["start_hour"] == 1

    await client.send_json_auto_id(
        {
            "type": "electricity_lens/decision",
            "mode": "schedule_intervals",
            "payload": '{"prices":[0.4,0.1],"duration_slots":1,"energy":1,"slot_minutes":15,"grid_only":true}',
        }
    )
    response = await client.receive_json()
    assert response["success"]
    assert response["result"]["result"]["best"]["start_slot"] == 1

    await client.send_json_auto_id(
        {
            "type": "electricity_lens/decision",
            "mode": "simulate_portfolio",
            "payload": json.dumps(
                {
                    "slot_minutes": 60,
                    "prices": [0.4, 0.1],
                    "grid_only": True,
                    "devices": [
                        {
                            "id": "washer",
                            "profile": [1],
                            "reference_start_slot": 0,
                        },
                        {
                            "id": "dishwasher",
                            "profile": [1],
                            "reference_start_slot": 0,
                        },
                    ],
                }
            ),
        }
    )
    response = await client.receive_json()
    assert response["success"]
    assert response["result"]["result"]["best"]["cost"] == pytest.approx(0.2)
    assert response["result"]["result"]["best"]["starts"] == {
        "washer": 1,
        "dishwasher": 1,
    }

    await client.send_json_auto_id(
        {
            "type": "electricity_lens/decision",
            "mode": "forecast_interval_inputs",
            "payload": '{"start":"2026-10-25T00:15:00Z","slots":1,"prices":{"2026-10-25T00:15:00Z":0.2}}',
        }
    )
    response = await client.receive_json()
    assert response["success"]
    assert response["result"]["result"]["prices"] == [0.2]

    await client.send_json_auto_id(
        {
            "type": "electricity_lens/decision",
            "mode": "forecast_interval_inputs",
            "payload": json.dumps(
                {
                    "start": "2026-10-25T00:15:00Z",
                    "slots": 1,
                    "price_timestamp_field": "start",
                    "price_value_field": "price",
                    "prices": [{"start": "2026-10-25T00:15:00Z", "price": -0.1}],
                }
            ),
        }
    )
    response = await client.receive_json()
    assert response["success"]
    assert response["result"]["result"]["prices"] == [-0.1]

    await client.send_json_auto_id(
        {
            "type": "electricity_lens/decision",
            "mode": "economics",
            "payload": '{"investment":100,"annual_saving":110,"years":1}',
        }
    )
    response = await client.receive_json()
    assert response["success"]
    assert response["result"]["result"]["irr_percent"] == pytest.approx(10)

    await client.send_json_auto_id(
        {
            "type": "electricity_lens/decision",
            "mode": "match_reference",
            "payload": '{"brand":"Beko","model":"BDIS36120Q 7671502635"}',
        }
    )
    response = await client.receive_json()
    assert response["success"]
    assert response["result"]["result"]["reference"]["id"] == "1288108"

    for mode, payload in (
        ("wrong", "{}"),
        ("schedule", "[]"),
        ("schedule", "not-json"),
        ("schedule", "{}"),
        ("schedule", " " * 128001),
    ):
        await client.send_json_auto_id(
            {"type": "electricity_lens/decision", "mode": mode, "payload": payload}
        )
        response = await client.receive_json()
        assert response["error"]["code"] == "invalid_input"


@pytest.mark.usefixtures("energy")
async def test_analytics_budget_and_quantity(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass, make_entry(("pv", PV_DATA)))

    async def hourly(
        _hass: HomeAssistant, ids: list[str], start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        return {ids[0]: {start + hour * 3600: 1.0 for hour in range(672)}}

    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ):
        response = await _analytics(
            hass,
            hass_ws_client,
            figure="cost",
            reference="40",
            quantity="4",
            budget="500",
        )
    assert response["success"]
    result = response["result"]
    assert result["normalized_week"] == 42
    assert result["reference_difference"] == 2
    assert result["budget_difference"] == 220
    assert result["budget_exceeded"] is True


@pytest.mark.usefixtures("energy")
async def test_profile_commands(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    entry = make_entry(("pv", PV_DATA))
    await setup_entry(hass, entry)
    client = await hass_ws_client(hass)

    async def command(action: str, **fields: str) -> Any:
        await client.send_json_auto_id(
            {
                "type": "electricity_lens/profile",
                "area": "household",
                "figure": "cost",
                "action": action,
                **fields,
            }
        )
        return await client.receive_json()

    assert (await command("get"))["result"] is None
    response = await command(
        "save",
        payload='{"reference":25,"quantity":2,"budget":300,"source":"Energy label"}',
    )
    assert response["success"]
    assert response["result"]["source"] == "Energy label"
    assert (await command("get"))["result"] == response["result"]
    assert (await command("save", payload='{"quantity":0}'))["error"]["code"] == (
        "invalid_input"
    )
    assert (await command("save", payload="[]"))["error"]["code"] == "invalid_input"
    assert (await command("save", figure="bad"))["error"]["code"] == "unknown_figure"
    assert (await command("bad"))["error"]["code"] == "invalid_input"
    assert (await command("delete"))["success"]
    assert (await command("get"))["result"] is None


async def test_profile_not_loaded(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    from homeassistant.setup import async_setup_component  # noqa: PLC0415

    assert await async_setup_component(hass, "electricity_lens", {})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {
            "type": "electricity_lens/profile",
            "area": "household",
            "figure": "energy",
            "action": "get",
        }
    )
    assert (await client.receive_json())["error"]["code"] == "not_loaded"


@pytest.mark.usefixtures("energy")
async def test_registered_reference_match(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass, make_entry(("pv", PV_DATA)))
    client = await hass_ws_client(hass)

    async def command(area: str) -> Any:
        await client.send_json_auto_id(
            {"type": "electricity_lens/reference_match", "area": area}
        )
        return await client.receive_json()

    with patch(
        "custom_components.electricity_lens.websocket_api.device_identity",
        return_value=("Beko", "BDIS36120Q 7671502635"),
    ) as identity:
        response = await command("device_sensor_washer")
    identity.assert_called_once_with(hass, "sensor.washer")
    assert response["result"]["reference"]["id"] == "1288108"
    assert response["result"]["identity_available"] is True
    with patch(
        "custom_components.electricity_lens.websocket_api.device_identity",
        return_value=None,
    ):
        response = await command("device_sensor_washer")
    assert response["result"] == {
        "catalog_version": "2026.12.12",
        "identity_available": False,
        "reference": None,
        "candidates": 0,
    }
    with patch(
        "custom_components.electricity_lens.websocket_api.device_identity",
        return_value=("x" * 201, "Model"),
    ):
        response = await command("device_sensor_washer")
    assert response["result"]["identity_available"] is True
    assert response["result"]["reference"] is None
    assert (await command("household"))["error"]["code"] == "unknown_device"
    with (
        patch(
            "custom_components.electricity_lens.websocket_api.device_area",
            return_value="collision",
        ),
        patch(
            "custom_components.electricity_lens.websocket_api.device_identity"
        ) as identity,
    ):
        assert (await command("collision"))["error"]["code"] == "ambiguous_device"
        identity.assert_not_called()


async def test_registered_reference_match_not_loaded(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    from homeassistant.setup import async_setup_component  # noqa: PLC0415

    assert await async_setup_component(hass, "electricity_lens", {})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": "electricity_lens/reference_match", "area": "device_sensor_washer"}
    )
    assert (await client.receive_json())["error"]["code"] == "not_loaded"


@pytest.mark.usefixtures("energy")
async def test_device_operation(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass, make_entry(("pv", PV_DATA)))
    client = await hass_ws_client(hass)

    async def command(area: str, threshold: str) -> Any:
        await client.send_json_auto_id(
            {
                "type": "electricity_lens/operation",
                "area": area,
                "threshold": threshold,
            }
        )
        return await client.receive_json()

    async def hourly(
        _hass: HomeAssistant, ids: list[str], start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        assert ids == ["sensor.washer"]
        return {ids[0]: {start: 0, start + 3600: 0.4, start + 7200: 0}}

    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ):
        response = await command("device_sensor_washer", "100")
    assert response["success"]
    assert response["result"]["average_energy_kwh"] == 0.4
    assert response["result"]["valid_hours"] == 3
    assert (await command("household", "100"))["error"]["code"] == "unknown_device"
    assert (await command("device_sensor_washer", "nan"))["error"]["code"] == (
        "invalid_input"
    )


@pytest.mark.usefixtures("energy")
async def test_device_operation_uses_power_history_when_available(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass, make_entry(("pv", PV_DATA)))
    coordinator = hass.config_entries.async_loaded_entries("electricity_lens")[
        0
    ].runtime_data
    setup = coordinator.setup
    assert setup is not None
    washer = setup.device("sensor.washer")
    assert washer is not None
    coordinator.setup = replace(
        setup,
        devices=tuple(
            replace(device, power="sensor.washer_power")
            if device.stat == washer.stat
            else device
            for device in setup.devices
        ),
    )
    client = await hass_ws_client(hass)
    samples = [(0, 0), (60, 200), (120, 200), (180, 0), (240, 0)]
    with (
        patch(
            "custom_components.electricity_lens.websocket_api.async_power_changes",
            return_value=samples,
        ),
        patch(
            "custom_components.electricity_lens.websocket_api.async_hourly_changes",
            side_effect=AssertionError("Power history should be preferred"),
        ),
    ):
        await client.send_json_auto_id(
            {
                "type": "electricity_lens/operation",
                "area": "device_sensor_washer",
                "threshold": "100",
            }
        )
        response = await client.receive_json()
    assert response["success"]
    assert response["result"]["method"] == "power_sensor"
    assert response["result"]["hours"] == 168
    assert response["result"]["valid_hours"] == pytest.approx(4 / 60)
    assert response["result"]["periods"][0]["energy_kwh"] == pytest.approx(
        0.0066667, abs=1e-7
    )


@pytest.mark.usefixtures("energy")
async def test_device_operation_falls_back_when_power_history_is_unusable(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass, make_entry(("pv", PV_DATA)))
    coordinator = hass.config_entries.async_loaded_entries("electricity_lens")[
        0
    ].runtime_data
    setup = coordinator.setup
    assert setup is not None
    washer = setup.device("sensor.washer")
    assert washer is not None
    coordinator.setup = replace(
        setup,
        devices=tuple(
            replace(device, power="sensor.washer_power")
            if device.stat == washer.stat
            else device
            for device in setup.devices
        ),
    )
    client = await hass_ws_client(hass)
    with (
        patch(
            "custom_components.electricity_lens.websocket_api.async_power_changes",
            return_value=[(0, None), (1, None)],
        ),
        patch(
            "custom_components.electricity_lens.websocket_api.async_hourly_changes",
            return_value={},
        ),
    ):
        await client.send_json_auto_id(
            {
                "type": "electricity_lens/operation",
                "area": "device_sensor_washer",
                "threshold": "100",
            }
        )
        response = await client.receive_json()
    assert response["success"]
    assert response["result"]["method"] == "hourly_statistics"
    assert response["result"]["hours"] == 28 * 24


@pytest.mark.usefixtures("energy")
async def test_pv_forecast(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass, make_entry(("pv", PV_DATA)))
    client = await hass_ws_client(hass)

    async def command(base_load: str) -> Any:
        await client.send_json_auto_id(
            {
                "type": "electricity_lens/pv_forecast",
                "start": "2026-12-09T12:00:00Z",
                "hours": "2",
                "base_load": base_load,
            }
        )
        return await client.receive_json()

    with patch(
        "custom_components.electricity_lens.websocket_api.async_solar_hourly_maps",
        return_value=[{"2026-12-09T12:00:00Z": 1500}],
    ):
        response = await command("500")
    assert response["success"]
    assert response["result"]["generation"] == [1.5, None]
    assert response["result"]["surplus"] == {"2026-12-09T12:00:00+00:00": 1}
    assert (await command("-1"))["error"]["code"] == "invalid_input"


async def test_pv_forecast_not_loaded(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    from homeassistant.setup import async_setup_component  # noqa: PLC0415

    assert await async_setup_component(hass, "electricity_lens", {})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {
            "type": "electricity_lens/pv_forecast",
            "start": "2026-12-09T12:00:00Z",
            "hours": "2",
            "base_load": "500",
        }
    )
    assert (await client.receive_json())["error"]["code"] == "not_loaded"


@pytest.mark.usefixtures("energy")
async def test_pv_forecast_provider_error(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    await setup_entry(hass, make_entry(("pv", PV_DATA)))
    client = await hass_ws_client(hass)
    with patch(
        "custom_components.electricity_lens.websocket_api.async_solar_hourly_maps",
        side_effect=EnergyInterfaceError("Unavailable"),
    ):
        await client.send_json_auto_id(
            {
                "type": "electricity_lens/pv_forecast",
                "start": "2026-12-09T12:00:00Z",
                "hours": "2",
                "base_load": "500",
            }
        )
        assert (await client.receive_json())["error"]["code"] == "energy_interface"


async def test_battery_decision(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    from homeassistant.setup import async_setup_component  # noqa: PLC0415

    assert await async_setup_component(hass, "electricity_lens", {})
    client = await hass_ws_client(hass)
    charge = ",".join(["10"] * 28)
    discharge = ",".join(["8"] * 28)
    payload = f'{{"charge":[{charge}],"discharge":[{discharge}],"capacity_kwh":10}}'
    await client.send_json_auto_id(
        {
            "type": "electricity_lens/decision",
            "mode": "battery_analysis",
            "payload": payload,
        }
    )
    response = await client.receive_json()
    assert response["success"]
    assert response["result"]["result"]["equivalent_cycles"] == 22.4
