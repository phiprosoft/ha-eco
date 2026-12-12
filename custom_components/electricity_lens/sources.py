"""Access to Home Assistant's energy preferences and recorder statistics.

Neither the energy preferences nor the recorder statistics have a public Python
interface. Everything that depends on their internals lives in this module, so
a change in Home Assistant breaks one place, and it breaks loudly with
EnergyInterfaceError instead of producing wrong numbers.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.recorder import get_instance  # pyright: ignore[reportPrivateImportUsage]
from homeassistant.components.recorder.history import state_changes_during_period
from homeassistant.components.recorder.models import (
    StatisticData,
    StatisticMeanType,
    StatisticMetaData,
)
from homeassistant.components.recorder.statistics import (
    async_add_external_statistics,
    get_last_statistics,
    get_metadata,
    statistics_during_period,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.loader import IntegrationNotFound, async_get_integration
from homeassistant.util import dt as dt_util, slugify

from .const import CATEGORIES, DOMAIN

ENERGY_DOMAIN = "energy"
HOUR = 3600.0
# Statistics before this date are not looked for.
_EARLIEST = datetime(2000, 1, 1, tzinfo=dt_util.UTC)


class EnergyInterfaceError(Exception):
    """Home Assistant's energy or recorder internals are not as expected."""


@dataclass(frozen=True, slots=True)
class GridSource:
    """One grid connection of the energy dashboard."""

    import_stat: str | None
    export_stat: str | None
    cost_stat: str | None
    compensation_stat: str | None
    price_entity: str | None
    price: float | None
    export_price_entity: str | None
    export_price: float | None
    name: str | None = None

    @property
    def has_import_price(self) -> bool:
        """Return whether the energy dashboard knows what an import costs."""
        return self.import_stat is not None and (
            self.cost_stat is not None
            or self.price_entity is not None
            or self.price is not None
        )


@dataclass(frozen=True, slots=True)
class Battery:
    """One home battery of the energy dashboard."""

    discharge_stat: str
    charge_stat: str
    name: str | None = None


@dataclass(frozen=True, slots=True)
class SolarSource:
    """One solar production source in the energy dashboard."""

    stat: str
    name: str | None = None


def solar_area_id(source: SolarSource) -> str:
    """Return a stable analytics area ID for one solar production statistic."""
    suffix = hashlib.sha256(source.stat.encode()).hexdigest()[:12]
    return f"solar_{suffix}"


def battery_area_id(battery: Battery) -> str:
    """Return a stable analytics area ID for one energy-dashboard battery."""
    identity = f"{battery.discharge_stat}\0{battery.charge_stat}"
    suffix = hashlib.sha256(identity.encode()).hexdigest()[:12]
    return f"battery_{suffix}"


@dataclass(frozen=True, slots=True)
class DeviceMeter:
    """One individual device of the energy dashboard."""

    stat: str
    name: str | None
    included_in: str | None
    power: str | None = None
    """The sensor of its power right now, if the energy dashboard knows one."""


def device_identity(hass: HomeAssistant, statistic_id: str) -> tuple[str, str] | None:
    """Read complete manufacturer/model metadata for a registered meter.

    External statistics and entities without a linked device have no identity.
    Registry association alone does not prove which appliance a meter measures.
    """
    entity = er.async_get(hass).async_get(statistic_id)
    if entity is None or entity.device_id is None:
        return None
    device = dr.async_get(hass).async_get(
        entity.device_id, include_child_devices=False, include_composite_devices=False
    )
    if device is None or not device.manufacturer or not device.model:
        return None
    return device.manufacturer, device.model


@dataclass(frozen=True, slots=True)
class EnergySetup:
    """What the energy dashboard knows, reduced to what this integration needs."""

    grids: tuple[GridSource, ...] = ()
    solar: tuple[str, ...] = ()
    batteries: tuple[Battery, ...] = ()
    devices: tuple[DeviceMeter, ...] = ()
    forecasts: tuple[str, ...] = ()
    """Config entries of the solar forecasts."""
    grid_power: tuple[str, ...] = ()
    """Power sensors of the grid connections, positive while importing."""
    solar_power: tuple[str, ...] = ()
    """Power sensors of the PV plants."""
    battery_power: tuple[str, ...] = ()
    """Power sensors of the batteries, positive while discharging."""
    solar_sources: tuple[SolarSource, ...] = ()
    """Individually named PV production sources, where HA provides names."""

    @property
    def priced_grids(self) -> tuple[GridSource, ...]:
        """Return the grid connections with an import meter and a price."""
        return tuple(grid for grid in self.grids if grid.has_import_price)

    @property
    def is_usable(self) -> bool:
        """Return whether there is a grid import with a price."""
        return bool(self.priced_grids)

    def grid(self, import_stat: str | None = None) -> GridSource | None:
        """Return the priced grid with this import meter, or the first one."""
        grids = self.priced_grids
        for grid in grids:
            if grid.import_stat == import_stat:
                return grid
        return grids[0] if grids else None

    def device(self, stat: str) -> DeviceMeter | None:
        """Return the individual device with this meter."""
        return next((device for device in self.devices if device.stat == stat), None)


def _grid_from_unified(source: Mapping[str, Any]) -> GridSource:
    return GridSource(
        import_stat=source.get("stat_energy_from"),
        export_stat=source.get("stat_energy_to"),
        cost_stat=source.get("stat_cost"),
        compensation_stat=source.get("stat_compensation"),
        price_entity=source.get("entity_energy_price"),
        price=source.get("number_energy_price"),
        export_price_entity=source.get("entity_energy_price_export"),
        export_price=source.get("number_energy_price_export"),
        name=source.get("name"),
    )


def _grids_from_legacy(source: Mapping[str, Any]) -> list[GridSource]:
    """Read the grid format used before Home Assistant 2025.12."""
    grids = [
        GridSource(
            import_stat=flow["stat_energy_from"],
            export_stat=None,
            cost_stat=flow.get("stat_cost"),
            compensation_stat=None,
            price_entity=flow.get("entity_energy_price"),
            price=flow.get("number_energy_price"),
            export_price_entity=None,
            export_price=None,
        )
        for flow in source["flow_from"]
    ]
    grids.extend(
        GridSource(
            import_stat=None,
            export_stat=flow["stat_energy_to"],
            cost_stat=None,
            compensation_stat=flow.get("stat_compensation"),
            price_entity=None,
            price=None,
            export_price_entity=flow.get("entity_energy_price"),
            export_price=flow.get("number_energy_price"),
        )
        for flow in source.get("flow_to", [])
    )
    return grids


def parse_preferences(prefs: Mapping[str, Any] | None) -> EnergySetup:
    """Turn the energy dashboard's preferences into an EnergySetup."""
    if prefs is None:
        return EnergySetup()
    try:
        grids: list[GridSource] = []
        solar: list[str] = []
        solar_sources: list[SolarSource] = []
        batteries: list[Battery] = []
        forecasts: list[str] = []
        # Home Assistant keeps each source's power in stat_rate with one sign
        # convention; for an inverted or a two-sensor setup it is a sensor
        # Home Assistant creates for this.
        power: dict[str, list[str]] = {"grid": [], "solar": [], "battery": []}
        for source in prefs["energy_sources"]:
            match source["type"]:
                case "grid" if "flow_from" in source:
                    grids.extend(_grids_from_legacy(source))
                    power["grid"].extend(
                        flow["stat_rate"]
                        for flow in source.get("power", ())
                        if flow.get("stat_rate")
                    )
                case "grid":
                    grids.append(_grid_from_unified(source))
                case "solar":
                    statistic = source["stat_energy_from"]
                    solar.append(statistic)
                    name = source.get("name")
                    solar_sources.append(
                        SolarSource(statistic, name if isinstance(name, str) else None)
                    )
                    forecasts.extend(source.get("config_entry_solar_forecast") or ())
                case "battery":
                    name = source.get("name")
                    batteries.append(
                        Battery(
                            source["stat_energy_from"],
                            source["stat_energy_to"],
                            name if isinstance(name, str) else None,
                        )
                    )
                case _:
                    pass
            if source["type"] in power and (rate := source.get("stat_rate")):
                power[source["type"]].append(rate)
        devices = tuple(
            DeviceMeter(
                stat=device["stat_consumption"],
                name=device.get("name"),
                included_in=device.get("included_in_stat"),
                power=device.get("stat_rate"),
            )
            for device in prefs["device_consumption"]
        )
    except (KeyError, TypeError) as err:
        raise EnergyInterfaceError(
            f"Unexpected energy preferences format: {err!r}"
        ) from err
    return EnergySetup(
        tuple(grids),
        tuple(solar),
        tuple(batteries),
        devices,
        tuple(forecasts),
        grid_power=tuple(power["grid"]),
        solar_power=tuple(power["solar"]),
        battery_power=tuple(power["battery"]),
        solar_sources=tuple(solar_sources),
    )


async def _async_manager(hass: HomeAssistant) -> Any:
    try:
        # Imported here so that a moved module surfaces as EnergyInterfaceError.
        from homeassistant.components.energy.data import (  # noqa: PLC0415
            async_get_manager,
        )
    except ImportError as err:
        raise EnergyInterfaceError("Energy data manager not found") from err
    return await async_get_manager(hass)


async def async_solar_forecast(
    hass: HomeAssistant, entry_ids: Iterable[str]
) -> tuple[float, float] | None:
    """Return the solar forecast in kWh for the rest of today and for tomorrow.

    Adds up all forecasts, asking each forecast's energy platform as the energy
    dashboard does. Of the current hour only what is left counts. None without
    a forecast that answers.
    """
    now = dt_util.now()
    today = now.date()
    tomorrow = today + timedelta(days=1)
    rest = ahead = 0.0
    answered = False
    for entry_id in entry_ids:
        if (entry := hass.config_entries.async_get_entry(entry_id)) is None:
            continue
        try:
            integration = await async_get_integration(hass, entry.domain)
            platform = await integration.async_get_platform("energy")
            forecast = await platform.async_get_solar_forecast(hass, entry_id)
        except IntegrationNotFound, ImportError, AttributeError, HomeAssistantError:
            continue
        if not forecast:
            continue
        answered = True
        for time, wh in forecast.get("wh_hours", {}).items():
            if (moment := dt_util.parse_datetime(time)) is None:
                continue
            start = dt_util.as_local(moment)
            if start.date() == tomorrow:
                ahead += wh / 1000
            elif start.date() == today:
                left = (start + timedelta(hours=1) - now) / timedelta(hours=1)
                rest += wh / 1000 * min(max(left, 0.0), 1.0)
    if not answered:
        return None
    return rest, ahead


async def async_best_day(
    hass: HomeAssistant, stat_ids: Iterable[str], start: float
) -> float | None:
    """Return the most energy the statistics measured together on a day since start.

    Days are those of Home Assistant's time zone, as in the energy dashboard.
    None without data.
    """
    ids = set(stat_ids)
    if not ids:
        return None
    rows = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        dt_util.utc_from_timestamp(start),
        None,
        ids,
        "day",
        {"energy": "kWh"},
        {"change"},
    )
    days: dict[float, float] = {}
    for series in _rows_to_series(rows, "change").values():
        for day, change in series.items():
            days[day] = days.get(day, 0.0) + change
    best = max(days.values(), default=0.0)
    return best if best > 0 else None


async def async_get_energy_setup(hass: HomeAssistant) -> EnergySetup:
    """Return the current energy dashboard setup."""
    manager = await _async_manager(hass)
    try:
        prefs = manager.data
    except AttributeError as err:
        raise EnergyInterfaceError("Energy preferences not found") from err
    return parse_preferences(prefs)


async def async_listen_energy_updates(
    hass: HomeAssistant, listener: Callable[[], Awaitable[None]]
) -> None:
    """Call listener whenever the energy dashboard is changed.

    The energy manager has no way to stop listening, so register only once.
    """
    manager = await _async_manager(hass)
    try:
        manager.async_listen_updates(listener)
    except AttributeError as err:
        raise EnergyInterfaceError("Energy update listener not found") from err


def cost_stat(hass: HomeAssistant, energy_stat: str, compensation: bool) -> str | None:
    """Return the statistic the energy dashboard keeps the costs in.

    Used when the dashboard was given a price instead of a cost statistic: it
    then creates its own cost sensor.
    """
    cost_sensors: Mapping[str, str] = hass.data.get(ENERGY_DOMAIN, {}).get(
        "cost_sensors", {}
    )
    if (entity_id := cost_sensors.get(energy_stat)) is not None:
        return entity_id
    # Not created yet, for example right after a restart: use the default name.
    suffix = "compensation" if compensation else "cost"
    return f"{energy_stat}_{suffix}" if "." in energy_stat else None


def _rows_to_series(
    rows: Mapping[str, list[Any]], key: str
) -> dict[str, dict[float, float]]:
    series: dict[str, dict[float, float]] = {}
    for stat_id, stat_rows in rows.items():
        values = series.setdefault(stat_id, {})
        for row in stat_rows:
            if (value := row.get(key)) is not None:
                values[float(row["start"])] = float(value)
    return series


async def async_hourly_changes(
    hass: HomeAssistant, stat_ids: Iterable[str], start: float, end: float
) -> dict[str, dict[float, float]]:
    """Return the change per hour of sum statistics, energy in kWh.

    A statistic that missed hours, for example while Home Assistant was off,
    reports the whole difference in its next hour, so nothing is lost.
    """
    ids = set(stat_ids)
    if not ids:
        return {}
    rows = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        dt_util.utc_from_timestamp(start),
        dt_util.utc_from_timestamp(end),
        ids,
        "hour",
        {"energy": "kWh"},
        {"change"},
    )
    return _rows_to_series(rows, "change")


async def async_power_changes(
    hass: HomeAssistant, entity_id: str, start: float, end: float
) -> list[tuple[float, float | None]]:
    """Return recorded power samples in watts for a registered sensor.

    Unsupported or excessively dense histories return no samples so callers
    can fall back to bounded hourly statistics.
    """
    if (
        not entity_id.startswith("sensor.")
        or er.async_get(hass).async_get(entity_id) is None
    ):
        return []
    states = await get_instance(hass).async_add_executor_job(
        lambda: state_changes_during_period(
            hass,
            dt_util.utc_from_timestamp(start),
            dt_util.utc_from_timestamp(end),
            entity_id,
            no_attributes=False,
            limit=100_001,
        )
    )
    changes = states.get(entity_id, [])
    if not changes or len(changes) > 100_000:
        return []
    ordered = sorted(changes, key=lambda item: item.last_changed)
    start_state = next(
        (
            state
            for state in reversed(ordered)
            if state.last_changed.timestamp() <= start
        ),
        None,
    )
    next_change = next(
        (
            state.last_changed.timestamp()
            for state in ordered
            if state.last_changed.timestamp() > start
        ),
        end,
    )
    samples: list[tuple[float, float | None]] = [
        (
            start,
            _state_power_watts(start_state)
            if start_state is not None
            and min(next_change, end) - start_state.last_changed.timestamp() <= 900
            else None,
        )
    ]
    end_sample: tuple[float, float | None] | None = None
    for state in ordered:
        timestamp = state.last_changed.timestamp()
        if start < timestamp < end:
            sample = (timestamp, _state_power_watts(state))
            if samples[-1][0] == timestamp:
                samples[-1] = sample
            else:
                samples.append(sample)
        elif timestamp == end:
            end_sample = (end, _state_power_watts(state))
    if end_sample is not None:
        if samples[-1][0] == end:
            samples[-1] = end_sample
        else:
            samples.append(end_sample)
    if samples[-1][0] < end:
        samples.append((end, samples[-1][1]))
    return samples


def _state_power_watts(state: State) -> float | None:
    """Return a Home Assistant power state in watts when its unit is known."""
    try:
        value = float(state.state)
    except ValueError:
        return None
    unit = state.attributes.get("unit_of_measurement")
    if unit == "W":
        scale = 1.0
    elif unit == "kW":
        scale = 1000.0
    else:
        return None
    watts = value * scale
    return watts if math.isfinite(watts) and 0 <= watts <= 1e6 else None


async def async_hourly_values(
    hass: HomeAssistant, entity_ids: Iterable[str], start: float, end: float
) -> dict[str, dict[float, float]]:
    """Return the value per hour of price or amount entities.

    Entities with long-term statistics give their hourly mean. Others, such as
    input_number helpers, give the value at the start of each hour, as far back
    as the recorder keeps their history.
    """
    ids = set(entity_ids)
    if not ids:
        return {}
    instance = get_instance(hass)
    metadata = await instance.async_add_executor_job(
        lambda: get_metadata(hass, statistic_ids=ids)
    )
    with_mean = {
        stat_id
        for stat_id, (_, meta) in metadata.items()
        if meta["mean_type"] != StatisticMeanType.NONE
    }
    values: dict[str, dict[float, float]] = {}
    if with_mean:
        rows = await instance.async_add_executor_job(
            statistics_during_period,
            hass,
            dt_util.utc_from_timestamp(start),
            dt_util.utc_from_timestamp(end),
            with_mean,
            "hour",
            None,
            {"mean"},
        )
        values.update(_rows_to_series(rows, "mean"))
    for entity_id in ids - with_mean:
        states = await instance.async_add_executor_job(
            lambda entity_id=entity_id: state_changes_during_period(  # pyright: ignore[reportUnknownArgumentType, reportUnknownLambdaType]
                hass,
                dt_util.utc_from_timestamp(start),
                dt_util.utc_from_timestamp(end),
                entity_id,  # pyright: ignore[reportUnknownArgumentType]
                no_attributes=True,
            )
        )
        values[entity_id] = _hourly_steps(states.get(entity_id, []), start, end)
    return values


async def async_hourly_ranges(
    hass: HomeAssistant, entity_ids: Iterable[str], start: float, end: float
) -> dict[str, dict[float, tuple[float, float]]]:
    """Return the lowest and highest value per hour of price entities.

    Only entities with long-term statistics know them; others are left out.
    """
    ids = set(entity_ids)
    if not ids:
        return {}
    instance = get_instance(hass)
    metadata = await instance.async_add_executor_job(
        lambda: get_metadata(hass, statistic_ids=ids)
    )
    with_mean = {
        stat_id
        for stat_id, (_, meta) in metadata.items()
        if meta["mean_type"] != StatisticMeanType.NONE
    }
    if not with_mean:
        return {}
    rows = await instance.async_add_executor_job(
        statistics_during_period,
        hass,
        dt_util.utc_from_timestamp(start),
        dt_util.utc_from_timestamp(end),
        with_mean,
        "hour",
        None,
        {"min", "max"},
    )
    lows = _rows_to_series(rows, "min")
    highs = _rows_to_series(rows, "max")
    return {
        stat_id: {
            hour: (low, highs[stat_id][hour])
            for hour, low in values.items()
            if hour in highs.get(stat_id, {})
        }
        for stat_id, values in lows.items()
    }


def _hourly_steps(
    states: Iterable[Any], start: float, end: float
) -> dict[float, float]:
    """Return the numeric state in effect at the start of each hour."""
    changes: list[tuple[float, float | None]] = []
    for state in states:
        try:
            value: float | None = float(state.state)
        except ValueError:
            value = None
        changes.append((state.last_changed.timestamp(), value))
    changes.sort()
    result: dict[float, float] = {}
    index = 0
    current: float | None = None
    hour = start
    while hour < end:
        while index < len(changes) and changes[index][0] <= hour:
            current = changes[index][1]
            index += 1
        if current is not None:
            result[hour] = current
        hour += HOUR
    return result


async def async_first_hour(
    hass: HomeAssistant, stat_ids: Iterable[str]
) -> float | None:
    """Return the start of the first hour any of the statistics has data for."""
    ids = set(stat_ids)
    if not ids:
        return None
    instance = get_instance(hass)
    months = await instance.async_add_executor_job(
        statistics_during_period,
        hass,
        _EARLIEST,
        None,
        ids,
        "month",
        None,
        {"change"},
    )
    starts = [rows[0]["start"] for rows in months.values() if rows]  # pyright: ignore[reportTypedDictNotRequiredAccess]
    if not starts:
        return None
    month_start = dt_util.utc_from_timestamp(min(starts))
    hours = await instance.async_add_executor_job(
        statistics_during_period,
        hass,
        month_start,
        month_start + timedelta(days=32),
        ids,
        "hour",
        None,
        {"change"},
    )
    first = [rows[0]["start"] for rows in hours.values() if rows]  # pyright: ignore[reportTypedDictNotRequiredAccess]
    return float(min(first)) if first else float(min(starts))


async def async_end_of_data(hass: HomeAssistant, stat_id: str) -> float | None:
    """Return the end of the last hour the recorder has compiled for a statistic."""
    rows = await get_instance(hass).async_add_executor_job(
        get_last_statistics, hass, 1, stat_id, False, {"sum"}
    )
    if not (stat_rows := rows.get(stat_id)):
        return None
    return float(stat_rows[0]["start"]) + HOUR  # pyright: ignore[reportTypedDictNotRequiredAccess]


def category_statistic_id(
    category: str, figure: str, system_id: str | None = None
) -> str:
    """Return a category statistic ID, retaining legacy IDs for the first system."""
    suffix = f"{system_id}_" if system_id else ""
    return f"{DOMAIN}:{category}_{suffix}{figure}"


def saving_statistic_id(category: str, system_id: str | None = None) -> str:
    """Return the id of the statistic that holds a category's saving."""
    return category_statistic_id(category, "saving", system_id)


def statistic_namespace(statistic_id: str) -> tuple[str, str | None] | None:
    """Return the category and optional system ID encoded by a category statistic."""
    figure = statistic_id.removeprefix(f"{DOMAIN}:")
    for category in CATEGORIES:
        prefix = f"{category}_"
        if not figure.startswith(prefix):
            continue
        rest = figure.removeprefix(prefix)
        system_id, separator, _ = rest.partition("_")
        if (
            separator
            and len(system_id) == 8
            and all(char in "0123456789abcdef" for char in system_id)
        ):
            return category, system_id
        return category, None
    return None


def statistic_category(statistic_id: str) -> str | None:
    """Return the category a statistic of the integration belongs to, if any."""
    namespace = statistic_namespace(statistic_id)
    return namespace[0] if namespace else None


def household_statistic_id(key: str) -> str:
    """Return the id of the statistic that holds a household figure."""
    return f"{DOMAIN}:{key}"


def device_area(stat: str) -> str:
    """Return the area name of a device, made from its meter's statistic id."""
    return f"device_{slugify(stat)}"


async def async_statistic_ids(hass: HomeAssistant) -> list[str]:
    """Return the ids of all statistics the integration wrote."""
    metadata = await get_instance(hass).async_add_executor_job(
        lambda: get_metadata(hass, statistic_source=DOMAIN)
    )
    return list(metadata)


def async_write_statistics(
    hass: HomeAssistant,
    statistic_id: str,
    name: str,
    unit: str,
    rows: Iterable[tuple[float, float]],
    *,
    replace: bool,
) -> None:
    """Write a time series the integration owns to the long-term statistics.

    rows holds (hour start, cumulative value at the end of that hour). With
    replace, after computing the past, the series is cleared first; otherwise
    the rows are added to it. Only the integration writes these statistics,
    so the recorder never continues them on its own. All jobs run in the
    recorder's queue, in this order.
    """
    if replace:
        get_instance(hass).async_clear_statistics([statistic_id])
    statistics = [
        StatisticData(start=dt_util.utc_from_timestamp(start), state=value, sum=value)
        for start, value in rows
    ]
    if not statistics:
        return
    metadata = StatisticMetaData(
        mean_type=StatisticMeanType.NONE,
        has_sum=True,
        name=name,
        source=DOMAIN,
        statistic_id=statistic_id,
        unit_class="energy" if unit == "kWh" else None,
        unit_of_measurement=unit,
    )
    async_add_external_statistics(hass, metadata, statistics)


def async_remove_statistics(hass: HomeAssistant, statistic_ids: Iterable[str]) -> None:
    """Remove statistics, for example of a removed category."""
    if ids := list(statistic_ids):
        get_instance(hass).async_clear_statistics(ids)


async def async_wait_recorder(hass: HomeAssistant) -> None:
    """Wait until the recorder has written the queued statistics."""
    await get_instance(hass).async_block_till_done()


async def async_solar_hourly_maps(
    hass: HomeAssistant, entry_ids: Iterable[str]
) -> list[object]:
    """Read each configured provider's hourly Wh map without filling gaps."""
    results: list[object] = []
    for entry_id in dict.fromkeys(entry_ids):
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None:
            results.append({})
            continue
        try:
            integration = await async_get_integration(hass, entry.domain)
            platform = await integration.async_get_platform("energy")
            forecast = await platform.async_get_solar_forecast(hass, entry_id)
        except IntegrationNotFound, ImportError, AttributeError, HomeAssistantError:
            results.append({})
            continue
        results.append(forecast.get("wh_hours", {}) if forecast else {})
    return results
