"""Tests for the config flow and the category subentry flows."""

# Flow results declare their keys as optional; the tests know the step.
# pyright: reportTypedDictNotRequiredAccess=false

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import MappingProxyType
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER, ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.electricity_lens.config_flow import (
    async_scop_needed,
    device_heat_meters,
    format_date,
    historical_data_from_input,
    historical_schema,
    meters_data,
    validate_meters,
    validate_values,
    values_form_input,
)
from custom_components.electricity_lens.const import (
    CATEGORY_HEAT_PUMP,
    CATEGORY_WALLBOX,
    COMPARISON_COMBUSTION,
    CONF_SYSTEM_ID,
    DOMAIN,
    HEATING_GAS,
    VALUE_SCOP,
)
from custom_components.electricity_lens.sources import EnergyInterfaceError

from .conftest import (
    HEAT_PUMP_DATA,
    PREFS,
    PV_DATA,
    WALLBOX_DATA,
    import_hourly,
    make_entry,
    set_energy_prefs,
    setup_entry,
)

HEAT_PUMP_METERS: dict[str, Any] = {
    "meters": ["sensor.heat_pump"],
    "heating": "gas",
    "investment": 9000,
}
HEAT_PUMP_VALUES: dict[str, Any] = {
    "gas_price": 0.11,
    "scop": 3.8,
    "gas_price_entity": "input_number.gas_price",
}
WALLBOX_METERS: dict[str, Any] = {"meters": ["sensor.wallbox"]}
WALLBOX_VALUES: dict[str, Any] = {
    "ev_consumption": 20,
    "combustion_consumption": 7,
    "fuel_price": 1.75,
}


@pytest.fixture(autouse=True)
async def energy_prefs(hass: HomeAssistant) -> None:
    """Set up an energy dashboard without statistics."""
    hass.config.currency = "EUR"
    assert await async_setup_component(hass, "energy", {})
    await set_energy_prefs(hass, PREFS)


def _options(result: Any, field: str) -> list[Any]:
    selector = next(
        value for key, value in result["data_schema"].schema.items() if key == field
    )
    return list(selector.config["options"])


def _unit(result: Any, field: str) -> str:
    selector = next(
        value for key, value in result["data_schema"].schema.items() if key == field
    )
    return selector.config["unit_of_measurement"]


def _fields(result: Any) -> list[str]:
    return [str(key) for key in result["data_schema"].schema]


def _suggested(result: Any) -> dict[str, Any]:
    return {
        str(key): key.description.get("suggested_value")
        for key in result["data_schema"].schema
        if key.description
    }


async def _start(hass: HomeAssistant, categories: list[str]) -> Any:
    """Choose categories in the overview and skip the household."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"categories": categories}
    )
    assert result["step_id"] == "household"
    return await hass.config_entries.flow.async_configure(result["flow_id"], {})


async def test_full_setup(hass: HomeAssistant) -> None:
    """The overview leads through the steps of each chosen category."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["description_placeholders"] == {
        "grid": "✓",
        "export": "✓",
        "compensation": "✓",
        "solar": "1",
        "battery": "–",
        "devices": "3",
    }
    # Nothing is preselected.
    assert _suggested(result) == {}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"categories": ["pv", "heat_pump", "wallbox"]}
    )
    assert result["step_id"] == "household"
    assert _fields(result) == ["standing_charge"]
    assert _suggested(result) == {}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"standing_charge": 12.5}
    )
    assert result["step_id"] == "pv"
    assert "since" in result["description_placeholders"]  # pyright: ignore[reportOperatorIssue]
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"investment": 14500}
    )
    assert result["step_id"] == "heat_pump"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], HEAT_PUMP_METERS
    )
    # Without heat meters the seasonal COP is needed.
    assert result["step_id"] == "heat_pump_values_gas_scop"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], HEAT_PUMP_VALUES
    )
    assert result["step_id"] == "wallbox"
    # A meter chosen for the heat pump is not offered again.
    assert [option["value"] for option in _options(result, "meters")] == [
        "sensor.wallbox",
        "sensor.washer",
    ]
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], WALLBOX_METERS
    )
    assert result["step_id"] == "wallbox_values"
    with patch(
        "custom_components.electricity_lens.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], WALLBOX_VALUES
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    entry = result["result"]
    assert entry.minor_version == 4
    assert entry.options == {"standing_charge": 12.5}
    subentries = {s.subentry_type: s for s in entry.subentries.values()}
    assert subentries["pv"].data["investment"] == 14500
    assert subentries["pv"].title == "Solar"
    heat_pump = dict(subentries["heat_pump"].data)
    assert heat_pump.pop("setup_at") > 0
    assert heat_pump == {
        "meters": ["sensor.heat_pump"],
        "heat_meters": [],
        "heating": "gas",
        "investment": 9000,
        "before": {"price": 0.11, "scop": 3.8},
        "current": {
            "price": 0.11,
            "scop": 3.8,
            "price_entity": "input_number.gas_price",
        },
    }
    assert subentries["wallbox"].data["before"] == {
        "ev_consumption": 20,
        "combustion_consumption": 7,
        "price": 1.75,
    }
    assert subentries["wallbox"].title == "Electric car"


async def test_setup_validation(hass: HomeAssistant) -> None:
    """Missing choices and values of 0 are rejected."""
    result = await _start(hass, ["heat_pump"])
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {
        "meters": "meters_required",
        "heating": "heating_required",
    }
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**HEAT_PUMP_METERS, "heating": "oil"}
    )
    assert result["step_id"] == "heat_pump_values_oil_scop"
    assert "oil_price" in _fields(result)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"oil_price": 0, "scop": 0.5, "tariff": 0}
    )
    assert result["errors"] == {
        "oil_price": "value_required",
        "scop": "scop_range",
        "tariff": "value_required",
    }
    with patch(
        "custom_components.electricity_lens.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"oil_price": 1.1, "scop": 3.5}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    heat_pump = next(iter(result["result"].subentries.values())).data
    assert heat_pump["before"] == {"price": 1.1, "scop": 3.5}


async def test_scop_only_where_heat_data_is_missing(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """With heat data from the start no COP is asked; with later data, until when."""
    import_hourly(hass, "sensor.heat_pump", data_start, [0.0, 1.0, 1.0, 1.0])
    import_hourly(hass, "sensor.heat", data_start, [0.0, 4.0, 4.0, 4.0])
    import_hourly(hass, "sensor.heat_late", data_start + timedelta(hours=2), [0.0, 4.0])
    await async_wait_recording_done(hass)

    result = await _start(hass, ["heat_pump"])
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**HEAT_PUMP_METERS, "heat_meters": ["sensor.heat"]}
    )
    assert result["step_id"] == "heat_pump_values_gas"
    assert "scop" not in _fields(result)

    result = await _start(hass, ["heat_pump"])
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**HEAT_PUMP_METERS, "heat_meters": ["sensor.heat_late"]}
    )
    assert result["step_id"] == "heat_pump_values_gas_scop_until"
    assert result["description_placeholders"]["heat_until"]  # pyright: ignore[reportOptionalSubscript]


def _heat_device(hass: HomeAssistant, *sensors: tuple[str, str, bool]) -> str:
    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("test", "heat")}
    )
    registry = er.async_get(hass)
    for object_id, device_class, disabled in sensors:
        registry.async_get_or_create(
            "sensor",
            "test",
            unique_id=object_id,
            config_entry=entry,
            suggested_object_id=object_id,
            device_id=device.id,
            original_device_class=device_class,
            disabled_by=(er.RegistryEntryDisabler.USER if disabled else None),
        )
    return device.id


async def test_device_heat_meter_ignores_disabled_and_non_energy(
    hass: HomeAssistant,
) -> None:
    device = _heat_device(
        hass,
        ("heat", "energy", False),
        ("power", "power", False),
        ("old", "energy", True),
    )
    assert device_heat_meters(hass, device) == ["sensor.heat"]
    data = {**HEAT_PUMP_METERS, "heat_device": device}
    assert validate_meters(hass, "heat_pump", data) == {}
    assert meters_data(hass, "heat_pump", data)["heat_meters"] == ["sensor.heat"]


async def test_device_heat_meter_rejects_ambiguous_device(
    hass: HomeAssistant,
) -> None:
    device = _heat_device(
        hass, ("heat_a", "energy", False), ("heat_b", "energy", False)
    )
    data = {**HEAT_PUMP_METERS, "heat_device": device}
    assert validate_meters(hass, "heat_pump", data) == {
        "heat_device": "heat_device_ambiguous"
    }


async def test_device_heat_meter_rejects_device_without_energy_meter(
    hass: HomeAssistant,
) -> None:
    device = _heat_device(hass, ("power", "power", False))
    data = {**HEAT_PUMP_METERS, "heat_device": device}
    assert validate_meters(hass, "heat_pump", data) == {
        "heat_device": "heat_device_none"
    }


async def test_manual_heat_meters_override_device(hass: HomeAssistant) -> None:
    device = _heat_device(
        hass, ("heat_a", "energy", False), ("heat_b", "energy", False)
    )
    data = {
        **HEAT_PUMP_METERS,
        "heat_device": device,
        "heat_meters": ["sensor.manual"],
    }
    assert validate_meters(hass, "heat_pump", data) == {}
    assert meters_data(hass, "heat_pump", data)["heat_meters"] == ["sensor.manual"]


async def test_scop_needed_until_all_heat_meters_have_data(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """COP is requested until the latest selected heat meter starts."""
    import_hourly(hass, "sensor.heat_pump", data_start, [0.0, 1.0, 1.0, 1.0])
    import_hourly(hass, "sensor.heat", data_start, [0.0, 4.0, 4.0, 4.0])
    import_hourly(hass, "sensor.heat_late", data_start + timedelta(hours=2), [0.0, 4.0])
    await async_wait_recording_done(hass)

    scop, heat_start = await async_scop_needed(
        hass, ["sensor.heat_pump"], ["sensor.heat", "sensor.heat_late"]
    )

    assert scop is True
    assert heat_start == pytest.approx((data_start + timedelta(hours=2)).timestamp())


async def test_household_only(hass: HomeAssistant) -> None:
    """Without categories only the household is set up."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["step_id"] == "household"
    assert result["last_step"] is True
    with patch(
        "custom_components.electricity_lens.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"standing_charge": 9}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].options == {"standing_charge": 9}
    assert not result["result"].subentries


async def test_household_only_without_solar_and_devices(hass: HomeAssistant) -> None:
    """Without solar and devices the overview offers no category."""
    await set_energy_prefs(
        hass,
        {"energy_sources": PREFS["energy_sources"][:1], "device_consumption": []},
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["step_id"] == "user_household_only"
    assert _fields(result) == []
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["step_id"] == "household"


async def test_setup_aborts(hass: HomeAssistant) -> None:
    """Setup ends with an explanation without a grid import with a price."""
    await set_energy_prefs(hass, {"energy_sources": [], "device_consumption": []})
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_energy_dashboard"


@pytest.mark.parametrize(
    ("prefs", "step_id", "options"),
    [
        ({"device_consumption": []}, "user_no_devices", ["pv"]),
        (
            {"energy_sources": PREFS["energy_sources"][:1]},
            "user_no_solar",
            ["heat_pump", "wallbox"],
        ),
    ],
)
async def test_only_possible_categories_offered(
    hass: HomeAssistant, prefs: dict[str, Any], step_id: str, options: list[str]
) -> None:
    """Only possible categories are offered, and the overview says what is missing."""
    await set_energy_prefs(hass, prefs)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["step_id"] == step_id
    assert _options(result, "categories") == options


async def test_pv_without_feed_in(hass: HomeAssistant) -> None:
    """The PV step warns when the energy dashboard has no feed-in."""
    grid = {**PREFS["energy_sources"][0], "stat_energy_to": None}
    await set_energy_prefs(hass, {"energy_sources": [grid, PREFS["energy_sources"][1]]})
    result = await _start(hass, ["pv"])
    assert result["step_id"] == "pv_no_export"
    with patch(
        "custom_components.electricity_lens.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_setup_aborts_on_interface_error(hass: HomeAssistant) -> None:
    """A changed energy interface ends setup."""
    with patch(
        "custom_components.electricity_lens.config_flow.async_get_energy_setup",
        side_effect=EnergyInterfaceError("moved"),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "energy_interface"


async def test_single_instance(hass: HomeAssistant) -> None:
    """The household can be set up only once."""
    MockConfigEntry(domain=DOMAIN, data={}).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_add_category(hass: HomeAssistant) -> None:
    """A category can be added later, with the same steps as in the setup."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "wallbox"), context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert [option["value"] for option in _options(result, "meters")] == [
        "sensor.wallbox",
        "sensor.washer",
    ]
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert result["errors"] == {"meters": "meters_required"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], WALLBOX_METERS
    )
    assert result["step_id"] == "wallbox_values"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**WALLBOX_VALUES, "fuel_price": 0}
    )
    assert result["errors"] == {"fuel_price": "value_required"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], WALLBOX_VALUES
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done(wait_background_tasks=True)
    assert {s.subentry_type for s in entry.subentries.values()} == {
        "heat_pump",
        "wallbox",
    }
    assert hass.states.get("sensor.electric_car_saving") is not None


async def test_add_second_heat_pump_with_scoped_statistics(hass: HomeAssistant) -> None:
    """A second heat pump gets a distinct identity and does not replace the first."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    first = next(iter(entry.subentries.values()))

    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "heat_pump"), context={"source": SOURCE_USER}
    )
    assert [option["value"] for option in _options(result, "meters")] == [
        "sensor.wallbox",
        "sensor.washer",
    ]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"meters": ["sensor.wallbox"], "heating": "gas"}
    )
    assert result["step_id"] == "heat_pump_values_gas_scop"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], HEAT_PUMP_VALUES
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    second = next(
        subentry
        for subentry in entry.subentries.values()
        if subentry.subentry_id != first.subentry_id
    )
    system_id = second.data[CONF_SYSTEM_ID]
    assert len(system_id) == 8
    assert first.data.get(CONF_SYSTEM_ID) is None
    assert second.unique_id == f"heat_pump_{system_id}"
    assert "Wallbox" in second.title


async def test_add_pv_aborts_if_another_flow_added_pv(hass: HomeAssistant) -> None:
    """A second concurrent PV flow cannot add a duplicate PV subentry."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "pv"), context={"source": SOURCE_USER}
    )
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data=MappingProxyType(PV_DATA),
            subentry_type="pv",
            title="Solar",
            unique_id="pv",
        ),
    )

    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"investment": 10000}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_add_wallbox_aborts_if_meter_becomes_taken(hass: HomeAssistant) -> None:
    """A meter claimed after selection is rejected before creating the subentry."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "wallbox"), context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"meters": ["sensor.washer"]}
    )
    subentry = next(iter(entry.subentries.values()))
    hass.config_entries.async_update_subentry(
        entry, subentry, data={**subentry.data, "meters": ["sensor.washer"]}
    )

    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], WALLBOX_VALUES
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "meters_in_use"


async def test_pv_with_battery_asks_for_its_cost(hass: HomeAssistant) -> None:
    """With a battery in the energy dashboard, its cost is asked on its own."""
    battery = {
        "type": "battery",
        "stat_energy_from": "sensor.discharge",
        "stat_energy_to": "sensor.charge",
    }
    await set_energy_prefs(
        hass, {**PREFS, "energy_sources": [*PREFS["energy_sources"], battery]}
    )
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "pv"), context={"source": SOURCE_USER}
    )
    assert _fields(result) == ["investment", "battery_investment"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"investment": 12000, "battery_investment": 6000}
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _data(entry, "pv")["battery_investment"] == 6000

    result = await _reconfigure(hass, entry, "pv", "investment")
    assert _suggested(result)["battery_investment"] == 6000
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"investment": 12000}
    )
    assert result["reason"] == "investment_saved"
    assert "battery_investment" not in _data(entry, "pv")


async def test_add_heat_pump_without_former_heating(hass: HomeAssistant) -> None:
    """A new build's heat pump asks for no prices and has no saving sensors."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "heat_pump"), context={"source": SOURCE_USER}
    )
    assert "none" in _options(result, "heating")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**HEAT_PUMP_METERS, "heating": "none"}
    )
    assert result["errors"] == {"investment": "investment_without_comparison"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"meters": ["sensor.heat_pump"], "heating": "none"}
    )
    assert result["step_id"] == "heat_pump_values_none_scop"
    assert _fields(result) == ["scop", "scop_entity", "tariff"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"scop": 4.2}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done(wait_background_tasks=True)
    data = _data(entry, "heat_pump")
    assert data["before"] == data["current"] == {"scop": 4.2}
    assert "investment" not in data
    assert hass.states.get("sensor.heat_pump_saving") is None


async def test_heat_pump_replacing_pellets(hass: HomeAssistant) -> None:
    """A pellet heating asks for its price per kilogram, now and before."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "heat_pump"), context={"source": SOURCE_USER}
    )
    assert _options(result, "heating") == [
        "gas",
        "oil",
        "lpg",
        "pellets",
        "district_heating",
        "electric",
        "none",
    ]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**HEAT_PUMP_METERS, "heating": "pellets"}
    )
    assert result["step_id"] == "heat_pump_values_pellets_scop"
    assert _unit(result, "pellets_price") == "EUR/kg"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"pellets_price": 0.35, "scop": 4.0}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _data(entry, "heat_pump")["before"] == {"price": 0.35, "scop": 4.0}

    result = await _reconfigure(hass, entry, "heat_pump", "now")
    assert result["step_id"] == "now_pellets"
    assert _suggested(result)["pellets_price"] == 0.35
    result = await _reconfigure(hass, entry, "heat_pump", "before")
    assert result["step_id"] == "before_pellets"


async def test_reconfigure_without_former_heating(hass: HomeAssistant) -> None:
    """Values from now on and before the setup ask for no price."""
    values = {"scop": 4.0}
    entry = make_entry(
        (
            "heat_pump",
            {
                **HEAT_PUMP_DATA,
                "heating": "none",
                "investment": None,
                "before": values,
                "current": values,
            },
        )
    )
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "heat_pump", "now")
    assert result["step_id"] == "now_none"
    assert _fields(result) == ["scop", "scop_entity", "tariff"]
    assert _suggested(result)["scop"] == 4.0
    await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"scop": 3.5, "tariff": 0.24}
    )
    assert _data(entry, "heat_pump")["current"] == {"scop": 3.5, "tariff": 0.24}

    result = await _reconfigure(hass, entry, "heat_pump", "before")
    assert result["step_id"] == "before_none"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"scop": 3.9}
    )
    assert result["reason"] == "recomputing"
    assert _data(entry, "heat_pump")["before"] == {"scop": 3.9}


async def test_add_car_without_comparison(hass: HomeAssistant) -> None:
    """A car compared with nothing asks only for its own tariff."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "wallbox"), context={"source": SOURCE_USER}
    )
    assert _options(result, "comparison") == ["combustion", "none"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {**WALLBOX_METERS, "comparison": "none", "investment": 5000},
    )
    assert result["errors"] == {"investment": "investment_without_comparison"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**WALLBOX_METERS, "comparison": "none"}
    )
    assert result["step_id"] == "wallbox_values_none"
    assert _fields(result) == ["tariff"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"tariff": 0.25}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done(wait_background_tasks=True)
    data = _data(entry, "wallbox")
    assert data["comparison"] == "none"
    assert data["before"] == data["current"] == {"tariff": 0.25}
    assert hass.states.get("sensor.electric_car_saving") is None


async def test_reconfigure_car_without_comparison(hass: HomeAssistant) -> None:
    """Compared with nothing, the car's values are only its tariff."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "wallbox", "meters")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**WALLBOX_METERS, "comparison": "none"}
    )
    assert result["step_id"] == "wallbox_values_none"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert result["reason"] == "recomputing"
    assert _data(entry, "wallbox")["current"] == {}

    result = await _reconfigure(hass, entry, "wallbox", "now")
    assert result["step_id"] == "now_none"
    assert _fields(result) == ["tariff"]
    await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"tariff": 0.22}
    )
    assert _data(entry, "wallbox")["current"] == {"tariff": 0.22}

    result = await _reconfigure(hass, entry, "wallbox", "before")
    assert result["step_id"] == "before_none"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"tariff": 0.21}
    )
    assert _data(entry, "wallbox")["before"] == {"tariff": 0.21}


async def test_add_pv(hass: HomeAssistant) -> None:
    """The PV plant is added in one step."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "pv"), context={"source": SOURCE_USER}
    )
    assert result["step_id"] == "pv"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"investment": 12000}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    pv = next(s for s in entry.subentries.values() if s.subentry_type == "pv")
    assert pv.data["investment"] == 12000


async def test_add_category_twice(hass: HomeAssistant) -> None:
    """Each category exists once."""
    entry = make_entry(("pv", {}))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "pv"), context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_add_unavailable_category(hass: HomeAssistant) -> None:
    """A category the energy dashboard has no data for cannot be added."""
    entry = make_entry(("pv", {}))
    await setup_entry(hass, entry)
    await set_energy_prefs(hass, {"device_consumption": []})
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "heat_pump"), context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_available"


async def test_add_category_interface_error(hass: HomeAssistant) -> None:
    """A changed energy interface ends adding a category."""
    entry = make_entry(("pv", {}))
    await setup_entry(hass, entry)
    with patch(
        "custom_components.electricity_lens.config_flow.async_get_energy_setup",
        side_effect=EnergyInterfaceError("moved"),
    ):
        result = await hass.config_entries.subentries.async_init(
            (entry.entry_id, "heat_pump"), context={"source": SOURCE_USER}
        )
    assert result["reason"] == "energy_interface"


async def _reconfigure(
    hass: HomeAssistant, entry: MockConfigEntry, category: str, option: str
) -> Any:
    subentry = next(s for s in entry.subentries.values() if s.subentry_type == category)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, category),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": subentry.subentry_id},
    )
    assert result["type"] is FlowResultType.MENU
    return await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": option}
    )


def _data(entry: MockConfigEntry, category: str) -> dict[str, Any]:
    return dict(
        next(s for s in entry.subentries.values() if s.subentry_type == category).data
    )


def test_historical_pv_battery_without_export_meter(
    hass: HomeAssistant,
) -> None:
    """PV baselines cover a configured battery and a manually entered export."""
    schema = historical_schema(hass, "pv", "gas", has_battery=True)
    assert {str(key) for key in schema.schema} >= {
        "battery_charge_kwh",
        "battery_discharge_kwh",
    }
    data = historical_data_from_input(
        "pv",
        "gas",
        {
            "since": "2020-01-01",
            "solar_kwh": 10000,
            "export_kwh": 4000,
            "battery_charge_kwh": 1000,
            "battery_discharge_kwh": 800,
            "electricity_price": 0.30,
            "feed_in_price": 0.08,
        },
        has_battery=True,
        has_export=False,
    )
    assert data is not None
    assert data["battery_charge_kwh"] == 1000
    assert data["battery_discharge_kwh"] == 800


async def test_historical_baseline_replaces_overlapping_recorder_data(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Aggregate totals through today replace, rather than overlap, recorder data."""
    import_hourly(hass, "sensor.solar", data_start, [0.0, 2.0])
    await async_wait_recording_done(hass)
    entry = make_entry(("pv", {}))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "pv", "historical")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "historical_enabled": True,
            "since": data_start.date().isoformat(),
            "solar_kwh": 10000,
            "export_kwh": 4000,
            "electricity_price": 0.30,
            "feed_in_price": 0.08,
        },
    )
    assert result["reason"] == "recomputing"
    historical = _data(entry, "pv")["historical_data"]
    assert historical["since"] > 0
    assert historical["until"] > historical["since"]


async def test_legacy_aggregate_totals_get_cutoff_when_resaved(
    hass: HomeAssistant,
) -> None:
    """Resaving legacy totals records their first explicit through-now cutoff."""
    since = datetime(2020, 1, 1).timestamp()
    entry = make_entry(
        (
            "pv",
            {
                "historical_enabled": True,
                "historical_data": {
                    "since": since,
                    "solar_kwh": 10000,
                    "export_kwh": 4000,
                    "electricity_price": 0.30,
                    "feed_in_price": 0.08,
                },
            },
        )
    )
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "pv", "historical")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "historical_enabled": True,
            "since": "2020-01-01",
            "solar_kwh": 10000,
            "export_kwh": 4000,
            "electricity_price": 0.30,
            "feed_in_price": 0.08,
        },
    )
    assert result["reason"] == "recomputing"
    historical = _data(entry, "pv")["historical_data"]
    assert historical["until"] > historical["since"]


def test_historical_totals_reject_zero_fuel_price() -> None:
    """A zero former-fuel price is not a valid historical comparison."""
    assert (
        historical_data_from_input(
            "wallbox",
            "",
            {
                "since": "2020-01-01",
                "electricity_kwh": 1000,
                "ev_consumption": 20,
                "combustion_consumption": 7,
                "electricity_price": 0.30,
                "fuel_price": 0,
            },
        )
        is None
    )


async def test_historical_future_date_is_rejected(hass: HomeAssistant) -> None:
    """Historical totals cannot start in the future."""
    entry = make_entry(("pv", {}))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "pv", "historical")
    tomorrow = (datetime.now().date() + timedelta(days=1)).isoformat()
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "historical_enabled": True,
            "since": tomorrow,
            "solar_kwh": 10000,
            "export_kwh": 4000,
            "electricity_price": 0.30,
            "feed_in_price": 0.08,
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "historical_future_date"}


async def test_historical_energy_totals_can_be_enabled_and_disabled(
    hass: HomeAssistant,
) -> None:
    """Category-specific energy totals are stored and preserved when disabled."""
    entry = make_entry(("pv", {}))
    await setup_entry(hass, entry)

    result = await _reconfigure(hass, entry, "pv", "historical")
    assert result["step_id"] == "historical"
    assert set(_fields(result)) == {
        "historical_enabled",
        "since",
        "solar_kwh",
        "export_kwh",
        "electricity_price",
        "feed_in_price",
    }
    invalid = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"historical_enabled": True}
    )
    assert invalid["type"] is FlowResultType.FORM
    assert invalid["errors"] == {"base": "historical_values_required"}
    result = await hass.config_entries.subentries.async_configure(
        invalid["flow_id"],
        {
            "historical_enabled": True,
            "since": "2020-01-01",
            "solar_kwh": 10000,
            "export_kwh": 4000,
            "electricity_price": 0.30,
            "feed_in_price": 0.08,
        },
    )
    assert result["reason"] == "recomputing"
    data = _data(entry, "pv")
    assert data["historical_enabled"] is True
    assert data["historical_data"]["solar_kwh"] == 10000
    assert data["historical_data"]["export_kwh"] == 4000
    assert data["historical_data"]["since"] > 0
    cutoff = data["historical_data"]["until"]

    # Reopening and saving unchanged values must not move the cutoff forward:
    # that would claim the same totals cover new recorder data.
    result = await _reconfigure(hass, entry, "pv", "historical")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "historical_enabled": True,
            "since": "2020-01-01",
            "solar_kwh": 10000,
            "export_kwh": 4000,
            "electricity_price": 0.30,
            "feed_in_price": 0.08,
        },
    )
    assert _data(entry, "pv")["historical_data"]["until"] == cutoff

    result = await _reconfigure(hass, entry, "pv", "historical")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"historical_enabled": False}
    )
    assert result["reason"] == "recomputing"
    data = _data(entry, "pv")
    assert data["historical_enabled"] is False
    assert data["historical_data"]["solar_kwh"] == 10000


async def test_historical_heat_pump_requires_heat_or_scop(
    hass: HomeAssistant,
) -> None:
    """Historical heat can be measured or transparently estimated from COP."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "heat_pump", "historical")
    invalid = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "historical_enabled": True,
            "since": "2020-01-01",
            "electricity_kwh": 3000,
            "electricity_price": 0.30,
            "fuel_price": 0.10,
        },
    )
    assert invalid["type"] is FlowResultType.FORM
    assert invalid["errors"] == {"base": "historical_values_required"}
    result = await hass.config_entries.subentries.async_configure(
        invalid["flow_id"],
        {
            "historical_enabled": True,
            "since": "2020-01-01",
            "electricity_kwh": 3000,
            "scop": 4.0,
            "electricity_price": 0.30,
            "fuel_price": 0.10,
        },
    )
    assert result["reason"] == "recomputing"
    assert _data(entry, "heat_pump")["historical_data"]["scop"] == 4.0


async def test_historical_wallbox_requires_comparison_inputs(
    hass: HomeAssistant,
) -> None:
    """Historical EV charging needs energy, consumption and fuel comparison."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "wallbox", "historical")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "historical_enabled": True,
            "since": "2020-01-01",
            "electricity_kwh": 5000,
            "ev_consumption": 20,
            "combustion_consumption": 7,
            "electricity_price": 0.30,
            "fuel_price": 1.80,
        },
    )
    assert result["reason"] == "recomputing"
    assert _data(entry, "wallbox")["historical_data"]["electricity_kwh"] == 5000


async def test_reconfigure_values_from_now_on(hass: HomeAssistant) -> None:
    """Values from now on are pre-filled and replace the current values."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "heat_pump", "now")
    assert result["step_id"] == "now_gas"
    assert _suggested(result)["gas_price"] == 0.10
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"gas_price": 0, "scop": 4.0}
    )
    assert result["errors"] == {"gas_price": "value_required"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"gas_price": 0.13, "scop": 4.0, "gas_price_entity": "sensor.gas"},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "values_from"
    assert result["description_placeholders"]["time"]  # pyright: ignore[reportOptionalSubscript]
    data = _data(entry, "heat_pump")
    assert data["current"] == {"price": 0.13, "scop": 4.0, "price_entity": "sensor.gas"}
    assert data["before"] == HEAT_PUMP_DATA["before"]


async def test_reconfigure_now_accepts_scop_entity_without_manual_scop() -> None:
    """A live COP sensor can replace the manual COP for current values."""
    errors = validate_values(
        CATEGORY_HEAT_PUMP,
        HEATING_GAS,
        {
            "gas_price_entity": "sensor.gas_price",
            "scop_entity": "sensor.heat_pump_scop",
        },
        allow_entity_price=True,
        allow_entity_scop=True,
    )
    assert errors == {}


def test_reconfigure_now_rejects_empty_manual_scop_without_entity() -> None:
    """An explicitly empty COP needs a live sensor."""
    errors = validate_values(
        CATEGORY_HEAT_PUMP,
        HEATING_GAS,
        {"gas_price_entity": "sensor.gas_price", "scop": None},
        allow_entity_price=True,
        allow_entity_scop=True,
    )
    assert errors[VALUE_SCOP] == "value_required"


def test_reconfigure_wallbox_requires_each_manual_or_entity_consumption() -> None:
    """Each car consumption average needs either a number or a sensor."""
    errors = validate_values(
        CATEGORY_WALLBOX,
        COMPARISON_COMBUSTION,
        {
            "fuel_price_entity": "sensor.fuel_price",
            "ev_consumption_entity": "sensor.ev_consumption",
        },
        allow_entity_price=True,
        allow_entity_values=True,
    )
    assert errors["combustion_consumption"] == "value_required"


def test_reconfigure_now_requires_manual_or_entity_scop() -> None:
    """Current COP cannot be left blank without a selected entity."""
    errors = validate_values(
        CATEGORY_HEAT_PUMP,
        HEATING_GAS,
        {"gas_price": 0.12},
        allow_entity_price=True,
        allow_entity_scop=True,
    )
    assert errors[VALUE_SCOP] == "value_required"


async def test_reconfigure_now_accepts_scop_entity_without_manual_value(
    hass: HomeAssistant,
) -> None:
    """A COP sensor replaces the manual value in the current period."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "heat_pump", "now")
    assert "scop_entity" in _fields(result)
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "gas_price_entity": "sensor.gas",
            "scop_entity": "sensor.heat_pump_scop",
        },
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "values_from"
    assert _data(entry, "heat_pump")["current"] == {
        "price_entity": "sensor.gas",
        "scop_entity": "sensor.heat_pump_scop",
    }


async def test_reconfigure_wallbox_accepts_consumption_entities(
    hass: HomeAssistant,
) -> None:
    """Live consumption sensors can replace both manual car averages."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "wallbox", "now")
    assert "ev_consumption_entity" in _fields(result)
    assert "combustion_consumption_entity" in _fields(result)
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "fuel_price_entity": "sensor.fuel_price",
            "ev_consumption_entity": "sensor.ev_consumption",
            "combustion_consumption_entity": "sensor.combustion_consumption",
        },
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "values_from"
    assert _data(entry, "wallbox")["current"] == {
        "price_entity": "sensor.fuel_price",
        "ev_consumption_entity": "sensor.ev_consumption",
        "combustion_consumption_entity": "sensor.combustion_consumption",
    }


async def test_reconfigure_now_accepts_price_entity_without_manual_price(
    hass: HomeAssistant,
) -> None:
    """A price entity replaces the manual price for values from now on."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "heat_pump", "now")
    assert "gas_price" in _fields(result)
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"gas_price_entity": "sensor.gas", "scop": 4.0},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "values_from"
    assert _data(entry, "heat_pump")["current"] == {
        "scop": 4.0,
        "price_entity": "sensor.gas",
    }
    assert _data(entry, "heat_pump")["before"] == HEAT_PUMP_DATA["before"]


async def test_reconfigure_now_keeps_cop_with_heat_meters(hass: HomeAssistant) -> None:
    """With heat meters the COP is not asked from now on, and kept."""
    entry = make_entry(
        ("heat_pump", {**HEAT_PUMP_DATA, "heat_meters": ["sensor.heat"]})
    )
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "heat_pump", "now")
    assert "scop" not in _fields(result)
    await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"gas_price": 0.12}
    )
    assert _data(entry, "heat_pump")["current"] == {"price": 0.12, "scop": 4.0}


async def test_reconfigure_averages_before(hass: HomeAssistant) -> None:
    """The averages before the setup can be corrected on their own."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "wallbox", "before")
    assert result["step_id"] == "before"
    assert "fuel_price_entity" not in _fields(result)
    assert set(result["description_placeholders"]) == {"since", "until"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**WALLBOX_VALUES, "fuel_price": 1.69}
    )
    assert result["reason"] == "recomputing"
    data = _data(entry, "wallbox")
    assert data["before"]["price"] == 1.69
    assert data["current"] == WALLBOX_DATA["current"]


async def test_reconfigure_meters(hass: HomeAssistant) -> None:
    """Other meters are saved; a new former heating asks for the values again."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "heat_pump", "meters")
    assert result["step_id"] == "meters"
    assert _suggested(result)["meters"] == ["sensor.heat_pump"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"meters": ["sensor.heat_pump", "sensor.washer"], "heating": "gas"},
    )
    assert result["reason"] == "recomputing"
    data = _data(entry, "heat_pump")
    assert data["meters"] == ["sensor.heat_pump", "sensor.washer"]
    assert "investment" not in data

    result = await _reconfigure(hass, entry, "heat_pump", "meters")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"meters": ["sensor.heat_pump"], "heating": "oil"}
    )
    assert result["step_id"] == "heat_pump_values_oil_scop"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"oil_price": 1.05, "scop": 3.6}
    )
    assert result["reason"] == "recomputing"
    data = _data(entry, "heat_pump")
    assert data["heating"] == "oil"
    assert data["before"] == {"price": 1.05, "scop": 3.6}


async def test_reconfigure_meters_needing_cop(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Meters that now need a COP the category does not have ask for it."""
    import_hourly(hass, "sensor.heat_pump", data_start, [0.0, 1.0, 1.0, 1.0])
    import_hourly(hass, "sensor.heat", data_start, [0.0, 4.0, 4.0, 4.0])
    await async_wait_recording_done(hass)
    values = {"price": 0.1}
    entry = make_entry(
        (
            "heat_pump",
            {
                **HEAT_PUMP_DATA,
                "heat_meters": ["sensor.heat"],
                "before": values,
                "current": values,
            },
        )
    )
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "heat_pump", "meters")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"meters": ["sensor.heat_pump"], "heating": "gas"}
    )
    assert result["step_id"] == "heat_pump_values_gas_scop"


async def test_reconfigure_pv_and_recompute(hass: HomeAssistant) -> None:
    """The PV plant changes its purchase cost; every category can be recomputed."""
    entry = make_entry(("pv", {"investment": 10000, "setup_at": 0}))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "pv", "investment")
    assert _suggested(result)["investment"] == 10000
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert result["reason"] == "investment_saved"
    assert "investment" not in _data(entry, "pv")

    result = await _reconfigure(hass, entry, "pv", "recompute")
    assert result["step_id"] == "recompute"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert result["reason"] == "recomputing"
    assert _data(entry, "pv")["recompute"] > 0


async def test_reconfigure_interface_error(hass: HomeAssistant) -> None:
    """A changed energy interface ends reconfiguring."""
    entry = make_entry(("pv", {}))
    await setup_entry(hass, entry)
    subentry = next(iter(entry.subentries.values()))
    with patch(
        "custom_components.electricity_lens.config_flow.async_get_energy_setup",
        side_effect=EnergyInterfaceError("moved"),
    ):
        result = await hass.config_entries.subentries.async_init(
            (entry.entry_id, "pv"),
            context={"source": SOURCE_RECONFIGURE, "subentry_id": subentry.subentry_id},
        )
    assert result["reason"] == "energy_interface"


async def test_options_household(hass: HomeAssistant) -> None:
    """A new standing charge applies from the next hour."""
    entry = make_entry()
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={"standing_charge": 12})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["household", "recompute"]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "household"}
    )
    assert _fields(result) == ["standing_charge"]
    assert _suggested(result)["standing_charge"] == 12
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"standing_charge": 14}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "household_saved"
    assert result["description_placeholders"]["time"]  # pyright: ignore[reportOptionalSubscript]
    assert entry.options == {"standing_charge": 14}


async def test_options_recompute(hass: HomeAssistant) -> None:
    """Recomputing keeps the household's values."""
    entry = make_entry()
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={"standing_charge": 14})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "recompute"}
    )
    assert result["step_id"] == "recompute"
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert result["reason"] == "recomputing"
    assert entry.options["standing_charge"] == 14
    assert entry.options["recompute"] > 0


def test_values_form_input_uses_the_categorys_price_fields() -> None:
    """Stored prices are pre-filled under the names of the category's form."""
    form = values_form_input(
        "heat_pump", "gas", {"price": 0.1, "price_entity": "sensor.gas", "scop": 4.0}
    )
    assert form == {"gas_price": 0.1, "gas_price_entity": "sensor.gas", "scop": 4.0}
    assert values_form_input("heat_pump", "none", {"scop": 4.0}) == {"scop": 4.0}


async def test_scop_needed_without_heat_data(hass: HomeAssistant) -> None:
    """Heat meters without data leave the heat to be estimated."""
    with patch(
        "custom_components.electricity_lens.config_flow.async_first_hour",
        return_value=None,
    ):
        needed = await async_scop_needed(hass, ["sensor.heat_pump"], ["sensor.heat"])
    assert needed == (True, None)


async def test_add_pv_without_feed_in(hass: HomeAssistant) -> None:
    """The PV plant is added in its own step while the feed-in is not measured."""
    grid = {**PREFS["energy_sources"][0], "stat_energy_to": None}
    await set_energy_prefs(hass, {"energy_sources": [grid, PREFS["energy_sources"][1]]})
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "pv"), context={"source": SOURCE_USER}
    )
    assert result["step_id"] == "pv_no_export"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"investment": 12000}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.parametrize(
    ("language", "expected"),
    [("de", "05.03.2026"), ("de-CH", "05.03.2026"), ("en", "2026-03-05")],
)
async def test_dates_follow_the_system_language(
    hass: HomeAssistant, language: str, expected: str
) -> None:
    """A date in a form's text is written as the language writes it."""
    hass.config.language = language
    timestamp = datetime(2026, 3, 5, 12, tzinfo=UTC).timestamp()
    assert format_date(hass, timestamp) == expected
