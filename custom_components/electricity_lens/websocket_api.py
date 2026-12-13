"""Websocket command that tells the cards which figures exist.

The cards show figures by area, such as the household's costs or a device's
solar share, and need not know where they are kept: the integration's own
statistics for what it computes, the energy dashboard's statistics for what
Home Assistant already records, such as a device's consumption.
"""

from __future__ import annotations

import json
import math
from datetime import timedelta
from typing import Any, cast

import probatio
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .analytics import (
    HISTORY_DAYS,
    Analytics,
    analyze,
    analyze_ratio,
    daily_totals,
    hourly_totals,
)
from .battery_analysis import battery_analysis
from .calculation import (
    AREA_HOUSEHOLD,
    AREA_OTHER,
    GRID_CHEAP_SAVING,
    GRID_COST,
    GRID_FEED_IN,
    GRID_HOURS,
    GRID_IMPORT_COST,
    GRID_STANDING_CHARGE,
    LEVEL_CHEAP,
    LEVEL_EXPENSIVE,
    effective_meters,
)
from .const import CATEGORY_HEAT_PUMP, CATEGORY_PV, DOMAIN
from .coordinator import (
    CATEGORY_FIGURES,
    UNCOMPARED_FIGURES,
    ElectricityLensCoordinator,
    computed_hourly_query,
    restore_computed_zeros,
)
from .forecast_inputs import (
    forecast_inputs,
    forecast_interval_inputs,
    nordpool_inputs,
    solar_estimate,
)
from .long_term import MIN_HISTORY_DAYS, long_term_forecast
from .models import CategoryConfig
from .operation import analyze_operation, analyze_power_operation
from .planning import (
    InputError,
    economics,
    emissions,
    schedule,
    schedule_intervals,
    tariffs,
)
from .portfolio import simulate_portfolio
from .profiles import validate_profile
from .references import compare_reference, match_reference, reference_catalog
from .sources import (
    Battery,
    EnergyInterfaceError,
    EnergySetup,
    SolarSource,
    async_get_energy_setup,
    async_hourly_changes,
    async_power_changes,
    async_solar_hourly_maps,
    battery_area_id,
    category_statistic_id,
    device_area,
    device_identity,
    household_statistic_id,
    saving_statistic_id,
    solar_area_id,
)
from .weather_model import MAX_HISTORY_DAYS, weather_estimate


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register the websocket command."""
    websocket_api.async_register_command(hass, ws_figures)  # pyright: ignore[reportUnknownMemberType]
    websocket_api.async_register_command(hass, ws_analytics)  # pyright: ignore[reportUnknownMemberType]
    websocket_api.async_register_command(hass, ws_weather_history)  # pyright: ignore[reportUnknownMemberType]
    websocket_api.async_register_command(hass, ws_decision)  # pyright: ignore[reportUnknownMemberType]
    websocket_api.async_register_command(hass, ws_profile)  # pyright: ignore[reportUnknownMemberType]
    websocket_api.async_register_command(hass, ws_operation)  # pyright: ignore[reportUnknownMemberType]
    websocket_api.async_register_command(hass, ws_reference_match)  # pyright: ignore[reportUnknownMemberType]
    websocket_api.async_register_command(hass, ws_pv_forecast)  # pyright: ignore[reportUnknownMemberType]


@websocket_api.websocket_command({probatio.Required("type"): f"{DOMAIN}/figures"})  # pyright: ignore[reportPrivateImportUsage, reportUnknownMemberType]
@websocket_api.async_response  # pyright: ignore[reportPrivateImportUsage]
async def ws_figures(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,  # pyright: ignore[reportPrivateImportUsage]
    msg: dict[str, Any],
) -> None:
    """Send the areas, their names, and the statistics of each figure."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_loaded", "Electricity Lens is not loaded")
        return
    coordinator: ElectricityLensCoordinator = entries[0].runtime_data
    try:
        figures = await async_figures(hass, coordinator)
    except EnergyInterfaceError as err:
        connection.send_error(msg["id"], "energy_interface", str(err))
        return
    connection.send_result(msg["id"], figures)


async def async_figures(
    hass: HomeAssistant,
    coordinator: ElectricityLensCoordinator,
    *,
    setup: EnergySetup | None = None,
) -> dict[str, Any]:
    """Return the areas with the statistics of each of their figures.

    Each figure is a list of statistics whose changes add up, for example the
    import meters of several grid connections. Consumers and the sources also
    name the energy dashboard's power sensors, for the power right now.
    """
    setup = setup or coordinator.setup or await async_get_energy_setup(hass)
    text = await coordinator.async_texts()
    # The levels the grid price has had: the start of each one's last hour.
    seen = coordinator.household_state.levels
    levels = [level for level in (LEVEL_CHEAP, LEVEL_EXPENSIVE) if level in seen]

    def household(area: str, **extra: list[str]) -> dict[str, list[str]]:
        statistics = {
            "solar": [household_statistic_id(f"{area}_solar")],
            "cost": [household_statistic_id(f"{area}_cost")],
            "solar_cost": [household_statistic_id(f"{area}_solar_cost")],
        }
        for level in levels:
            statistics[level] = [household_statistic_id(f"{area}_{level}")]
            statistics[f"{level}_cost"] = [
                household_statistic_id(f"{area}_{level}_cost")
            ]
        return {**extra, **statistics}

    def area(kind: str, area_id: str, name: str, **statistics: Any) -> dict[str, Any]:
        return {"id": area_id, "kind": kind, "name": name, "statistics": statistics}

    areas = [
        area(
            "household",
            AREA_HOUSEHOLD,
            text(AREA_HOUSEHOLD),
            **household(
                AREA_HOUSEHOLD,
                energy=[household_statistic_id(f"{AREA_HOUSEHOLD}_energy")],
                # The hours, and those of each level, beside its grid power.
                hours=[household_statistic_id(GRID_HOURS)],
                **{
                    f"{level}_hours": [household_statistic_id(f"grid_{level}_hours")]
                    for level in levels
                },
            ),
        ),
        area(
            "grid",
            "grid",
            text("area_grid"),
            energy=[grid.import_stat for grid in setup.grids if grid.import_stat],
            export=[grid.export_stat for grid in setup.grids if grid.export_stat],
            cost=[household_statistic_id(GRID_COST)],
            import_cost=[household_statistic_id(GRID_IMPORT_COST)],
            feed_in=[household_statistic_id(GRID_FEED_IN)],
            standing_charge=[household_statistic_id(GRID_STANDING_CHARGE)],
            **(
                {"cheap_saving": [household_statistic_id(GRID_CHEAP_SAVING)]}
                if levels
                else {}
            ),
        ),
    ]
    categories: dict[str, list[tuple[str, CategoryConfig]]] = {}
    for subentry_id, config in coordinator.configs.items():
        categories.setdefault(config.category, []).append((subentry_id, config))
    if setup.solar:
        solar: dict[str, Any] = {
            "energy": list(setup.solar),
            "self_used": [household_statistic_id(f"{AREA_HOUSEHOLD}_solar")],
        }
        if pv_entries := categories.get(CATEGORY_PV):
            pv_config = pv_entries[0][1]
            solar["saving"] = [saving_statistic_id(CATEGORY_PV, pv_config.system_id)]
            if setup.batteries:
                # The battery's part of the PV plant's saving.
                solar["battery_saving"] = [
                    category_statistic_id(
                        CATEGORY_PV, "battery_saving", pv_config.system_id
                    )
                ]
        areas.append(
            {
                **area("solar", "solar", text("area_solar"), **solar),
                "forecast": bool(setup.forecasts),
                "investment": bool(pv_entries)
                and bool(pv_entries[0][1].total_investment),
            }
        )
        solar_sources = setup.solar_sources or tuple(
            SolarSource(statistic) for statistic in setup.solar
        )
        if len(solar_sources) > 1:
            source_names = [
                source.name
                or (
                    state.name
                    if (state := hass.states.get(source.stat)) is not None
                    else source.stat
                )
                for source in solar_sources
            ]
            for source, display_name in zip(solar_sources, source_names, strict=True):
                label = display_name
                if source_names.count(display_name) > 1:
                    label = f"{display_name} · {source.stat}"
                areas.append(
                    area(
                        "solar",
                        solar_area_id(source),
                        label,
                        energy=[source.stat],
                    )
                )
    parents = {device.stat: device.included_in for device in setup.devices}
    power = {device.stat: device.power for device in setup.devices if device.power}
    for category, entries in categories.items():
        if category == CATEGORY_PV:
            continue
        for subentry_id, config in entries:
            meters = effective_meters(config.meters, parents)
            devices = [device_area(meter) for meter in meters]
            area_id = f"{category}_{config.system_id}" if config.system_id else category
            areas.append(
                {
                    "power": [power[meter] for meter in meters if meter in power],
                    **area(
                        "category",
                        area_id,
                        coordinator.config_entry.subentries[subentry_id].title,
                        energy=meters,
                        solar=[
                            household_statistic_id(f"{device}_solar")
                            for device in devices
                        ],
                        cost=[
                            household_statistic_id(f"{device}_cost")
                            for device in devices
                        ],
                        solar_cost=[
                            household_statistic_id(f"{device}_solar_cost")
                            for device in devices
                        ],
                        **{
                            key: [
                                household_statistic_id(f"{device}_{key}")
                                for device in devices
                            ]
                            for level in levels
                            for key in (level, f"{level}_cost")
                        },
                        **(
                            {
                                "saving": [
                                    saving_statistic_id(category, config.system_id)
                                ],
                                **{
                                    figure: [
                                        category_statistic_id(
                                            category, figure, config.system_id
                                        )
                                    ]
                                    for figure in CATEGORY_FIGURES[category]
                                },
                            }
                            if config.is_compared
                            else {
                                figure: [
                                    category_statistic_id(
                                        category, figure, config.system_id
                                    )
                                ]
                                for figure in UNCOMPARED_FIGURES[category]
                            }
                        ),
                        **(
                            {"heat_meters": list(config.heat_meters)}
                            if config.heat_meters
                            else {}
                        ),
                    ),
                    "investment": bool(config.investment),
                }
            )
    # Only top-level devices add up to the household, beside "Other".
    top_level = set(effective_meters(parents, parents))
    paired_heat: dict[str, tuple[str, bool, str | None]] = {}
    for _, hp_config in categories.get(CATEGORY_HEAT_PUMP, []):
        hp_meters = effective_meters(hp_config.meters, parents)
        if len(hp_config.heat_meters) == len(hp_meters) > 1:
            paired_heat.update(
                {
                    meter: (heat_meter, hp_config.is_compared, hp_config.system_id)
                    for meter, heat_meter in zip(
                        hp_meters, hp_config.heat_meters, strict=True
                    )
                }
            )

    def heat_figures(device: str) -> dict[str, list[str]]:
        """Return a heat pump device's heat, and with a comparison its saving."""
        if device not in paired_heat:
            return {}
        heat_meter, heat_compared, system_id = paired_heat[device]
        figures = {"heat": [heat_meter]}
        if heat_compared:
            for name in ("saving", "alternative_cost", "solar_saving"):
                figures[name] = [
                    category_statistic_id(
                        CATEGORY_HEAT_PUMP,
                        f"{device_area(device)}_{name}",
                        system_id,
                    )
                ]
        return figures

    areas.extend(
        {
            **area(
                "device",
                device_area(device.stat),
                coordinator.device_name(device),
                **household(device_area(device.stat), energy=[device.stat]),
                **heat_figures(device.stat),
            ),
            "top_level": device.stat in top_level,
            "power": [device.power] if device.power else [],
        }
        for device in setup.devices
    )
    areas.append(
        area(
            "other",
            AREA_OTHER,
            text(AREA_OTHER),
            **household(
                AREA_OTHER, energy=[household_statistic_id(f"{AREA_OTHER}_energy")]
            ),
        )
    )
    return {
        "calculating": coordinator.household_state.computing_past
        or any(result.calculating for result in coordinator.data.categories.values()),
        "progress": coordinator.progress(),
        "levels": {level: seen.get(level) for level in (LEVEL_CHEAP, LEVEL_EXPENSIVE)},
        "areas": areas,
        "analytics_areas": _analytics_catalog(
            areas,
            [
                (
                    battery,
                    battery.name
                    or (
                        state.name
                        if (state := hass.states.get(battery.charge_stat))
                        else battery.charge_stat
                    ),
                )
                for battery in setup.batteries
            ],
        ),
        "economic_profiles": _economic_profiles(coordinator),
        # The sensors of the power right now: the grid's positive while
        # importing, the batteries' positive while discharging.
        "power": {
            "grid": list(setup.grid_power),
            "solar": list(setup.solar_power),
            "battery": list(setup.battery_power),
        },
    }


def _economic_profiles(coordinator: ElectricityLensCoordinator) -> list[dict[str, Any]]:
    """Offer existing investments and supported yearly savings as scenario inputs."""
    profiles: list[dict[str, Any]] = []
    for subentry_id, config in coordinator.configs.items():
        if not config.is_compared:
            continue
        result = coordinator.data.categories.get(subentry_id)
        annual_saving = None
        source = None
        basis_days = None
        if result is not None and not result.calculating:
            if result.per_year is not None and math.isfinite(result.per_year):
                annual_saving = result.per_year
                source = "full_history"
            elif result.projected_per_year is not None and math.isfinite(
                result.projected_per_year
            ):
                annual_saving = result.projected_per_year
                source = "annualized"
                basis_days = result.projection_days
        investment = config.total_investment
        status = (
            "calculating"
            if result is not None and result.calculating
            else "investment_missing"
            if investment is None
            else "history_missing"
            if annual_saving is None
            else "ready"
        )
        profiles.append(
            {
                "id": subentry_id,
                "name": coordinator.config_entry.subentries[subentry_id].title,
                "investment": investment,
                "annual_saving": annual_saving,
                "source": source,
                "basis_days": basis_days,
                "status": status,
            }
        )
    return profiles


# Additive quantities are summed; efficiency metrics use ratios of sums.
_ANALYTICS_FIGURES = frozenset(
    {
        "energy",
        "cost",
        "heat",
        "export",
        "saving",
        "import_cost",
        "cheap_saving",
        "distance",
        "charge",
        "discharge",
        "battery_saving",
    }
)

# Numerator, denominator, scale. The battery ratio is not round-trip efficiency:
# energy stored at the beginning and end of the period can differ.
_ANALYTICS_RATIOS: dict[str, tuple[str, str, float]] = {
    "cop": ("heat", "energy", 1.0),
    "cost_per_kwh": ("cost", "energy", 1.0),
    "heat_price": ("cost", "heat", 1.0),
    "kwh_per_100km": ("energy", "distance", 100.0),
    "cost_per_100km": ("cost", "distance", 100.0),
    "solar_share": ("solar", "energy", 100.0),
    "battery_throughput_ratio": ("discharge", "charge", 100.0),
}


def _analytics_catalog(
    areas: list[dict[str, Any]], batteries: list[tuple[Battery, str]]
) -> list[dict[str, Any]]:
    """Expose supported analysis figures without changing the existing areas."""
    result: list[dict[str, Any]] = []
    for area in areas:
        stats: dict[str, list[str]] = area["statistics"]
        available = [
            figure for figure in sorted(_ANALYTICS_FIGURES) if stats.get(figure)
        ]
        available.extend(
            figure
            for figure, (top, bottom, _) in _ANALYTICS_RATIOS.items()
            if stats.get(top) and stats.get(bottom)
        )
        if available:
            result.append(
                {
                    "id": area["id"],
                    "name": area["name"],
                    "kind": area["kind"],
                    "figures": available,
                }
            )
    if batteries:
        result.append(
            {
                "id": "battery",
                "name": "battery",
                "kind": "battery",
                "figures": ["charge", "discharge", "battery_throughput_ratio"],
            }
        )
    if len(batteries) > 1:
        names = [name for _, name in batteries]
        for battery, display_name in batteries:
            label = display_name
            if names.count(display_name) > 1:
                label = f"{display_name} · {battery.charge_stat}"
            result.append(
                {
                    "id": battery_area_id(battery),
                    "name": label,
                    "kind": "battery",
                    "figures": ["charge", "discharge", "battery_throughput_ratio"],
                }
            )
    return result


def analytics_selection(
    coordinator: ElectricityLensCoordinator,
    figures: dict[str, Any],
    area_id: str,
    figure: str,
) -> tuple[list[str], list[str], float] | None:
    """Resolve the additive sources or ratio sources of a supported figure."""
    areas: list[dict[str, Any]] = figures["areas"]
    statistics: dict[str, list[str]] = {}
    for area in areas:
        if area["id"] == area_id:
            statistics = area["statistics"]
            break
    if coordinator.setup is not None:
        if area_id == "battery":
            statistics = {
                "charge": [
                    battery.charge_stat for battery in coordinator.setup.batteries
                ],
                "discharge": [
                    battery.discharge_stat for battery in coordinator.setup.batteries
                ],
            }
        elif battery := next(
            (
                candidate
                for candidate in coordinator.setup.batteries
                if battery_area_id(candidate) == area_id
            ),
            None,
        ):
            statistics = {
                "charge": [battery.charge_stat],
                "discharge": [battery.discharge_stat],
            }
    ratio = _ANALYTICS_RATIOS.get(figure)
    ids = statistics.get(ratio[0] if ratio else figure, [])
    denominator_ids = statistics.get(ratio[1], []) if ratio else []
    if not ids or (not denominator_ids if ratio else figure not in _ANALYTICS_FIGURES):
        return None
    return ids, denominator_ids, ratio[2] if ratio else 1.0


async def async_read_analytics(
    hass: HomeAssistant,
    ids: list[str],
    denominator_ids: list[str],
    start: float,
    end: float,
    *,
    scale: float,
    coordinator: ElectricityLensCoordinator,
    long_term_days: int | None = None,
) -> Analytics:
    """Read each unique statistic once and calculate a read-only forecast."""
    results = await async_read_analytics_batch(
        hass,
        {"result": (ids, denominator_ids, scale)},
        start,
        end,
        coordinator=coordinator,
        long_term_days=long_term_days,
    )
    return results["result"]


async def async_read_analytics_batch(
    hass: HomeAssistant,
    selections: dict[str, tuple[list[str], list[str], float]],
    start: float,
    end: float,
    *,
    coordinator: ElectricityLensCoordinator | None = None,
    long_term_days: int | None = None,
) -> dict[str, Analytics]:
    """Calculate several figures from one read of their unique statistics."""
    tariff_saving_id = household_statistic_id(GRID_CHEAP_SAVING)
    grid_hours_id = household_statistic_id(GRID_HOURS)
    needs_tariff_coverage = any(
        ids == [tariff_saving_id] and not denominator_ids
        for ids, denominator_ids, _scale in selections.values()
    )
    all_ids = list(
        dict.fromkeys(
            statistic_id
            for ids, denominator_ids, _scale in selections.values()
            for statistic_id in [*ids, *denominator_ids]
        )
    )
    if needs_tariff_coverage and grid_hours_id not in all_ids:
        all_ids.append(grid_hours_id)
    if not all_ids:
        return {}
    query_ids, evidence = computed_hourly_query(all_ids, coordinator)
    rows = await async_hourly_changes(hass, query_ids, start, end)
    restore_computed_zeros(rows, evidence, tariff_saving=needs_tariff_coverage)
    results: dict[str, Analytics] = {}
    for key, (ids, denominator_ids, scale) in selections.items():
        if ids == [tariff_saving_id] and not denominator_ids:
            savings = rows.get(tariff_saving_id, {})
            calculated_hours = rows.get(grid_hours_id, {})
            numerator = [
                savings.get(hour, 0.0) if calculated_hours.get(hour) == 1.0 else None
                for hour in (
                    start + index * 3600
                    for index in range((long_term_days or HISTORY_DAYS) * 24)
                )
            ]
        else:
            numerator = hourly_totals(rows, ids, start, long_term_days or HISTORY_DAYS)
        analysis_start = -HISTORY_DAYS * 24
        recent_numerator = numerator[analysis_start:]
        daily = daily_totals(numerator)
        long_term = long_term_forecast(daily) if long_term_days is not None else None
        long_term_unavailable_reason = (
            "history"
            if long_term_days is not None
            and not all(
                any(
                    start <= hour < start + 24 * 3600
                    for hour in rows.get(statistic_id, {})
                )
                for statistic_id in ids
            )
            else "coverage"
            if long_term_days is not None and long_term is None
            else None
        )
        results[key] = (
            analyze_ratio(
                recent_numerator,
                hourly_totals(rows, denominator_ids, start)[analysis_start:],
                scale=scale,
            )
            if denominator_ids
            else analyze(recent_numerator)
        )
        results[key]["long_term"] = long_term
        results[key]["long_term_unavailable_reason"] = long_term_unavailable_reason
    return results


@websocket_api.websocket_command(  # pyright: ignore[reportPrivateImportUsage, reportUnknownMemberType]
    {
        probatio.Required("type"): f"{DOMAIN}/analytics",
        probatio.Required("area"): str,
        probatio.Required("figure"): str,
        probatio.Optional("reference"): str,
        probatio.Optional("budget"): str,
        probatio.Optional("quantity"): str,
        probatio.Optional("long_term"): bool,
    }
)
@websocket_api.async_response  # pyright: ignore[reportPrivateImportUsage]
async def ws_analytics(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,  # pyright: ignore[reportPrivateImportUsage]
    msg: dict[str, Any],
) -> None:
    """Return read-only historical benchmarks and a seven-day forecast."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_loaded", "HA Eco is not loaded")
        return
    coordinator: ElectricityLensCoordinator = entries[0].runtime_data
    try:
        figures = await async_figures(hass, coordinator)
    except EnergyInterfaceError as err:
        connection.send_error(msg["id"], "energy_interface", str(err))
        return
    figure: str = msg["figure"]
    selection = analytics_selection(coordinator, figures, msg["area"], figure)
    if selection is None:
        connection.send_error(msg["id"], "unknown_figure", "Unsupported area or figure")
        return
    ids, denominator_ids, scale = selection
    ratio = bool(denominator_ids)
    reference: float | None = None
    long_term = bool(msg.get("long_term", False))
    if "reference" in msg:
        try:
            reference = float(msg["reference"])
        except ValueError:
            reference = None
        if reference is None or not math.isfinite(reference):
            connection.send_error(msg["id"], "invalid_reference", "Expected a number")
            return
    budget = quantity = None
    try:
        if long_term and ratio:
            raise ValueError(
                "Long-term forecasts currently require an additive statistic"
            )
        if "budget" in msg:
            budget = float(msg["budget"])
            if (
                figure not in {"cost", "import_cost"}
                or not math.isfinite(budget)
                or budget < 0
            ):
                raise ValueError("Invalid 30-day cost budget")
        if "quantity" in msg:
            quantity = float(msg["quantity"])
            if ratio or not math.isfinite(quantity) or quantity <= 0:
                raise ValueError("Invalid reference quantity")
    except ValueError as err:
        connection.send_error(msg["id"], "invalid_input", str(err))
        return
    if figures["calculating"]:
        connection.send_error(msg["id"], "calculating", "Statistics are being computed")
        return
    end = dt_util.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    query_start = end - timedelta(days=MIN_HISTORY_DAYS if long_term else HISTORY_DAYS)
    result = await async_read_analytics(
        hass,
        ids,
        denominator_ids,
        query_start.timestamp(),
        end.timestamp(),
        scale=scale,
        coordinator=coordinator,
        long_term_days=MIN_HISTORY_DAYS if long_term else None,
    )
    recent = result["recent_week"]
    projected = result["scenario_30_days"]
    normalized = recent / quantity if recent is not None and quantity else None
    if normalized is not None and not math.isfinite(normalized):
        normalized = None
    compared = normalized if quantity else recent
    connection.send_result(
        msg["id"],
        {
            **result,
            "area": msg["area"],
            "figure": msg["figure"],
            "history_start": (end - timedelta(days=HISTORY_DAYS)).isoformat(),
            "forecast_start": end.isoformat(),
            "model": "weekday_ratio" if ratio else "weekday_mean",
            "reference": reference,
            "reference_difference": compared - reference
            if compared is not None and reference is not None
            else None,
            "quantity": quantity,
            "normalized_week": normalized,
            "budget": budget,
            "budget_difference": projected - budget
            if budget is not None and projected is not None
            else None,
            "budget_exceeded": projected > budget
            if budget is not None and projected is not None
            else None,
            "currency": hass.config.currency,
        },
    )


@websocket_api.websocket_command(  # pyright: ignore[reportPrivateImportUsage, reportUnknownMemberType]
    {
        probatio.Required("type"): f"{DOMAIN}/weather_history",
        probatio.Required("area"): str,
        probatio.Required("figure"): str,
    }
)
@websocket_api.async_response  # pyright: ignore[reportPrivateImportUsage]
async def ws_weather_history(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,  # pyright: ignore[reportPrivateImportUsage]
    msg: dict[str, Any],
) -> None:
    """Return complete UTC daily energy inputs for longer weather windows."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_loaded", "HA Eco is not loaded")
        return
    coordinator: ElectricityLensCoordinator = entries[0].runtime_data
    try:
        figures = await async_figures(hass, coordinator)
    except EnergyInterfaceError as err:
        connection.send_error(msg["id"], "energy_interface", str(err))
        return
    selection = analytics_selection(coordinator, figures, msg["area"], msg["figure"])
    if selection is None or selection[1] or msg["figure"] not in {"energy", "heat"}:
        connection.send_error(
            msg["id"], "unsupported_figure", "Choose an energy or heating figure"
        )
        return
    if figures["calculating"]:
        connection.send_error(msg["id"], "calculating", "Statistics are being computed")
        return
    statistic_ids = selection[0]
    end = dt_util.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    start = end - timedelta(days=MAX_HISTORY_DAYS)
    query_ids, evidence = computed_hourly_query(statistic_ids, coordinator)
    rows = await async_hourly_changes(
        hass, query_ids, start.timestamp(), end.timestamp()
    )
    restore_computed_zeros(rows, evidence)
    daily: list[float | None] = []
    for day in range(MAX_HISTORY_DAYS):
        total = 0.0
        complete = True
        for offset in range(24):
            hour = start.timestamp() + (day * 24 + offset) * 3600
            values = [
                rows.get(statistic_id, {}).get(hour) for statistic_id in statistic_ids
            ]
            if any(value is None or not math.isfinite(value) for value in values):
                complete = False
                break
            total += sum(value for value in values if value is not None)
        daily.append(total if complete and math.isfinite(total) else None)
    connection.send_result(
        msg["id"],
        {
            "history_start": start.isoformat(),
            "forecast_start": end.isoformat(),
            "expected_days": MAX_HISTORY_DAYS,
            "complete_days": sum(value is not None for value in daily),
            "daily_demand": daily,
        },
    )


_DECISIONS = {
    "schedule": schedule,
    "schedule_intervals": schedule_intervals,
    "simulate_portfolio": simulate_portfolio,
    "economics": economics,
    "tariffs": tariffs,
    "emissions": emissions,
    "forecast_inputs": forecast_inputs,
    "forecast_interval_inputs": forecast_interval_inputs,
    "nordpool_inputs": nordpool_inputs,
    "weather_estimate": weather_estimate,
    "battery_analysis": battery_analysis,
    "reference_catalog": reference_catalog,
    "match_reference": match_reference,
    "compare_reference": compare_reference,
}
_MAX_DECISION_PAYLOAD = 128_000


@websocket_api.websocket_command(  # pyright: ignore[reportPrivateImportUsage, reportUnknownMemberType]
    {
        probatio.Required("type"): f"{DOMAIN}/decision",
        probatio.Required("mode"): str,
        probatio.Required("payload"): str,
    }
)
@websocket_api.async_response  # pyright: ignore[reportPrivateImportUsage]
async def ws_decision(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,  # pyright: ignore[reportPrivateImportUsage]
    msg: dict[str, Any],
) -> None:
    """Evaluate an explicitly supplied local scenario without changing any state."""
    handler = _DECISIONS.get(msg["mode"])
    payload: str = msg["payload"]
    if handler is None or len(payload) > _MAX_DECISION_PAYLOAD:
        connection.send_error(msg["id"], "invalid_input", "Unsupported scenario")
        return
    try:
        raw = json.loads(payload)
        if not isinstance(raw, dict):
            raise InputError("Expected a JSON object")
        inputs = cast(dict[str, object], raw)
        if msg["mode"] == "simulate_portfolio":
            result = await hass.async_add_executor_job(simulate_portfolio, inputs)
        else:
            result = handler(inputs)
    except (ValueError, RecursionError) as err:
        connection.send_error(msg["id"], "invalid_input", str(err))
        return
    connection.send_result(
        msg["id"], {"result": result, "currency": hass.config.currency}
    )


@websocket_api.websocket_command(  # pyright: ignore[reportPrivateImportUsage, reportUnknownMemberType]
    {
        probatio.Required("type"): f"{DOMAIN}/profile",
        probatio.Required("area"): str,
        probatio.Required("figure"): str,
        probatio.Required("action"): str,
        probatio.Optional("payload"): str,
    }
)
@websocket_api.async_response  # pyright: ignore[reportPrivateImportUsage]
async def ws_profile(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,  # pyright: ignore[reportPrivateImportUsage]
    msg: dict[str, Any],
) -> None:
    """Read or manage a saved benchmark profile; only administrators may edit."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_loaded", "HA Eco is not loaded")
        return
    coordinator: ElectricityLensCoordinator = entries[0].runtime_data
    action: str = msg["action"]
    area: str = msg["area"]
    figure: str = msg["figure"]
    if (
        action not in {"get", "save", "delete"}
        or not area
        or not figure
        or ":" in area
        or ":" in figure
        or len(area) > 300
        or len(figure) > 100
    ):
        connection.send_error(msg["id"], "invalid_input", "Invalid profile request")
        return
    key = f"{area}:{figure}"
    if action == "get":
        connection.send_result(msg["id"], await coordinator.profiles.async_get(key))
        return
    if not connection.user.is_admin:
        connection.send_error(msg["id"], "unauthorized", "Administrator required")
        return
    if action == "delete":
        await coordinator.profiles.async_delete(key)
        connection.send_result(msg["id"], None)
        return
    await _async_save_profile(hass, connection, msg, coordinator, key)


async def _async_save_profile(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,  # pyright: ignore[reportPrivateImportUsage]
    msg: dict[str, Any],
    coordinator: ElectricityLensCoordinator,
    key: str,
) -> None:
    area: str = msg["area"]
    figure: str = msg["figure"]
    try:
        figures = await async_figures(hass, coordinator)
    except EnergyInterfaceError as err:
        connection.send_error(msg["id"], "energy_interface", str(err))
        return
    selection = analytics_selection(coordinator, figures, area, figure)
    if selection is None:
        connection.send_error(msg["id"], "unknown_figure", "Unsupported area or figure")
        return
    try:
        payload: str = msg.get("payload", "")
        if len(payload) > 4096:
            raise ValueError("Profile is too large")
        raw = json.loads(payload)
        if not isinstance(raw, dict):
            raise ValueError("Expected a JSON object")
        profile = validate_profile(
            cast(dict[str, object], raw),
            additive=not selection[1],
            allows_budget=figure in {"cost", "import_cost"},
        )
        await coordinator.profiles.async_put(key, profile)
    except (ValueError, RecursionError) as err:
        connection.send_error(msg["id"], "invalid_input", str(err))
        return
    connection.send_result(msg["id"], profile)


@websocket_api.websocket_command(  # pyright: ignore[reportPrivateImportUsage, reportUnknownMemberType]
    {
        probatio.Required("type"): f"{DOMAIN}/operation",
        probatio.Required("area"): str,
        probatio.Required("threshold"): str,
    }
)
@websocket_api.async_response  # pyright: ignore[reportPrivateImportUsage]
async def ws_operation(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,  # pyright: ignore[reportPrivateImportUsage]
    msg: dict[str, Any],
) -> None:
    """Analyze bounded operating periods from power or hourly statistics."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_loaded", "HA Eco is not loaded")
        return
    coordinator: ElectricityLensCoordinator = entries[0].runtime_data
    try:
        threshold = float(msg["threshold"])
        if not math.isfinite(threshold) or not 0 < threshold <= 1e6:
            raise ValueError("Invalid operating threshold")
        setup = coordinator.setup or await async_get_energy_setup(hass)
    except ValueError as err:
        connection.send_error(msg["id"], "invalid_input", str(err))
        return
    except EnergyInterfaceError as err:
        connection.send_error(msg["id"], "energy_interface", str(err))
        return
    device = next(
        (device for device in setup.devices if device_area(device.stat) == msg["area"]),
        None,
    )
    if device is None:
        connection.send_error(msg["id"], "unknown_device", "Unknown individual device")
        return
    power_start = None
    if device.power:
        end = dt_util.utcnow()
        power_start = end - timedelta(days=7)
        samples = await async_power_changes(
            hass, device.power, power_start.timestamp(), end.timestamp()
        )
    else:
        samples = []
    power_result = None
    if len(samples) >= 2:
        try:
            power_result = analyze_power_operation(samples, threshold)
        except ValueError:
            power_result = None
    if (
        power_result is not None
        and power_result["valid_hours"] > 0
        and power_start is not None
    ):
        # Coverage is relative to the requested seven-day window, including
        # unobserved time before the first and after the last sample.
        power_result["hours"] = 7 * 24
        result = power_result
        method = "power_sensor"
        history_start = power_start
    else:
        end = dt_util.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        start = end - timedelta(days=HISTORY_DAYS)
        rows = await async_hourly_changes(
            hass, [device.stat], start.timestamp(), end.timestamp()
        )
        result = analyze_operation(
            hourly_totals(rows, [device.stat], start.timestamp()), threshold
        )
        method = "hourly_statistics"
        history_start = start
    connection.send_result(
        msg["id"],
        {
            **result,
            "history_start": history_start.isoformat(),
            "threshold_watts": threshold,
            "method": method,
        },
    )


@websocket_api.websocket_command(  # pyright: ignore[reportPrivateImportUsage, reportUnknownMemberType]
    {
        probatio.Required("type"): f"{DOMAIN}/reference_match",
        probatio.Required("area"): str,
    }
)
@websocket_api.async_response  # pyright: ignore[reportPrivateImportUsage]
async def ws_reference_match(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,  # pyright: ignore[reportPrivateImportUsage]
    msg: dict[str, Any],
) -> None:
    """Suggest a catalogue reference using the configured meter's registry device."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_loaded", "HA Eco is not loaded")
        return
    coordinator: ElectricityLensCoordinator = entries[0].runtime_data
    try:
        setup = coordinator.setup or await async_get_energy_setup(hass)
    except EnergyInterfaceError as err:
        connection.send_error(msg["id"], "energy_interface", str(err))
        return
    devices = [item for item in setup.devices if device_area(item.stat) == msg["area"]]
    if not devices:
        connection.send_error(msg["id"], "unknown_device", "Unknown individual device")
        return
    if len(devices) != 1:
        connection.send_error(msg["id"], "ambiguous_device", "Ambiguous device area")
        return
    identity = device_identity(hass, devices[0].stat)
    try:
        matched = match_reference(
            {"brand": identity[0], "model": identity[1]} if identity else {}
        )
    except InputError:
        matched = {"reference": None, "candidates": 0}
    connection.send_result(
        msg["id"], {**matched, "identity_available": identity is not None}
    )


@websocket_api.websocket_command(  # pyright: ignore[reportPrivateImportUsage, reportUnknownMemberType]
    {
        probatio.Required("type"): f"{DOMAIN}/pv_forecast",
        probatio.Required("start"): str,
        probatio.Required("hours"): str,
        probatio.Required("base_load"): str,
    }
)
@websocket_api.async_response  # pyright: ignore[reportPrivateImportUsage]
async def ws_pv_forecast(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,  # pyright: ignore[reportPrivateImportUsage]
    msg: dict[str, Any],
) -> None:
    """Estimate surplus using configured solar providers and an explicit base load."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_loaded", "HA Eco is not loaded")
        return
    coordinator: ElectricityLensCoordinator = entries[0].runtime_data
    try:
        hours = int(msg["hours"])
        base_load = float(msg["base_load"])
        # Validate before accessing forecast providers.
        solar_estimate([{}], start=msg["start"], hours=hours, base_load_watts=base_load)
        setup = coordinator.setup or await async_get_energy_setup(hass)
        maps = await async_solar_hourly_maps(hass, setup.forecasts)
        result = solar_estimate(
            maps, start=msg["start"], hours=hours, base_load_watts=base_load
        )
    except ValueError as err:
        connection.send_error(msg["id"], "invalid_input", str(err))
        return
    except EnergyInterfaceError as err:
        connection.send_error(msg["id"], "energy_interface", str(err))
        return
    connection.send_result(msg["id"], result)
