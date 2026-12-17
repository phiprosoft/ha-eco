"""Tests for setup, the computed savings, and the sensors."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.components.recorder import get_instance  # pyright: ignore[reportPrivateImportUsage]
from homeassistant.components.recorder.statistics import (
    get_metadata,
)
from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntryState, ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.entity_registry import RegistryEntryDisabler
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.electricity_lens import coordinator as coordinator_module
from custom_components.electricity_lens.calculation import HOUR, LEVEL_CHEAP
from custom_components.electricity_lens.const import (
    CONF_SYSTEM_ID,
    DOMAIN,
    SIGNAL_ENERGY_PREFS_UPDATED,
    VALUE_EV_CONSUMPTION,
    VALUE_SCOP_ENTITY,
)
from custom_components.electricity_lens.coordinator import (
    ElectricityLensCoordinator,
    value_with_entity,
)
from custom_components.electricity_lens.models import CategoryConfig, CategoryState
from custom_components.electricity_lens.sensor import AnalyticsSensor, _analytics_cache
from custom_components.electricity_lens.sources import EnergyInterfaceError

from .conftest import (
    GRID_PRICE,
    HEAT_PUMP_DATA,
    HEAT_PUMP_PER_HOUR,
    HOURS,
    PREFS,
    PV_DATA,
    PV_PER_HOUR,
    WALLBOX_DATA,
    WALLBOX_PER_HOUR,
    import_hourly,
    import_hourly_mean,
    make_entry,
    set_energy_prefs,
    setup_entry,
    statistic_sums,
)

COUNTED = HOURS - 1
# The heat pump uses 0.5 kWh per hour in the test data.
HP_KWH = 0.5


def _heat_pump(**changes: Any) -> tuple[str, dict[str, Any]]:
    return ("heat_pump", {**HEAT_PUMP_DATA, **changes})


def _hp_hour(
    heat: float, gas_price: float, electricity_price: float = GRID_PRICE
) -> float:
    return heat / 0.92 * gas_price - HP_KWH * electricity_price


def _subentry(entry: MockConfigEntry, category: str) -> Any:
    return next(s for s in entry.subentries.values() if s.subentry_type == category)


def _entry_with_two_heat_pumps(system_id: str) -> MockConfigEntry:
    """Return an entry with one legacy and one independently named heat pump."""
    return MockConfigEntry(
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


async def _update(
    hass: HomeAssistant, entry: MockConfigEntry, category: str, **data: Any
) -> None:
    subentry = _subentry(entry, category)
    hass.config_entries.async_update_subentry(
        entry, subentry, data={**subentry.data, **data}
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    await hass.async_block_till_done(wait_background_tasks=True)


def _state(hass: HomeAssistant, entity_id: str) -> Any:
    state = hass.states.get(entity_id)
    assert state is not None, entity_id
    return state


@pytest.mark.usefixtures("energy")
async def test_savings(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    """Each category's saving follows from the energy dashboard's statistics."""
    await setup_entry(hass, config_entry)
    assert config_entry.state is ConfigEntryState.LOADED

    pv = _state(hass, "sensor.solar_saving")
    assert float(pv.state) == pytest.approx(COUNTED * PV_PER_HOUR)
    assert pv.attributes["unit_of_measurement"] == "EUR"
    assert pv.attributes["category"] == "pv"
    assert pv.attributes["calculating"] is False
    assert pv.attributes["investment"] == 10000
    assert pv.attributes["balance"] == pytest.approx(COUNTED * PV_PER_HOUR - 10000)
    assert "price" not in pv.attributes
    heat_pump = _state(hass, "sensor.heat_pump_saving")
    assert float(heat_pump.state) == pytest.approx(COUNTED * HEAT_PUMP_PER_HOUR)
    assert heat_pump.attributes["price"] == 0.10
    assert heat_pump.attributes["heating"] == "gas"
    assert heat_pump.attributes["heat_estimated"] is True
    assert heat_pump.attributes["measured_heat_kwh"] == pytest.approx(0.0)
    assert heat_pump.attributes["estimated_heat_kwh"] == pytest.approx(COUNTED * 2.0)
    assert float(_state(hass, "sensor.electric_car_saving").state) == pytest.approx(
        COUNTED * WALLBOX_PER_HOUR
    )
    assert float(_state(hass, "sensor.solar_paid_back").state) == pytest.approx(
        COUNTED * PV_PER_HOUR / 10000 * 100
    )
    # No investment, no payback; and no yearly figure after two days.
    assert _state(hass, "sensor.electric_car_paid_back").state == "unknown"
    paid_back = _state(hass, "sensor.solar_paid_back")
    assert paid_back.attributes["investment"] == 10000
    assert paid_back.attributes["years_left"] is None
    annual_return = _state(hass, "sensor.solar_return_per_year")
    assert annual_return.state == "unknown"
    assert annual_return.attributes["surplus"] is None
    assert _state(hass, "sensor.solar_saving_per_year").state == "unknown"
    projected_sensor = next(
        (
            entity
            for entity in er.async_entries_for_config_entry(
                er.async_get(hass), config_entry.entry_id
            )
            if entity.unique_id.endswith("_projected_saving_per_year")
        ),
        None,
    )
    assert projected_sensor is not None
    assert _state(hass, projected_sensor.entity_id).state == "unknown"

    total = COUNTED * (PV_PER_HOUR + HEAT_PUMP_PER_HOUR + WALLBOX_PER_HOUR)
    assert float(
        _state(hass, "sensor.electricity_lens_balance").state
    ) == pytest.approx(total - 19000)
    balance = _state(hass, "sensor.electricity_lens_balance")
    assert balance.attributes["saved"] == pytest.approx(total)
    assert balance.attributes["invested"] == 19000
    assert balance.attributes["per_year"] is None
    assert balance.attributes["projected_per_year"] is None
    assert balance.attributes["payback"] == pytest.approx(total / 19000 * 100)
    assert balance.attributes["years_left"] is None


@pytest.mark.usefixtures("energy")
async def test_devices(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    """Each category is a device of its subentry."""
    await setup_entry(hass, config_entry)
    devices = dr.async_entries_for_config_entry(
        dr.async_get(hass), config_entry.entry_id
    )
    assert len(devices) == 7
    entity = er.async_get(hass).async_get("sensor.heat_pump_saving")
    assert entity is not None
    assert entity.config_subentry_id in config_entry.subentries


@pytest.mark.usefixtures("energy")
async def test_history_is_written(
    hass: HomeAssistant, config_entry: MockConfigEntry, data_start: datetime
) -> None:
    """The computed past becomes a statistic of the integration's own."""
    await setup_entry(hass, config_entry)
    sums = await statistic_sums(hass, "electricity_lens:pv_saving", data_start)
    assert sums[-1] == pytest.approx(COUNTED * PV_PER_HOUR)
    assert sums[0] == pytest.approx(PV_PER_HOUR)

    pv = _state(hass, "sensor.solar_saving")
    assert pv.attributes["statistic_id"] == "electricity_lens:pv_saving"
    assert "state_class" not in pv.attributes
    # The sensor keeps no statistics of its own.
    assert await statistic_sums(hass, "sensor.solar_saving", data_start) == []


@pytest.mark.usefixtures("energy")
async def test_heat_distance_and_alternative_costs(
    hass: HomeAssistant, config_entry: MockConfigEntry, data_start: datetime
) -> None:
    """Heat pump and car keep heat, distance, and what the alternative cost."""
    await setup_entry(hass, config_entry)
    heat = HP_KWH * 4.0
    assert (await statistic_sums(hass, "electricity_lens:heat_pump_heat", data_start))[
        -1
    ] == pytest.approx(COUNTED * heat)
    assert (
        await statistic_sums(
            hass, "electricity_lens:heat_pump_alternative_cost", data_start
        )
    )[-1] == pytest.approx(COUNTED * heat / 0.92 * 0.10)
    distance = 1.0 / 20 * 100
    assert (
        await statistic_sums(hass, "electricity_lens:wallbox_distance", data_start)
    )[-1] == pytest.approx(COUNTED * distance)
    assert (
        await statistic_sums(
            hass, "electricity_lens:wallbox_alternative_cost", data_start
        )
    )[-1] == pytest.approx(COUNTED * distance * 7 / 100 * 1.80)
    # The PV plant keeps only its saving.
    assert await statistic_sums(hass, "electricity_lens:pv_heat", data_start) == []


@pytest.mark.usefixtures("energy")
async def test_heat_pump_without_former_heating(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Without a former heating the heat pump keeps its heat, but saves nothing.

    It has no saving sensors and stays out of the balance.
    """
    # Arrange: a saving sensor left from when it had a former heating.
    values = {"scop": 4.0}
    entry = make_entry(
        ("pv", PV_DATA),
        (
            "heat_pump",
            {
                **HEAT_PUMP_DATA,
                "heating": "none",
                "investment": None,
                "before": values,
                "current": values,
            },
        ),
    )
    entry.add_to_hass(hass)
    heat_pump = next(
        subentry_id
        for subentry_id, subentry in entry.subentries.items()
        if subentry.subentry_type == "heat_pump"
    )
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{heat_pump}_saving",
        config_entry=entry,
        config_subentry_id=heat_pump,
    )

    # Act
    await setup_entry(hass, entry)

    # Assert
    heat = await statistic_sums(hass, "electricity_lens:heat_pump_heat", data_start)
    assert heat[-1] == pytest.approx(COUNTED * HP_KWH * 4.0)
    for figure in ("saving", "alternative_cost", "solar_saving"):
        assert (
            await statistic_sums(
                hass, f"electricity_lens:heat_pump_{figure}", data_start
            )
            == []
        )
    assert not registry.async_get_entity_id("sensor", DOMAIN, f"{heat_pump}_saving")
    balance = _state(hass, "sensor.electricity_lens_balance")
    assert float(balance.state) == pytest.approx(COUNTED * PV_PER_HOUR - 10000)
    assert balance.attributes["invested"] == 10000


@pytest.mark.usefixtures("energy")
async def test_car_without_comparison(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """A car compared with nothing has no distance, saving, or saving sensors."""
    entry = make_entry(
        ("pv", PV_DATA),
        (
            "wallbox",
            {**WALLBOX_DATA, "comparison": "none", "before": {}, "current": {}},
        ),
    )
    await setup_entry(hass, entry)
    for figure in ("saving", "distance", "alternative_cost", "solar_saving"):
        assert (
            await statistic_sums(hass, f"electricity_lens:wallbox_{figure}", data_start)
            == []
        )
    assert hass.states.get("sensor.electric_car_saving") is None
    balance = _state(hass, "sensor.electricity_lens_balance")
    assert float(balance.state) == pytest.approx(COUNTED * PV_PER_HOUR - 10000)


def test_scop_entity_is_loaded_as_a_category_source() -> None:
    """The configured COP entity is part of the generic entity source set."""
    config = CategoryConfig.from_data(
        "heat_pump",
        {"current": {"scop_entity": "sensor.heat_pump_scop"}},
    )
    assert config.entity_sources == {"scop_entity": "sensor.heat_pump_scop"}


def test_category_config_keeps_entity_sources_separate_from_numbers() -> None:
    """All configured entity selectors are exposed independently of numeric values."""
    config = CategoryConfig.from_data(
        "heat_pump",
        {
            **HEAT_PUMP_DATA,
            "current": {
                "price": 0.12,
                "scop": 4.0,
                "price_entity": "sensor.gas_price",
                "scop_entity": "sensor.heat_pump_scop",
            },
        },
    )
    assert config.current == {"price": 0.12, "scop": 4.0}
    assert config.entity_sources == {
        "price_entity": "sensor.gas_price",
        "scop_entity": "sensor.heat_pump_scop",
    }
    assert config.price_entity == "sensor.gas_price"


def test_category_state_persists_entity_timelines() -> None:
    """Entity source timelines share the existing backwards-compatible storage."""
    state = CategoryState()
    state.entity_timeline("scop_entity").set("sensor.scop", 100.0)
    restored = CategoryState.from_dict(state.as_dict())
    assert restored.entity_timeline("scop_entity").value_at(100.0) == "sensor.scop"


def test_historical_baseline_is_opt_in_and_preserved() -> None:
    """Old entries default off; opting out does not erase entered baseline data."""
    data = dict(PV_DATA)
    config = CategoryConfig.from_data("pv", data)
    assert config.historical_enabled is False
    assert config.historical_data == {}

    configured = CategoryConfig.from_data(
        "pv",
        {
            **data,
            "historical_enabled": True,
            "historical_data": {"production_kwh": 12500.0, "since": "2020-01-01"},
        },
    )
    assert configured.historical_enabled is True
    assert configured.historical_saving == 0.0
    assert configured.historical_since is None
    numeric = CategoryConfig.from_data(
        "pv",
        {
            **data,
            "historical_enabled": True,
            "historical_data": {"saving": 500.0, "since": 1_700_000_000.0},
        },
    )
    assert numeric.historical_saving == 500.0
    assert numeric.historical_since == 1_700_000_000.0
    assert configured.historical_data == {
        "production_kwh": 12500.0,
        "since": "2020-01-01",
    }

    disabled = CategoryConfig.from_data(
        "pv",
        {
            **data,
            "historical_enabled": False,
            "historical_data": {"production_kwh": 12500.0, "since": "2020-01-01"},
        },
    )
    assert disabled.historical_enabled is False
    assert disabled.historical_data == configured.historical_data
    assert disabled.fingerprint == config.fingerprint
    assert configured.fingerprint != config.fingerprint
    assert (
        CategoryConfig.from_data(
            "pv",
            {
                **data,
                "historical_enabled": True,
                "historical_data": {
                    "production_kwh": 13000.0,
                    "since": "2020-01-01",
                },
            },
        ).fingerprint
        != configured.fingerprint
    )


def test_category_config_calculates_historical_energy_totals() -> None:
    """Category settings expose calculated historical saving and provenance."""
    pv = CategoryConfig.from_data(
        "pv",
        {
            **PV_DATA,
            "historical_enabled": True,
            "historical_data": {
                "since": 1_700_000_000.0,
                "solar_kwh": 10000,
                "export_kwh": 4000,
                "electricity_price": 0.30,
                "feed_in_price": 0.08,
                "battery_charge_kwh": 1000,
                "battery_discharge_kwh": 800,
            },
        },
    )
    assert pv.historical_saving == pytest.approx(2060)
    assert pv.historical_battery_saving == pytest.approx(160)
    assert pv.historical_battery_since == 1_700_000_000.0
    assert pv.historical_estimated is True

    heat_pump = CategoryConfig.from_data(
        "heat_pump",
        {
            **HEAT_PUMP_DATA,
            "historical_enabled": True,
            "historical_data": {
                "since": 1_700_000_000.0,
                "electricity_kwh": 3000,
                "scop": 4,
                "electricity_price": 0.30,
                "fuel_price": 0.10,
            },
        },
    )
    assert heat_pump.historical_saving == pytest.approx(12000 / 0.92 * 0.10 - 900)
    assert heat_pump.historical_estimated is True


def test_comparison_keeps_the_past_of_cars_compared_as_before() -> None:
    """A car compared with a combustion car keeps its fingerprint."""
    data = dict(WALLBOX_DATA)
    before = CategoryConfig.from_data("wallbox", data).fingerprint
    assert (
        CategoryConfig.from_data(
            "wallbox", {**data, "comparison": "combustion"}
        ).fingerprint
        == before
    )
    assert (
        CategoryConfig.from_data("wallbox", {**data, "comparison": "none"}).fingerprint
        != before
    )


@pytest.mark.usefixtures("energy")
async def test_historical_savings_are_lifetime_only(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """An aggregate baseline affects lifetime results, not hourly statistics."""
    historical_since = (data_start - timedelta(days=365)).timestamp()
    entry = make_entry(
        (
            "pv",
            {
                **PV_DATA,
                "historical_enabled": True,
                "historical_data": {"saving": 500.0, "since": historical_since},
            },
        )
    )
    await setup_entry(hass, entry)

    saving = _state(hass, "sensor.solar_saving")
    expected_history = COUNTED * PV_PER_HOUR
    assert float(saving.state) == pytest.approx(expected_history + 500.0)
    assert saving.attributes["historical_saving"] == 500.0
    assert saving.attributes["historical_since"] is not None
    # The recorder statistic remains the measured HA history only.
    sums = await statistic_sums(hass, "electricity_lens:pv_saving", data_start)
    assert sums[-1] == pytest.approx(expected_history)


@pytest.mark.usefixtures("energy")
async def test_historical_pv_energy_totals_are_lifetime_only(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """PV energy totals add a calculated baseline without synthetic statistics."""
    historical_since = (data_start - timedelta(days=365)).timestamp()
    entry = make_entry(
        (
            "pv",
            {
                **PV_DATA,
                "historical_enabled": True,
                "historical_data": {
                    "since": historical_since,
                    "until": datetime.now().timestamp(),
                    "solar_kwh": 10000,
                    "export_kwh": 4000,
                    "electricity_price": 0.30,
                    "feed_in_price": 0.08,
                },
            },
        )
    )
    await setup_entry(hass, entry)

    saving = _state(hass, "sensor.solar_saving")
    historical = 6000 * 0.30 + 4000 * 0.08
    assert float(saving.state) == pytest.approx(historical)
    assert saving.attributes["historical_saving"] == pytest.approx(historical)
    assert (
        saving.attributes["historical_method"]
        == "aggregate_energy_estimate_through_now"
    )
    assert saving.attributes["historical_estimated"] is False
    # The aggregate replaces recorder data through its saved cutoff.
    assert await statistic_sums(hass, "electricity_lens:pv_saving", data_start) == []


@pytest.mark.usefixtures("energy")
async def test_new_hours_continue_the_history(
    hass: HomeAssistant, config_entry: MockConfigEntry, data_start: datetime
) -> None:
    """Each update adds the hours it computed to the statistic."""
    await setup_entry(hass, config_entry)
    more = data_start + timedelta(hours=HOURS)
    for statistic_id, per_hour in {
        "sensor.grid_import": 1.0,
        "sensor.grid_export": 0.5,
        "sensor.solar": 2.0,
    }.items():
        import_hourly(
            hass, statistic_id, more, [0.0, per_hour], start_sum=HOURS * per_hour
        )
    await async_wait_recording_done(hass)
    await config_entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)

    sums = await statistic_sums(hass, "electricity_lens:pv_saving", data_start)
    assert sums[-1] == pytest.approx((COUNTED + 2) * PV_PER_HOUR)
    assert float(_state(hass, "sensor.solar_saving").state) == pytest.approx(
        (COUNTED + 2) * PV_PER_HOUR
    )


@pytest.mark.usefixtures("energy")
async def test_removed_category_loses_its_statistics(
    hass: HomeAssistant, config_entry: MockConfigEntry, data_start: datetime
) -> None:
    """Removing a category removes its saving statistic; removing all, all."""
    await setup_entry(hass, config_entry)
    assert await statistic_sums(hass, "electricity_lens:wallbox_saving", data_start)
    hass.config_entries.async_remove_subentry(
        config_entry, _subentry(config_entry, "wallbox").subentry_id
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)
    assert (
        await statistic_sums(hass, "electricity_lens:wallbox_saving", data_start) == []
    )
    assert await statistic_sums(hass, "electricity_lens:pv_saving", data_start)

    await hass.config_entries.async_remove(config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)
    assert await statistic_sums(hass, "electricity_lens:pv_saving", data_start) == []


@pytest.mark.usefixtures("energy")
async def test_multiple_wallboxes_keep_independent_saving_statistics(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Two wallboxes compute their own sums and keep the first ID unchanged."""
    system_id = "a1b2c3d4"
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="HA Eco",
        data={},
        version=1,
        minor_version=4,
        subentries_data=[
            ConfigSubentryData(
                subentry_type="wallbox",
                title="Electric car",
                data=WALLBOX_DATA,
                unique_id="wallbox",
            ),
            ConfigSubentryData(
                subentry_type="wallbox",
                title="Electric car · Car 2",
                data={
                    **WALLBOX_DATA,
                    "meters": ["sensor.washer"],
                    CONF_SYSTEM_ID: system_id,
                },
                unique_id=f"wallbox_{system_id}",
            ),
        ],
    )

    await setup_entry(hass, entry)

    legacy = "electricity_lens:wallbox_saving"
    extra = f"electricity_lens:wallbox_{system_id}_saving"
    legacy_sums = await statistic_sums(hass, legacy, data_start)
    extra_sums = await statistic_sums(hass, extra, data_start)
    assert legacy_sums[-1] == pytest.approx(COUNTED * WALLBOX_PER_HOUR)
    assert extra_sums[-1] == pytest.approx(COUNTED * WALLBOX_PER_HOUR * 0.2)

    extra_subentry = next(
        subentry
        for subentry in entry.subentries.values()
        if subentry.data.get(CONF_SYSTEM_ID) == system_id
    )
    hass.config_entries.async_remove_subentry(entry, extra_subentry.subentry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)

    assert await statistic_sums(hass, legacy, data_start)
    assert await statistic_sums(hass, extra, data_start) == []


@pytest.mark.usefixtures("energy")
async def test_removing_extra_system_preserves_legacy_statistics(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Removing a second system clears only its scoped statistics."""
    system_id = "a1b2c3d4"
    entry = _entry_with_two_heat_pumps(system_id)
    await setup_entry(hass, entry)
    legacy = "electricity_lens:heat_pump_saving"
    extra = f"electricity_lens:heat_pump_{system_id}_saving"
    legacy_sums = await statistic_sums(hass, legacy, data_start)
    extra_sums = await statistic_sums(hass, extra, data_start)
    assert legacy_sums
    assert extra_sums
    assert extra_sums[-1] == pytest.approx(legacy_sums[-1] * 2)

    extra_subentry = next(
        subentry
        for subentry in entry.subentries.values()
        if subentry.data.get(CONF_SYSTEM_ID) == system_id
    )
    hass.config_entries.async_remove_subentry(entry, extra_subentry.subentry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)

    assert await statistic_sums(hass, legacy, data_start)
    assert await statistic_sums(hass, extra, data_start) == []


@pytest.mark.usefixtures("energy")
async def test_removing_legacy_system_keeps_extra_statistic_id(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """The remaining system keeps its stable ID when the legacy one is removed."""
    system_id = "a1b2c3d4"
    entry = _entry_with_two_heat_pumps(system_id)
    await setup_entry(hass, entry)
    legacy = "electricity_lens:heat_pump_saving"
    extra = f"electricity_lens:heat_pump_{system_id}_saving"
    assert await statistic_sums(hass, legacy, data_start)
    assert await statistic_sums(hass, extra, data_start)

    legacy_subentry = next(
        subentry
        for subentry in entry.subentries.values()
        if subentry.unique_id == "heat_pump"
    )
    hass.config_entries.async_remove_subentry(entry, legacy_subentry.subentry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)

    assert await statistic_sums(hass, legacy, data_start) == []
    assert await statistic_sums(hass, extra, data_start)


@pytest.mark.usefixtures("energy")
async def test_progress_survives_restart(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """A reload continues from the stored progress instead of computing again."""
    await setup_entry(hass, config_entry)
    with patch(
        "custom_components.electricity_lens.coordinator.async_hourly_changes"
    ) as changes:
        await hass.config_entries.async_reload(config_entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
    changes.assert_not_called()
    assert float(_state(hass, "sensor.solar_saving").state) == pytest.approx(
        COUNTED * PV_PER_HOUR
    )


@pytest.mark.usefixtures("energy")
async def test_update_computes_nothing_again(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """Progress from before categories followed the household stays as it is."""
    await setup_entry(hass, config_entry)
    coordinator = config_entry.runtime_data
    stored = await coordinator._store.async_load()
    assert stored is not None
    for category in stored["categories"].values():
        del category["household"]
    await coordinator._store.async_save(stored)

    with patch(
        "custom_components.electricity_lens.coordinator.async_hourly_changes"
    ) as changes:
        await hass.config_entries.async_reload(config_entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
    changes.assert_not_called()
    household = config_entry.runtime_data.household_state.fingerprint
    for state in config_entry.runtime_data.states.values():
        assert state.household == household


@pytest.mark.usefixtures("energy")
@pytest.mark.parametrize(
    ("version", "household_again"),
    [
        pytest.param("CATEGORY_CALCULATION_VERSION", False, id="category_rule"),
        pytest.param("HOUSEHOLD_CALCULATION_VERSION", True, id="household_rule"),
    ],
)
async def test_new_rule_computes_what_it_changes(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    version: str,
    household_again: bool,
) -> None:
    """A new category rule spares the household; a new household rule does not."""
    # Arrange: stored figures that only computing them again corrects.
    await setup_entry(hass, config_entry)
    coordinator = config_entry.runtime_data
    household = coordinator.household_state.fingerprint
    energy = coordinator.household_state.totals["household_energy"]
    stored = await coordinator._store.async_load()
    assert stored is not None
    stored["household"]["totals"]["household_energy"] += 100
    for category in stored["categories"].values():
        category["saving"] += 100
    await coordinator._store.async_save(stored)

    # Act
    with patch.object(
        coordinator_module, version, getattr(coordinator_module, version) + 1
    ):
        await hass.config_entries.async_reload(config_entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        await async_wait_recording_done(hass)

    # Assert: the categories are computed again, the household only for its rule.
    coordinator = config_entry.runtime_data
    assert (coordinator.household_state.fingerprint != household) is household_again
    assert coordinator.household_state.totals["household_energy"] == pytest.approx(
        energy if household_again else energy + 100
    )
    assert float(_state(hass, "sensor.solar_saving").state) == pytest.approx(
        COUNTED * PV_PER_HOUR
    )
    assert all(
        state.household == coordinator.household_state.fingerprint
        for state in coordinator.states.values()
    )


@pytest.mark.usefixtures("energy")
async def test_phases(hass: HomeAssistant, data_start: datetime) -> None:
    """Before the setup the averages count, after it the current values."""
    setup_at = (data_start + timedelta(hours=24)).timestamp()
    entry = make_entry(
        _heat_pump(
            setup_at=setup_at,
            before={"price": 0.10, "scop": 4.0},
            current={"price": 0.20, "scop": 4.0},
        )
    )
    await setup_entry(hass, entry)
    expected = 23 * _hp_hour(2.0, 0.10) + 24 * _hp_hour(2.0, 0.20)
    assert float(_state(hass, "sensor.heat_pump_saving").state) == pytest.approx(
        expected
    )

    # Changed averages compute the time before the setup again.
    await _update(hass, entry, "heat_pump", before={"price": 0.30, "scop": 4.0})
    expected = 23 * _hp_hour(2.0, 0.30) + 24 * _hp_hour(2.0, 0.20)
    assert float(_state(hass, "sensor.heat_pump_saving").state) == pytest.approx(
        expected
    )


@pytest.mark.usefixtures("energy")
async def test_new_value_applies_from_now_on(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """A changed current value keeps what was computed."""
    await setup_entry(hass, config_entry)
    before = float(_state(hass, "sensor.heat_pump_saving").state)
    await _update(hass, config_entry, "heat_pump", current={"price": 0.20, "scop": 3.0})
    assert float(_state(hass, "sensor.heat_pump_saving").state) == pytest.approx(before)
    subentry = _subentry(config_entry, "heat_pump")
    state = config_entry.runtime_data.states[subentry.subentry_id]
    assert [value for _, value in state.timeline("price").points] == [0.10, 0.20]
    assert [value for _, value in state.timeline("scop").points] == [4.0, 3.0]
    assert _state(hass, "sensor.heat_pump_saving").attributes["price"] == 0.10


@pytest.mark.usefixtures("energy")
async def test_recompute_keeps_values(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """Recompute computes the category again with the recorded values."""
    await setup_entry(hass, config_entry)
    subentry = _subentry(config_entry, "heat_pump")
    before = float(_state(hass, "sensor.heat_pump_saving").state)
    fingerprint = config_entry.runtime_data.states[subentry.subentry_id].fingerprint
    with patch(
        "custom_components.electricity_lens.coordinator.async_hourly_changes",
        wraps=coordinator_module.async_hourly_changes,
    ) as changes:
        await _update(hass, config_entry, "heat_pump", recompute=1.0)
    assert changes.called
    state = config_entry.runtime_data.states[subentry.subentry_id]
    assert state.fingerprint != fingerprint
    assert float(_state(hass, "sensor.heat_pump_saving").state) == pytest.approx(before)


@pytest.mark.usefixtures("energy")
async def test_oil_and_own_tariff(hass: HomeAssistant) -> None:
    """Oil is priced per litre; an own tariff replaces the grid price."""
    values = {"price": 1.0, "scop": 4.0, "tariff": 0.20}
    entry = make_entry(_heat_pump(heating="oil", before=values, current=values))
    await setup_entry(hass, entry)
    per_hour = 2.0 / 0.92 / 10 * 1.0 - HP_KWH * 0.20
    assert float(_state(hass, "sensor.heat_pump_saving").state) == pytest.approx(
        COUNTED * per_hour
    )
    assert _state(hass, "sensor.heat_pump_saving").attributes["heating"] == "oil"


@pytest.mark.usefixtures("energy")
async def test_heating_change_starts_values_over(hass: HomeAssistant) -> None:
    """Gas and oil prices are not comparable, so their timeline starts over."""
    entry = make_entry(_heat_pump())
    await setup_entry(hass, entry)
    values = {"price": 1.0, "scop": 4.0}
    await _update(
        hass, entry, "heat_pump", heating="oil", before=values, current=values
    )
    state = entry.runtime_data.states[_subentry(entry, "heat_pump").subentry_id]
    assert [value for _, value in state.timeline("price").points] == [1.0]


async def test_heat_measured_after_estimate(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Before the heat meter's data the COP estimates, afterwards heat is measured."""
    hass.config.currency = "EUR"
    assert await async_setup_component(hass, "energy", {})
    await set_energy_prefs(hass, PREFS)
    for statistic_id in ("sensor.grid_import", "sensor.heat_pump"):
        per_hour = 1.0 if statistic_id == "sensor.grid_import" else HP_KWH
        import_hourly(hass, statistic_id, data_start, [0.0] + [per_hour] * (HOURS - 1))
    import_hourly(
        hass, "sensor.heat", data_start + timedelta(hours=24), [0.0] + [2.2] * 23
    )
    await async_wait_recording_done(hass)
    values = {"price": 0.10, "scop": 3.0}
    entry = make_entry(
        _heat_pump(heat_meters=["sensor.heat"], before=values, current=values)
    )
    await setup_entry(hass, entry)
    expected = 23 * _hp_hour(1.5, 0.10) + _hp_hour(0.0, 0.10) + 23 * _hp_hour(2.2, 0.10)
    heat_pump = _state(hass, "sensor.heat_pump_saving")
    assert float(heat_pump.state) == pytest.approx(expected)
    assert heat_pump.attributes["heat_estimated"] is True
    assert heat_pump.attributes["measured_heat_kwh"] == pytest.approx(23 * 2.2)
    assert heat_pump.attributes["estimated_heat_kwh"] == pytest.approx(23 * 1.5)


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), float("-inf")])
def test_value_with_entity_uses_sensor_and_falls_back_to_manual(
    invalid: float,
) -> None:
    """A numeric entity supplies a current value, with manual fallback."""
    config = CategoryConfig.from_data(
        "wallbox",
        {
            **WALLBOX_DATA,
            "current": {"ev_consumption": 20.0},
        },
    )
    state = CategoryState()
    state.timeline(VALUE_EV_CONSUMPTION).set(20.0, 0.0)
    state.entity_timeline("ev_consumption_entity").set("sensor.ev_consumption", 0.0)
    values = {"sensor.ev_consumption": {0.0: 18.5}}
    assert value_with_entity(
        config, state, values, VALUE_EV_CONSUMPTION, 0.0, minimum=0.01
    ) == pytest.approx(18.5)
    assert value_with_entity(
        config, state, {}, VALUE_EV_CONSUMPTION, 0.0, minimum=0.01
    ) == pytest.approx(20.0)
    assert value_with_entity(
        config,
        state,
        {"sensor.ev_consumption": {0.0: invalid}},
        VALUE_EV_CONSUMPTION,
        0.0,
        minimum=0.01,
    ) == pytest.approx(20.0)


def test_heat_gap_uses_measured_cop() -> None:
    """A gap after the heat meter began uses the COP measured until then."""
    config = CategoryConfig.from_data(
        "heat_pump",
        {**HEAT_PUMP_DATA, "heat_meters": ["sensor.heat"], "before": {"price": 0.1}},
    )
    state = CategoryState()
    changes = {"sensor.heat": {0.0: 4.0}}
    heat = ElectricityLensCoordinator._heat
    assert heat(config, state, changes, 1.0, 0.0, entity_values={}) == 4.0
    assert state.heat_start == 0.0
    assert heat(config, state, changes, 2.0, HOUR, entity_values={}) == pytest.approx(
        8.0
    )
    assert state.estimated


def test_heat_gap_uses_cop_entity_value() -> None:
    """The selected COP entity takes precedence over the manual seasonal COP."""
    config = CategoryConfig.from_data(
        "heat_pump",
        {
            **HEAT_PUMP_DATA,
            "current": {
                **HEAT_PUMP_DATA["current"],
                "scop_entity": "sensor.heat_pump_scop",
            },
        },
    )
    state = CategoryState()
    state.entity_timeline(VALUE_SCOP_ENTITY).set("sensor.heat_pump_scop", 0.0)
    heat = ElectricityLensCoordinator._heat(
        config,
        state,
        {},
        2.0,
        0.0,
        entity_values={"sensor.heat_pump_scop": {0.0: 4.5}},
    )
    assert heat == pytest.approx(9.0)


@pytest.mark.usefixtures("energy")
async def test_price_sensor_after_setup(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """A price sensor counts after the setup; during its gaps its last value."""
    import_hourly_mean(hass, "sensor.gas_price", data_start, [0.12] * 36)
    await async_wait_recording_done(hass)
    setup_at = (data_start + timedelta(hours=12)).timestamp()
    entry = make_entry(
        _heat_pump(
            setup_at=setup_at,
            current={"price": 0.10, "scop": 4.0, "price_entity": "sensor.gas_price"},
        )
    )
    await setup_entry(hass, entry)
    expected = 11 * _hp_hour(2.0, 0.10) + 36 * _hp_hour(2.0, 0.12)
    assert float(_state(hass, "sensor.heat_pump_saving").state) == pytest.approx(
        expected
    )


@pytest.mark.usefixtures("energy")
async def test_missing_price_sensor_raises_issue(hass: HomeAssistant) -> None:
    """A price sensor that no longer exists raises a repair issue."""
    current = {**WALLBOX_DATA["current"], "price_entity": "sensor.gone"}
    entry = make_entry(("wallbox", {**WALLBOX_DATA, "current": current}))
    await setup_entry(hass, entry)
    subentry_id = _subentry(entry, "wallbox").subentry_id
    issue_id = f"missing_price_entity_{subentry_id}"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is not None
    hass.states.async_set("sensor.gone", "1.7")
    await entry.runtime_data.async_refresh()
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None
    assert _state(hass, "sensor.electric_car_saving").attributes["price"] == 1.7


@pytest.mark.usefixtures("energy")
async def test_fuel_price_sensor_cent_unit_is_converted(hass: HomeAssistant) -> None:
    """A cent-denominated fuel sensor is converted to the configured currency."""
    hass.states.async_set(
        "sensor.fuel_price",
        "180",
        {"unit_of_measurement": "ct/L"},
    )
    current = {**WALLBOX_DATA["current"], "price_entity": "sensor.fuel_price"}
    entry = make_entry(("wallbox", {**WALLBOX_DATA, "current": current}))
    await setup_entry(hass, entry)
    subentry_id = _subentry(entry, "wallbox").subentry_id
    config = entry.runtime_data.configs[subentry_id]
    state = entry.runtime_data.states[subentry_id]
    hour = state.timeline("price_entity").points[-1][0]
    assert entry.runtime_data._fuel_price(
        config, state, {"sensor.fuel_price": {hour: 180.0}}, hour
    ) == pytest.approx(1.8)

    # Invalid values must not replace the last usable price or reach the UI.
    for invalid in ("nan", "inf", "-inf"):
        hass.states.async_set(
            "sensor.fuel_price", invalid, {"unit_of_measurement": "ct/L"}
        )
        assert entry.runtime_data._fuel_price(
            config, state, {"sensor.fuel_price": {hour: float(invalid)}}, hour
        ) == pytest.approx(1.8)
        assert state.last_prices["sensor.fuel_price"] == pytest.approx(1.8)
        assert entry.runtime_data.current_price(config, state) == pytest.approx(1.8)


@pytest.mark.usefixtures("energy")
async def test_invalid_price_sensor_unit_raises_issue(hass: HomeAssistant) -> None:
    """An explicit incompatible price unit raises a repair issue."""
    hass.states.async_set(
        "sensor.bad_fuel_price",
        "1.7",
        {"unit_of_measurement": "USD/gal"},
    )
    current = {**WALLBOX_DATA["current"], "price_entity": "sensor.bad_fuel_price"}
    entry = make_entry(("wallbox", {**WALLBOX_DATA, "current": current}))
    await setup_entry(hass, entry)
    subentry_id = _subentry(entry, "wallbox").subentry_id
    issue = ir.async_get(hass).async_get_issue(
        DOMAIN, f"invalid_price_entity_{subentry_id}"
    )
    assert issue is not None
    assert issue.translation_placeholders == {
        "category": "wallbox",
        "entity": "sensor.bad_fuel_price",
        "unit": "USD/gal",
        "expected": "EUR/l",
    }


@pytest.mark.usefixtures("energy")
async def test_invalid_price_sensor_issue_survives_reload(
    hass: HomeAssistant,
) -> None:
    """A configured invalid price unit remains visible after coordinator reload."""
    hass.states.async_set(
        "sensor.bad_fuel_price",
        "1.7",
        {"unit_of_measurement": "USD/gal"},
    )
    current = {**WALLBOX_DATA["current"], "price_entity": "sensor.bad_fuel_price"}
    entry = make_entry(("wallbox", {**WALLBOX_DATA, "current": current}))
    await setup_entry(hass, entry)
    subentry_id = _subentry(entry, "wallbox").subentry_id
    issue_id = f"invalid_price_entity_{subentry_id}"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is not None

    # Act: setup reload removes stale issues, but this one still describes
    # the current configuration and must remain until the sensor is fixed.
    await entry.runtime_data.async_load()

    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is not None


@pytest.mark.usefixtures("energy")
async def test_missing_meter_raises_issue(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """A meter removed from the energy dashboard raises a repair issue."""
    await setup_entry(hass, config_entry)
    before = float(_state(hass, "sensor.electric_car_saving").state)
    await _break_wallbox_meter(hass)
    subentry_id = _subentry(config_entry, "wallbox").subentry_id
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"missing_meter_{subentry_id}")
    assert issue is not None
    assert issue.translation_placeholders == {
        "category": "wallbox",
        "meters": "sensor.wallbox",
    }
    # The category keeps its last figures.
    assert float(_state(hass, "sensor.electric_car_saving").state) == before

    await set_energy_prefs(hass, PREFS)
    # Refreshes are debounced; do not wait for the cooldown.
    await config_entry.runtime_data.async_refresh()
    assert (
        ir.async_get(hass).async_get_issue(DOMAIN, f"missing_meter_{subentry_id}")
        is None
    )


@pytest.mark.usefixtures("energy")
async def test_no_grid_price_raises_issue(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """Without an electricity price the figures stay and an issue is raised."""
    await setup_entry(hass, config_entry)
    grid = {**PREFS["energy_sources"][0], "number_energy_price": None}
    await set_energy_prefs(hass, {"energy_sources": [grid, PREFS["energy_sources"][1]]})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert ir.async_get(hass).async_get_issue(DOMAIN, "no_grid_price") is not None
    assert _state(hass, "sensor.solar_saving").state != "unavailable"


@pytest.mark.usefixtures("energy")
async def test_energy_interface_broken(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """A changed energy interface fails loudly instead of computing wrong numbers."""
    await setup_entry(hass, config_entry)
    with patch(
        "custom_components.electricity_lens.coordinator.async_get_energy_setup",
        side_effect=EnergyInterfaceError("moved"),
    ):
        await config_entry.runtime_data.async_refresh()
    assert ir.async_get(hass).async_get_issue(DOMAIN, "energy_interface") is not None
    assert _state(hass, "sensor.solar_saving").state == "unavailable"


@pytest.mark.usefixtures("energy")
async def test_setup_fails_when_energy_interface_broken(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """Setup fails with a clear error when the energy dashboard cannot be read."""

    config_entry.add_to_hass(hass)
    with patch(
        "custom_components.electricity_lens.async_get_energy_setup",
        side_effect=EnergyInterfaceError("moved"),
    ):
        await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_ERROR


@pytest.mark.usefixtures("energy")
async def test_unload(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    """The entry unloads cleanly."""
    await setup_entry(hass, config_entry)
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.NOT_LOADED


@pytest.mark.usefixtures("energy")
async def test_card_is_served(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """The card is registered as an extra frontend module with its version."""
    await setup_entry(hass, config_entry)
    modules = hass.data["frontend_extra_module_url"]
    assert any(
        url.startswith("/electricity_lens_static/electricity-lens.js?v=")
        for url in modules.urls
    )
    assert any(
        url.startswith("/electricity_lens_static/ha-eco-analytics.js?v=")
        for url in modules.urls
    )


async def test_calculating_without_data(hass: HomeAssistant) -> None:
    """A category whose meters have no data yet shows no saving."""

    assert await async_setup_component(hass, "energy", {})
    await set_energy_prefs(hass, PREFS)
    await async_wait_recording_done(hass)
    entry = make_entry(("pv", {}))
    await setup_entry(hass, entry)
    pv = _state(hass, "sensor.solar_saving")
    assert pv.state == "unknown"
    assert pv.attributes["calculating"] is False


async def test_prices_from_entities_battery_and_heat_meter(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Price entities, compensation statistics, a battery, and measured heat."""

    hass.config.currency = "EUR"
    assert await async_setup_component(hass, "energy", {})
    grid = {
        **PREFS["energy_sources"][0],
        "number_energy_price": None,
        "entity_energy_price": "sensor.price",
        "number_energy_price_export": None,
        "stat_compensation": "sensor.feed_in_compensation",
    }
    battery = {
        "type": "battery",
        "stat_energy_from": "sensor.discharge",
        "stat_energy_to": "sensor.charge",
    }
    await set_energy_prefs(
        hass,
        {
            **PREFS,
            "energy_sources": [grid, PREFS["energy_sources"][1], battery],
        },
    )
    flows = {
        "sensor.grid_import": 1.0,
        "sensor.grid_export": 0.5,
        "sensor.solar": 2.0,
        "sensor.discharge": 0.3,
        "sensor.charge": 0.4,
        "sensor.heat_pump": 0.5,
        "sensor.heat": 2.2,
    }
    for statistic_id, per_hour in flows.items():
        import_hourly(hass, statistic_id, data_start, [0.0] + [per_hour] * (HOURS - 1))
    import_hourly(
        hass,
        "sensor.feed_in_compensation",
        data_start,
        [0.0] + [0.05] * (HOURS - 1),
        unit="EUR",
    )
    import_hourly_mean(hass, "sensor.price", data_start, [0.25] * HOURS)
    import_hourly_mean(hass, "sensor.gas_price", data_start, [0.12] * HOURS)
    await async_wait_recording_done(hass)

    entry = make_entry(
        ("pv", {"setup_at": 0, "battery_investment": 5000}),
        _heat_pump(
            heat_meters=["sensor.heat"],
            current={"price": 0.10, "price_entity": "sensor.gas_price"},
        ),
    )
    await setup_entry(hass, entry)

    pv_per_hour = (2.0 - 0.5 + 0.3 - 0.4) * 0.25 + 0.05
    pv = _state(hass, "sensor.solar_saving")
    assert float(pv.state) == pytest.approx(COUNTED * pv_per_hour)
    # The battery stores solar power that would have earned 0.10 per kWh fed
    # in, and gives power that would have cost 0.25.
    battery_per_hour = 0.3 * 0.25 - 0.4 * 0.10
    battery = pv.attributes["battery"]
    assert battery["saving"] == pytest.approx(COUNTED * battery_per_hour)
    assert battery["investment"] == 5000
    assert battery["payback"] == pytest.approx(COUNTED * battery_per_hour / 50)
    assert battery["per_year"] is None
    # The PV plant's payback counts its battery.
    assert pv.attributes["investment"] == 5000
    sums = await statistic_sums(hass, "electricity_lens:pv_battery_saving", data_start)
    assert sums[-1] == pytest.approx(COUNTED * battery_per_hour)
    hp_per_hour = 2.2 / 0.92 * 0.12 - 0.5 * 0.25
    heat_pump = _state(hass, "sensor.heat_pump_saving")
    assert float(heat_pump.state) == pytest.approx(COUNTED * hp_per_hour)
    assert heat_pump.attributes["investment"] == 9000
    assert heat_pump.attributes["heat_estimated"] is False
    assert heat_pump.attributes["measured_heat_kwh"] == pytest.approx(COUNTED * 2.2)
    assert heat_pump.attributes["estimated_heat_kwh"] == pytest.approx(0.0)
    # The sensor has no state, so the entered price is shown.
    assert heat_pump.attributes["price"] == 0.10


@pytest.mark.usefixtures("energy")
async def test_solar_removed_raises_issue(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """A PV plant without solar production in the energy dashboard raises an issue."""
    await setup_entry(hass, config_entry)
    await set_energy_prefs(hass, {"energy_sources": PREFS["energy_sources"][:1]})
    await hass.async_block_till_done(wait_background_tasks=True)
    subentry_id = _subentry(config_entry, "pv").subentry_id
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"missing_meter_{subentry_id}")
    assert issue is not None
    assert issue.translation_placeholders == {"category": "pv", "meters": "solar"}


async def test_meter_without_data(hass: HomeAssistant, data_start: datetime) -> None:
    """A category whose meters have no data yet is not shown as calculating."""

    assert await async_setup_component(hass, "energy", {})
    await set_energy_prefs(hass, PREFS)
    import_hourly(hass, "sensor.grid_import", data_start, [0.0, 1.0, 1.0])
    await async_wait_recording_done(hass)
    await setup_entry(hass, make_entry(("wallbox", WALLBOX_DATA)))
    wallbox = _state(hass, "sensor.electric_car_saving")
    assert wallbox.state == "unknown"
    assert wallbox.attributes["calculating"] is False


def _paired_heat_pump() -> tuple[str, dict[str, Any]]:
    return _heat_pump(
        meters=["sensor.heat_pump", "sensor.washer"],
        heat_meters=["sensor.heating", "sensor.hot_water"],
    )


@pytest.mark.usefixtures("energy")
async def test_reload_keeps_figures_of_meters_without_heat_data(
    hass: HomeAssistant,
) -> None:
    """Heat meters that have no statistics yet are no reason to compute again."""
    entry = make_entry(_paired_heat_pump())
    await setup_entry(hass, entry)

    with patch.object(CategoryState, "reset", autospec=True) as reset:
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)

    reset.assert_not_called()


@pytest.mark.usefixtures("energy")
async def test_device_statistics_are_named_in_the_system_language(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """A device's saving and comparison costs have translated names."""
    # Arrange
    hass.config.language = "de"
    for statistic_id in ("sensor.heating", "sensor.hot_water"):
        import_hourly(hass, statistic_id, data_start, [0.0] + [1.0] * (HOURS - 1))
    await async_wait_recording_done(hass)

    # Act
    await setup_entry(hass, make_entry(_paired_heat_pump()))

    # Assert
    metadata = await get_instance(hass).async_add_executor_job(
        lambda: get_metadata(hass, statistic_source=DOMAIN)
    )
    prefix = "electricity_lens:heat_pump_device_sensor_heat_pump"
    assert metadata[f"{prefix}_saving"][1]["name"] == "Heat pump Ersparnis"
    assert (
        metadata[f"{prefix}_alternative_cost"][1]["name"]
        == "Heat pump Vergleichskosten"
    )


async def _break_wallbox_meter(hass: HomeAssistant) -> None:
    await set_energy_prefs(
        hass,
        {
            "device_consumption": [
                device
                for device in PREFS["device_consumption"]
                if device["stat_consumption"] != "sensor.wallbox"
            ]
        },
    )
    await hass.async_block_till_done(wait_background_tasks=True)


@pytest.mark.usefixtures("energy")
async def test_removing_a_category_removes_its_issue(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """No repair issue stays behind for a category that no longer exists."""
    # Arrange
    await setup_entry(hass, config_entry)
    await _break_wallbox_meter(hass)
    subentry_id = _subentry(config_entry, "wallbox").subentry_id
    issue_id = f"missing_meter_{subentry_id}"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is not None

    # Act
    hass.config_entries.async_remove_subentry(config_entry, subentry_id=subentry_id)
    await hass.async_block_till_done(wait_background_tasks=True)

    # Assert
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None


@pytest.mark.usefixtures("energy")
async def test_removing_the_entry_removes_all_issues(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """Removing the integration leaves no repair issue behind."""
    # Arrange
    await setup_entry(hass, config_entry)
    await _break_wallbox_meter(hass)
    registry = ir.async_get(hass)
    assert any(domain == DOMAIN for domain, _ in registry.issues)

    # Act
    await hass.config_entries.async_remove(config_entry.entry_id)
    await hass.async_block_till_done()

    # Assert
    assert not any(domain == DOMAIN for domain, _ in registry.issues)


def _fails_once(function: Any, on_call: int) -> Any:
    calls = 0

    def wrapper(*args: Any, **kwargs: Any) -> Any:
        nonlocal calls
        calls += 1
        if calls == on_call:
            raise HomeAssistantError("Database gone for a moment")
        return function(*args, **kwargs)

    return wrapper


@pytest.mark.usefixtures("energy")
@pytest.mark.parametrize(
    ("function", "on_call"),
    [
        pytest.param("async_hourly_changes", 3, id="household_query"),
        pytest.param("async_write_statistics", 1, id="household_write"),
        pytest.param("async_hourly_changes", 6, id="category_query"),
    ],
)
async def test_failed_update_counts_no_hour_twice(
    hass: HomeAssistant, data_start: datetime, function: str, on_call: int
) -> None:
    """An update that fails halfway leaves no trace in the next one's figures."""
    # Arrange: the past takes several chunks, and one step fails once.
    entry = make_entry(("pv", PV_DATA))
    flaky = _fails_once(getattr(coordinator_module, function), on_call)
    with (
        patch.object(coordinator_module, "CHUNK", 12 * HOUR),
        patch.object(coordinator_module, function, flaky),
    ):
        await setup_entry(hass, entry)
        coordinator = entry.runtime_data
        assert not coordinator.last_update_success

        # Act
        await coordinator.async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        await async_wait_recording_done(hass)

    # Assert: each hour counts once, in the state and in the statistics.
    assert coordinator.last_update_success
    saving = COUNTED * PV_PER_HOUR
    assert float(_state(hass, "sensor.solar_saving").state) == pytest.approx(saving)
    pv_sums = await statistic_sums(hass, "electricity_lens:pv_saving", data_start)
    assert pv_sums[-1] == pytest.approx(saving)
    consumption = COUNTED * (1.0 - 0.5 + 2.0)
    assert coordinator.household_state.totals["household_energy"] == pytest.approx(
        consumption
    )
    household_sums = await statistic_sums(
        hass, "electricity_lens:household_energy", data_start
    )
    assert household_sums[-1] == pytest.approx(consumption)


@pytest.mark.usefixtures("energy")
async def test_restart_continues_the_past(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """A restart while the past is computed continues from the last written chunk."""
    # Arrange: four chunks each; the household is done, the PV plant's second
    # chunk fails, as if Home Assistant stopped there.
    entry = make_entry(("pv", PV_DATA))
    flaky = _fails_once(coordinator_module.async_hourly_changes, 6)
    with (
        patch.object(coordinator_module, "CHUNK", 12 * HOUR),
        patch.object(coordinator_module, "async_hourly_changes", flaky),
    ):
        await setup_entry(hass, entry)
    state = next(iter(entry.runtime_data.states.values()))
    assert state.next_hour == data_start.timestamp() + 12 * HOUR
    assert state.computing_past
    # The household's 5 areas write 8 figures each; the PV plant one, a quarter done.
    assert entry.runtime_data.progress() == int((40 + 0.25) / 41 * 100)

    # Act: start again.
    with (
        patch.object(coordinator_module, "CHUNK", 12 * HOUR),
        patch.object(
            coordinator_module,
            "async_hourly_changes",
            wraps=coordinator_module.async_hourly_changes,
        ) as changes,
    ):
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        await async_wait_recording_done(hass)

    # Assert: only the PV plant's three missing chunks are computed, once each.
    assert changes.call_count == 3
    saving = COUNTED * PV_PER_HOUR
    assert float(_state(hass, "sensor.solar_saving").state) == pytest.approx(saving)
    assert _state(hass, "sensor.solar_saving").attributes["calculating"] is False
    pv_sums = await statistic_sums(hass, "electricity_lens:pv_saving", data_start)
    assert pv_sums[-1] == pytest.approx(saving)
    assert entry.runtime_data.progress() is None


@pytest.mark.usefixtures("energy")
async def test_progress_is_shown_while_computing(hass: HomeAssistant) -> None:
    """The balance sensor tells how far the past is computed, after each chunk."""
    seen: list[Any] = []

    def record(event: Any) -> None:
        if event.data["entity_id"] == "sensor.electricity_lens_balance" and (
            new := event.data["new_state"]
        ):
            seen.append(new.attributes.get("progress"))

    hass.bus.async_listen("state_changed", record)
    with patch.object(coordinator_module, "CHUNK", 12 * HOUR):
        await setup_entry(hass, make_entry(("pv", PV_DATA)))

    shown = [value for value in seen if value is not None]
    assert len(shown) >= 4
    assert shown == sorted(shown)
    assert 0 <= shown[0] < shown[-1] < 100
    assert seen[-1] is None
    balance = _state(hass, "sensor.electricity_lens_balance")
    assert balance.attributes["progress"] is None


@pytest.mark.parametrize(
    ("version", "minor_version"),
    [pytest.param(2, 2, id="newer"), pytest.param(1, 1, id="before_0_12")],
)
async def test_entries_of_other_versions_are_refused(
    hass: HomeAssistant, version: int, minor_version: int
) -> None:
    """An entry this version cannot read is not set up and not touched."""
    entry = make_entry(("pv", {}), version=version, minor_version=minor_version)
    entry.add_to_hass(hass)

    assert not await hass.config_entries.async_setup(entry.entry_id)

    assert entry.state is ConfigEntryState.MIGRATION_ERROR
    assert (entry.version, entry.minor_version) == (version, minor_version)


@pytest.mark.usefixtures("energy")
async def test_entries_of_1_2_lose_the_price_thresholds(hass: HomeAssistant) -> None:
    """Up to 0.32 the price levels had thresholds; the grid price replaced them."""
    entry = make_entry(
        minor_version=2,
        options={"standing_charge": 12, "cheap_until": 0.2, "expensive_from": 0.35},
    )
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)

    assert entry.minor_version == 4
    assert entry.options == {"standing_charge": 12}


@pytest.mark.usefixtures("energy")
async def test_entries_of_1_3_migrate_historical_energy_cutoff(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Existing aggregate totals gain a persisted cutoff at upgrade time."""
    since = (data_start - timedelta(days=365)).timestamp()
    entry = make_entry(
        (
            "pv",
            {
                **PV_DATA,
                "historical_enabled": True,
                "historical_data": {
                    "since": since,
                    "solar_kwh": 10000,
                    "export_kwh": 4000,
                    "electricity_price": 0.30,
                    "feed_in_price": 0.08,
                },
            },
        ),
        minor_version=3,
    )
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)

    assert entry.minor_version == 4
    historical = _subentry(entry, "pv").data["historical_data"]
    assert historical["until"] > since
    saving = _state(hass, "sensor.solar_saving")
    assert float(saving.state) == pytest.approx(6000 * 0.30 + 4000 * 0.08)
    assert (
        saving.attributes["historical_method"]
        == "aggregate_energy_estimate_through_now"
    )
    assert await statistic_sums(hass, "electricity_lens:pv_saving", data_start) == []


async def test_forecast_sensors(hass: HomeAssistant) -> None:
    """With a forecast in the energy dashboard, two sensors show it.

    The sensor of the whole day up to 0.24.0 is gone.
    """
    solar = {**PREFS["energy_sources"][1], "config_entry_solar_forecast": ["plane"]}
    await set_energy_prefs(
        hass, {**PREFS, "energy_sources": [PREFS["energy_sources"][0], solar]}
    )
    entry = make_entry(("pv", PV_DATA))
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "sensor", DOMAIN, f"{entry.entry_id}_forecast_today", config_entry=entry
    )
    with patch(
        "custom_components.electricity_lens.coordinator.async_solar_forecast",
        AsyncMock(return_value=(12.5, 20.25)),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
    assert not registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_forecast_today"
    )
    assert float(_state(hass, "sensor.electricity_lens_solar_left_today").state) == 12.5
    assert float(_state(hass, "sensor.electricity_lens_solar_tomorrow").state) == 20.25


@pytest.mark.usefixtures("energy")
async def test_forecast_sensors_follow_the_energy_dashboard(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """A forecast added later brings its sensors; removed, they go."""
    await setup_entry(hass, config_entry)
    assert hass.states.get("sensor.electricity_lens_solar_left_today") is None
    solar = {**PREFS["energy_sources"][1], "config_entry_solar_forecast": ["plane"]}

    with patch(
        "custom_components.electricity_lens.coordinator.async_solar_forecast",
        AsyncMock(return_value=(12.5, 20.25)),
    ):
        await set_energy_prefs(
            hass, {**PREFS, "energy_sources": [PREFS["energy_sources"][0], solar]}
        )
        await hass.async_block_till_done(wait_background_tasks=True)
    remaining = _state(hass, "sensor.electricity_lens_solar_left_today")
    assert float(remaining.state) == 12.5
    # The scale of the forecast: the best solar day, from two days of data.
    assert remaining.attributes["best_day"] > 0
    assert remaining.attributes["best_day_full_year"] is False

    await set_energy_prefs(hass, PREFS)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("sensor.electricity_lens_solar_left_today") is None
    assert not er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{config_entry.entry_id}_forecast_rest_today"
    )


@pytest.mark.usefixtures("energy")
async def test_unreadable_energy_dashboard_change_only_refreshes(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """If the change cannot be read, the update reports it; nothing reloads."""
    await setup_entry(hass, config_entry)
    coordinator = config_entry.runtime_data
    with (
        patch(
            "custom_components.electricity_lens.async_get_energy_setup",
            side_effect=EnergyInterfaceError("moved"),
        ),
        patch.object(coordinator, "async_request_refresh", AsyncMock()) as refresh,
    ):
        async_dispatcher_send(hass, SIGNAL_ENERGY_PREFS_UPDATED)
        await hass.async_block_till_done()
    refresh.assert_awaited_once()
    assert config_entry.runtime_data is coordinator


@pytest.mark.usefixtures("energy")
async def test_analytics_sensor(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    coordinator = config_entry.runtime_data
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{config_entry.entry_id}_analytics_household_energy"
    )
    assert entity_id is not None
    registered = registry.async_get(entity_id)
    assert registered is not None
    assert registered.disabled_by is None
    forecast = AnalyticsSensor(
        coordinator,
        config_entry.entry_id,
        area_id="household",
        area_name="Household",
        figure="energy",
    )
    assert forecast.native_unit_of_measurement == "kWh"
    cache = _analytics_cache(coordinator)
    cache.entities.clear()
    cache.updated_at = None

    async def hourly(
        _hass: HomeAssistant, ids: list[str], start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        return {ids[0]: {start + hour * 3600: 1.0 for hour in range(672)}}

    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ):
        await forecast.async_update()
    assert forecast.native_value == 168
    attributes = forecast.extra_state_attributes
    assert attributes is not None
    assert attributes["coverage_percent"] == 100
    assert attributes["bias"] == 0
    assert attributes["range_test_days"] == 7
    assert attributes["range_test_hits"] == 7
    assert attributes["range_test_percent"] == 100
    assert attributes["out_of_range_dates"] == []
    assert attributes["out_of_range_days"] == 0
    assert attributes["has_out_of_range_days"] is False

    peer = AnalyticsSensor(
        coordinator,
        config_entry.entry_id,
        area_id="household",
        area_name="Household",
        figure="energy",
    )
    cache.entities[("household", "energy")] = peer
    cache.updated_at = None
    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=hourly,
    ) as query:
        await forecast.async_update()
        await peer.async_update()
    query.assert_awaited_once()
    assert peer.native_value == forecast.native_value

    cache.entities.clear()
    cache.updated_at = None
    with patch(
        "custom_components.electricity_lens.sensor.async_figures",
        side_effect=EnergyInterfaceError("moved"),
    ):
        await forecast.async_update()
    assert forecast.native_value is None

    cache.updated_at = None
    with patch(
        "custom_components.electricity_lens.sensor.async_figures",
        return_value={"calculating": True},
    ):
        await forecast.async_update()
    assert forecast.native_value is None

    cache.updated_at = None
    with patch(
        "custom_components.electricity_lens.sensor.async_figures",
        return_value={"calculating": False, "areas": []},
    ):
        await forecast.async_update()
    assert forecast.native_value is None

    battery = AnalyticsSensor(
        coordinator,
        config_entry.entry_id,
        area_id="battery",
        area_name="battery",
        figure="battery_throughput_ratio",
    )
    assert battery.native_unit_of_measurement == "%"


@pytest.mark.usefixtures("energy")
async def test_analytics_sensors_follow_area_devices(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """Group optional forecasts by category or source without changing IDs."""
    await setup_entry(hass, config_entry)
    registry = er.async_get(hass)

    def analytics(area: str, figure: str) -> er.RegistryEntry:
        entity_id = registry.async_get_entity_id(
            "sensor", DOMAIN, f"{config_entry.entry_id}_analytics_{area}_{figure}"
        )
        assert entity_id is not None
        entity = registry.async_get(entity_id)
        assert entity is not None
        return entity

    balance = registry.async_get("sensor.electricity_lens_balance")
    heat_saving = registry.async_get("sensor.heat_pump_saving")
    assert balance is not None
    assert heat_saving is not None
    assert analytics("household", "energy").device_id == balance.device_id
    assert analytics("household", "cost").disabled_by is None
    heat = analytics("heat_pump", "energy")
    assert heat.disabled_by == RegistryEntryDisabler.INTEGRATION
    assert heat.device_id == heat_saving.device_id
    assert heat.config_subentry_id == heat_saving.config_subentry_id
    individual = analytics("device_sensor_heat_pump", "energy")
    assert individual.device_id not in {balance.device_id, heat.device_id}


@pytest.mark.usefixtures("energy")
async def test_analytics_sensor_upgrade_keeps_registry_identity_and_user_choice(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """Enable old default-disabled forecasts without overriding user choices."""
    config_entry.add_to_hass(hass)
    registry = er.async_get(hass)
    energy = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{config_entry.entry_id}_analytics_household_energy",
        config_entry=config_entry,
        disabled_by=RegistryEntryDisabler.INTEGRATION,
    )
    cost = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{config_entry.entry_id}_analytics_household_cost",
        config_entry=config_entry,
        disabled_by=RegistryEntryDisabler.USER,
    )

    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)

    upgraded_energy = registry.async_get(energy.entity_id)
    upgraded_cost = registry.async_get(cost.entity_id)
    assert upgraded_energy is not None
    assert upgraded_energy.disabled_by is None
    assert upgraded_cost is not None
    assert upgraded_cost.disabled_by == RegistryEntryDisabler.USER
    assert upgraded_energy.unique_id == energy.unique_id
    assert upgraded_cost.unique_id == cost.unique_id


@pytest.mark.usefixtures("energy")
async def test_analytics_sensor_reports_out_of_range_dates(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    forecast = AnalyticsSensor(
        config_entry.runtime_data,
        config_entry.entry_id,
        area_id="household",
        area_name="Household",
        figure="energy",
    )
    cache = _analytics_cache(config_entry.runtime_data)
    cache.entities.clear()
    cache.updated_at = None

    # Arrange: make every day in the latest week exceed the previous three
    # observations for its weekday.
    async def anomalous_hourly(
        _hass: HomeAssistant, ids: list[str], start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        return {
            ids[0]: {
                start + hour * 3600: 2.0 if hour >= 21 * 24 else 1.0
                for hour in range(672)
            }
        }

    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=anomalous_hourly,
    ):
        # Act: calculate the forecast and its historical range check.
        await forecast.async_update()

    # Assert: expose the matching UTC dates for Home Assistant automations.
    attributes = forecast.extra_state_attributes
    assert attributes is not None
    forecast_start = datetime.fromisoformat(attributes["forecast_start"])
    assert attributes["out_of_range_dates"] == [
        (forecast_start - timedelta(days=7 - offset)).date().isoformat()
        for offset in range(7)
    ]
    assert attributes["out_of_range_days"] == 7
    assert attributes["has_out_of_range_days"] is True
    assert attributes["forecast_interval_level_percent"] == 90
    assert attributes["forecast_interval_samples"] == 28
    assert attributes["forecast_low"] == [6] * 7
    assert attributes["forecast_high"] == [54] * 7
    assert attributes["interval_test_days"] == 7
    assert attributes["interval_test_hits"] == 0
    assert attributes["interval_test_percent"] == 0

    _analytics_cache(forecast._coordinator).updated_at = None

    # Arrange: remove all recorded hours so that there are no comparable days.
    async def missing(
        _hass: HomeAssistant, _ids: list[str], _start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        return {}

    with patch(
        "custom_components.electricity_lens.websocket_api.async_hourly_changes",
        side_effect=missing,
    ):
        # Act: recalculate with no history.
        await forecast.async_update()

    # Assert: keep absent evidence unknown rather than presenting it as zero.
    attributes = forecast.extra_state_attributes
    assert attributes is not None
    assert attributes["out_of_range_dates"] is None
    assert attributes["out_of_range_days"] is None
    assert attributes["has_out_of_range_days"] is None


@pytest.mark.usefixtures("energy")
async def test_analytics_sensor_cache_tracks_enabled_entities(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    coordinator = config_entry.runtime_data
    forecast = AnalyticsSensor(
        coordinator,
        config_entry.entry_id,
        area_id="household",
        area_name="Household",
        figure="energy",
    )
    cache = _analytics_cache(coordinator)
    cache.updated_at = datetime.now().astimezone()

    with (
        patch.object(SensorEntity, "async_added_to_hass", new=AsyncMock()),
        patch.object(SensorEntity, "async_will_remove_from_hass", new=AsyncMock()),
    ):
        await forecast.async_added_to_hass()
        assert cache.entities[("household", "energy")] is forecast
        assert cache.updated_at is None

        cache.updated_at = datetime.now().astimezone()
        await forecast.async_will_remove_from_hass()

    assert ("household", "energy") not in cache.entities
    assert cache.updated_at is None


@pytest.mark.usefixtures("energy")
async def test_cost_analytics_sensor_exposes_saved_budget_status(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    await setup_entry(hass, config_entry)
    coordinator = config_entry.runtime_data
    forecast = AnalyticsSensor(
        coordinator,
        config_entry.entry_id,
        area_id="household",
        area_name="Household",
        figure="cost",
    )
    cache = _analytics_cache(coordinator)
    cache.entities.clear()
    cache.updated_at = None

    async def hourly(
        _hass: HomeAssistant, ids: list[str], start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        return {
            statistic_id: {start + hour * 3600: 1.0 for hour in range(672)}
            for statistic_id in ids
        }

    with (
        patch.object(
            coordinator.profiles,
            "async_get",
            new=AsyncMock(return_value={"budget": 700.0}),
        ),
        patch(
            "custom_components.electricity_lens.websocket_api.async_hourly_changes",
            side_effect=hourly,
        ),
    ):
        await forecast.async_update()

    attributes = forecast.extra_state_attributes
    assert attributes is not None
    assert attributes["scenario_30_days"] == 720
    assert attributes["budget"] == 700
    assert attributes["budget_exceeded"] is True

    with (
        patch.object(
            coordinator.profiles,
            "async_get",
            new=AsyncMock(return_value={"budget": 720.0}),
        ),
        patch(
            "custom_components.electricity_lens.websocket_api.async_hourly_changes",
            side_effect=hourly,
        ),
    ):
        await forecast.async_update()
    attributes = forecast.extra_state_attributes
    assert attributes is not None
    assert attributes["budget_exceeded"] is False

    _analytics_cache(coordinator).updated_at = None

    async def missing(
        _hass: HomeAssistant, _ids: list[str], _start: float, _end: float
    ) -> dict[str, dict[float, float]]:
        return {}

    with (
        patch.object(
            coordinator.profiles,
            "async_get",
            new=AsyncMock(return_value={"budget": 700.0}),
        ),
        patch(
            "custom_components.electricity_lens.websocket_api.async_hourly_changes",
            side_effect=missing,
        ),
    ):
        await forecast.async_update()
    attributes = forecast.extra_state_attributes
    assert attributes is not None
    assert attributes["budget_exceeded"] is None


@pytest.mark.usefixtures("energy")
async def test_tariff_saving_sensor_survives_reload(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """Existing tariff levels must not prevent any category sensor from loading."""
    # Arrange: persist a price level as an existing dynamic-tariff installation.
    await setup_entry(hass, config_entry)
    coordinator = config_entry.runtime_data
    stored = await coordinator._store.async_load()
    assert stored is not None
    stored["household"]["levels"] = {LEVEL_CHEAP: 1796871600.0}
    await coordinator._store.async_save(stored)
    before = _state(hass, "sensor.electric_car_saving").state

    # Act: reload the integration with the saved price-level history.
    assert await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)

    # Assert: economics sensors and the new optional forecast coexist.
    assert config_entry.state is ConfigEntryState.LOADED
    assert _state(hass, "sensor.electric_car_saving").state == before
    assert _state(hass, "sensor.solar_saving").state != "unavailable"
    assert _state(hass, "sensor.heat_pump_saving").state != "unavailable"
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{config_entry.entry_id}_analytics_grid_cheap_saving"
    )
    assert entity_id is not None
    registered = registry.async_get(entity_id)
    assert registered is not None
    assert registered.disabled_by is not None
    forecast = AnalyticsSensor(
        config_entry.runtime_data,
        config_entry.entry_id,
        area_id="grid",
        area_name="Grid",
        figure="cheap_saving",
    )
    assert forecast.native_unit_of_measurement == "EUR"


@pytest.mark.usefixtures("energy")
async def test_unsupported_analytics_figure_does_not_break_setup(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """A missing optional sensor description must not break core sensors."""
    with patch(
        "custom_components.electricity_lens.sensor.async_figures",
        return_value={
            "analytics_areas": [
                {"id": "grid", "name": "Grid", "figures": ["unknown_figure", "energy"]}
            ]
        },
    ):
        await setup_entry(hass, config_entry)
    assert config_entry.state is ConfigEntryState.LOADED
    assert _state(hass, "sensor.electric_car_saving").state != "unavailable"
    registry = er.async_get(hass)
    assert (
        registry.async_get_entity_id(
            "sensor", DOMAIN, f"{config_entry.entry_id}_analytics_grid_unknown_figure"
        )
        is None
    )
    assert (
        registry.async_get_entity_id(
            "sensor", DOMAIN, f"{config_entry.entry_id}_analytics_grid_energy"
        )
        is not None
    )
