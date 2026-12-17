"""Sensors for Electricity Lens."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfEnergy
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.entity_registry import RegistryEntryDisabler
from homeassistant.util import dt as dt_util

from .analytics import DAYS_PER_WEEK, HISTORY_DAYS
from .const import CATEGORY_PV, DOMAIN
from .coordinator import (
    AnalyticsSensorCache,
    ElectricityLensConfigEntry,
    ElectricityLensCoordinator,
)
from .entity import ElectricityLensEntity
from .models import CategoryResult
from .sources import EnergyInterfaceError, async_get_energy_setup, saving_statistic_id
from .websocket_api import (
    analytics_selection,
    async_figures,
    async_read_analytics_batch,
)

# Sensors only read the coordinator's data.
PARALLEL_UPDATES = 0
SCAN_INTERVAL = timedelta(hours=1)
_LOGGER = logging.getLogger(__name__)


def _analytics_cache(coordinator: ElectricityLensCoordinator) -> AnalyticsSensorCache:
    """Return the cache owned by this config entry's coordinator."""
    return coordinator.analytics_sensor_cache


@dataclass(frozen=True, kw_only=True)
class CategorySensorDescription(SensorEntityDescription):
    """Describes a sensor of one category."""

    value_fn: Callable[[CategoryResult], float | None]
    unit_fn: Callable[[str], str]
    attributes_fn: Callable[[CategoryResult], dict[str, Any]] | None = None


def _surplus(result: CategoryResult) -> dict[str, Any]:
    """Return how far the saving has gone beyond the investment."""
    if result.annual_return is None or result.payback is None:
        return {"surplus": None, "surplus_percent": None}
    return {
        "surplus": (result.saving or 0.0) - (result.investment or 0.0),
        "surplus_percent": result.payback - 100,
    }


def _projection(result: CategoryResult) -> dict[str, Any]:
    """Return the basis and data-quality context for an annualized estimate."""
    return {
        "basis_days": result.projection_days,
        "heat_estimated": result.heat_estimated,
    }


CATEGORY_SENSORS: tuple[CategorySensorDescription, ...] = (
    CategorySensorDescription(
        key="saving",
        translation_key="saving",
        device_class=SensorDeviceClass.MONETARY,
        # No state class: the saving's history is a statistic of the
        # integration's own, computed hour by hour and again after corrections.
        suggested_display_precision=2,
        value_fn=lambda result: result.saving,
        unit_fn=lambda currency: currency,
    ),
    CategorySensorDescription(
        key="payback",
        translation_key="payback",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda result: result.payback,
        unit_fn=lambda _: PERCENTAGE,
        attributes_fn=lambda result: {
            "investment": result.investment,
            "years_left": result.years_left,
        },
    ),
    CategorySensorDescription(
        key="annual_return",
        translation_key="annual_return",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda result: result.annual_return,
        unit_fn=lambda _: PERCENTAGE,
        attributes_fn=_surplus,
    ),
    CategorySensorDescription(
        key="saving_per_year",
        translation_key="saving_per_year",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda result: result.per_year,
        unit_fn=lambda currency: f"{currency}/a",
    ),
    CategorySensorDescription(
        key="projected_saving_per_year",
        translation_key="projected_saving_per_year",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda result: result.projected_per_year,
        unit_fn=lambda currency: f"{currency}/a",
        attributes_fn=_projection,
    ),
)

BALANCE_SENSOR = SensorEntityDescription(
    key="balance",
    translation_key="balance",
    device_class=SensorDeviceClass.MONETARY,
    state_class=SensorStateClass.TOTAL,
    suggested_display_precision=0,
)

# The solar forecast for the rest of today and for tomorrow over all forecasts
# of the energy dashboard, so that a gauge can show it.
FORECAST_SENSORS = (
    SensorEntityDescription(
        key="forecast_rest_today",
        translation_key="forecast_rest_today",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=1,
    ),
    SensorEntityDescription(
        key="forecast_tomorrow",
        translation_key="forecast_tomorrow",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=1,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ElectricityLensConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the overall balance and the sensors of each category."""
    coordinator = entry.runtime_data
    async_add_entities([BalanceSensor(coordinator, entry.entry_id)])
    # Up to 0.24.0 a sensor showed the whole day; the rest of the day replaced it.
    registry = er.async_get(hass)
    if old := registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_forecast_today"
    ):
        registry.async_remove(old)
    setup = await async_get_energy_setup(hass)
    coordinator.forecast_sensors = bool(setup.forecasts)
    if coordinator.forecast_sensors:
        async_add_entities(
            ForecastSensor(coordinator, description, entry.entry_id)
            for description in FORECAST_SENSORS
        )
    else:
        # The forecast was removed from the energy dashboard.
        for description in FORECAST_SENSORS:
            if forecast := registry.async_get_entity_id(
                "sensor", DOMAIN, f"{entry.entry_id}_{description.key}"
            ):
                registry.async_remove(forecast)
    for subentry_id, subentry in entry.subentries.items():
        config = coordinator.configs.get(subentry_id)
        if config is not None and not config.is_compared:
            # Without a comparison there is no saving to show. Its figures,
            # such as the heat, are statistics the cards read.
            for description in CATEGORY_SENSORS:
                if stale := registry.async_get_entity_id(
                    "sensor", DOMAIN, f"{subentry_id}_{description.key}"
                ):
                    registry.async_remove(stale)
            continue
        async_add_entities(
            [
                CategorySensor(
                    coordinator, description, subentry_id, subentry.subentry_type
                )
                for description in CATEGORY_SENSORS
            ],
            config_subentry_id=subentry_id,
        )
    figures = await async_figures(hass, coordinator, setup=setup)
    analytics_areas: list[dict[str, Any]] = figures["analytics_areas"]
    forecasts: list[AnalyticsSensor] = []
    category_forecasts: dict[str, list[AnalyticsSensor]] = {}
    category_devices = {
        (
            f"{config.category}_{config.system_id}"
            if config.system_id
            else config.category
        ): subentry_id
        for subentry_id, config in coordinator.configs.items()
    }
    if pv_device := next(
        (
            subentry_id
            for subentry_id, config in coordinator.configs.items()
            if config.category == CATEGORY_PV
        ),
        None,
    ):
        category_devices["solar"] = pv_device
    for area in analytics_areas:
        for figure in area["figures"]:
            if figure not in _ANALYTICS_UNITS:
                _LOGGER.warning("Skipping unsupported analytics sensor %s", figure)
                continue
            unique_id = f"{entry.entry_id}_analytics_{area['id']}_{figure}"
            if (
                area["id"] == "household"
                and figure in {"energy", "cost"}
                and (
                    entity_id := registry.async_get_entity_id(
                        "sensor", DOMAIN, unique_id
                    )
                )
            ):
                existing = registry.async_get(entity_id)
                if (
                    existing is not None
                    and existing.disabled_by == RegistryEntryDisabler.INTEGRATION
                ):
                    registry.async_update_entity(entity_id, disabled_by=None)
            device_id = category_devices.get(area["id"])
            sensor = AnalyticsSensor(
                coordinator,
                entry.entry_id,
                area_id=area["id"],
                area_name=area["name"],
                figure=figure,
                device_id=device_id,
                separate_device=area.get("kind") == "device"
                or (
                    area.get("kind") in {"solar", "battery"}
                    and area["id"] not in {"solar", "battery"}
                ),
            )
            if device_id is not None:
                category_forecasts.setdefault(device_id, []).append(sensor)
            else:
                forecasts.append(sensor)
    async_add_entities(forecasts)
    for subentry_id, sensors in category_forecasts.items():
        async_add_entities(sensors, config_subentry_id=subentry_id)


class BalanceSensor(ElectricityLensEntity, SensorEntity):  # pyright: ignore[reportIncompatibleVariableOverride]
    """All savings minus all investments."""

    # The card reads these. The recorder skips them, as the categories' attributes.
    _unrecorded_attributes = frozenset(
        {
            "saved",
            "invested",
            "per_year",
            "projected_per_year",
            "payback",
            "years_left",
            "progress",
        }
    )

    def __init__(self, coordinator: ElectricityLensCoordinator, entry_id: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, BALANCE_SENSOR, entry_id, "total")
        self._attr_native_unit_of_measurement = coordinator.hass.config.currency

    @property
    def native_value(self) -> float | None:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Return the balance, unknown while it would be misleading."""
        return self.coordinator.data.balance

    @property
    def extra_state_attributes(self) -> dict[str, Any]:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Return the sums behind the balance, and how far the past is computed."""
        data = self.coordinator.data
        return {
            "saved": data.saved,
            "invested": data.invested,
            "per_year": data.per_year,
            "projected_per_year": data.projected_per_year,
            "payback": data.payback,
            "years_left": data.years_left,
            "progress": self.coordinator.progress(),
        }


class ForecastSensor(ElectricityLensEntity, SensorEntity):  # pyright: ignore[reportIncompatibleVariableOverride]
    """The solar forecast of a day, over all forecasts of the energy dashboard."""

    def __init__(
        self,
        coordinator: ElectricityLensCoordinator,
        description: SensorEntityDescription,
        entry_id: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description, entry_id, "total")

    @property
    def native_value(self) -> float | None:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Return the forecast, unknown without one."""
        forecast = self.coordinator.forecast
        if forecast is None:
            return None
        return forecast[
            0 if self.entity_description.key == "forecast_rest_today" else 1
        ]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Return the best solar day of the last twelve months, the forecast's scale."""
        best = self.coordinator.best_solar_day
        return {
            "best_day": None if best is None else round(best, 1),
            "best_day_full_year": self.coordinator.best_solar_day_full_year,
        }


class CategorySensor(ElectricityLensEntity, SensorEntity):  # pyright: ignore[reportIncompatibleVariableOverride]
    """A figure of one category."""

    entity_description: CategorySensorDescription  # pyright: ignore[reportIncompatibleVariableOverride]
    # The card and the more-info dialog read these. They change rarely, and
    # their history is not interesting, so the recorder skips them.
    _unrecorded_attributes = frozenset(
        {
            "category",
            "calculating",
            "counting_since",
            "investment",
            "yearly_from",
            "basis_days",
            "price",
            "heating",
            "heat_estimated",
            "measured_heat_kwh",
            "estimated_heat_kwh",
            "historical_saving",
            "historical_since",
            "historical_method",
            "historical_estimated",
            "statistic_id",
            "balance",
            "years_left",
            "surplus",
            "surplus_percent",
            "battery",
        }
    )

    def __init__(
        self,
        coordinator: ElectricityLensCoordinator,
        description: CategorySensorDescription,
        subentry_id: str,
        category: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description, subentry_id, category)
        self._subentry_id = subentry_id
        self._category = category
        self._attr_native_unit_of_measurement = description.unit_fn(
            coordinator.hass.config.currency
        )

    @property
    def _result(self) -> CategoryResult | None:
        return self.coordinator.data.categories.get(self._subentry_id)

    @property
    def native_value(self) -> float | None:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Return the figure."""
        if (result := self._result) is None:
            return None
        return self.entity_description.value_fn(result)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Return since when the saving counts and the price it uses now."""
        if (result := self._result) is None:
            return None
        config = self.coordinator.configs[self._subentry_id]
        historical_until = config.historical_until
        if self.entity_description.key != "saving":
            attributes_fn = self.entity_description.attributes_fn
            return attributes_fn(result) if attributes_fn else None
        attributes: dict[str, Any] = {
            "category": self._category,
            "statistic_id": saving_statistic_id(self._category, config.system_id),
            "calculating": result.calculating,
            "counting_since": (
                result.counting_since.isoformat() if result.counting_since else None
            ),
            "investment": result.investment,
            "balance": result.balance,
            "yearly_from": result.yearly_from.isoformat()
            if result.yearly_from
            else None,
            "historical_saving": result.historical_saving,
            "historical_since": result.historical_since.isoformat()
            if result.historical_since
            else None,
            "historical_until": (
                dt_util.as_local(
                    dt_util.utc_from_timestamp(historical_until)
                ).isoformat()
                if historical_until is not None
                else None
            ),
            "historical_method": (
                (
                    "legacy_aggregate"
                    if "saving"
                    in self.coordinator.configs[self._subentry_id].historical_data
                    else (
                        "aggregate_energy_estimate_through_now"
                        if historical_until is not None
                        else "aggregate_energy_estimate"
                    )
                )
                if result.historical_since is not None
                else None
            ),
            "historical_estimated": (
                result.historical_estimated
                if result.historical_since is not None
                else None
            ),
        }
        if result.price is not None:
            attributes["price"] = result.price
        if result.heating is not None:
            attributes["heating"] = result.heating
            attributes["heat_estimated"] = result.heat_estimated
            attributes["measured_heat_kwh"] = result.measured_heat_kwh
            attributes["estimated_heat_kwh"] = result.estimated_heat_kwh
        if (battery := result.battery) is not None:
            # The battery's part of the PV plant's saving, with its own payback.
            attributes["battery"] = {
                "saving": battery.saving,
                "investment": battery.investment,
                "per_year": battery.per_year,
                "payback": battery.payback,
                "years_left": battery.years_left,
                "counting_since": battery.counting_since.isoformat(),
            }
        return attributes


# Forecasts are not measured energy, so these sensors have no state class.
# Disabled by default: even hundreds of devices add no recurring queries
# unless the user explicitly enables the corresponding entities.
_ANALYTICS_UNITS = {
    "energy": "kWh",
    "cost": "{currency}",
    "heat": "kWh",
    "export": "kWh",
    "saving": "{currency}",
    "import_cost": "{currency}",
    "cheap_saving": "{currency}",
    "distance": "km",
    "charge": "kWh",
    "discharge": "kWh",
    "battery_saving": "{currency}",
    "cop": "",
    "cost_per_kwh": "{currency}/kWh",
    "heat_price": "{currency}/kWh",
    "kwh_per_100km": "kWh/100 km",
    "cost_per_100km": "{currency}/100 km",
    "solar_share": PERCENTAGE,
    "battery_throughput_ratio": PERCENTAGE,
}
_ENERGY_TRANSLATIONS = {
    "solar": "production",
    "grid": "grid_import",
    "wallbox": "charged_energy",
    "heat_pump": "heating_energy",
}


class AnalyticsSensor(SensorEntity):
    """Optional read-only seven-day forecast for any supported analytics figure."""

    _attr_has_entity_name = True
    _attr_entity_registry_enabled_default = False
    _attr_should_poll = True
    _attr_native_value = None

    def __init__(
        self,
        coordinator: ElectricityLensCoordinator,
        entry_id: str,
        *,
        area_id: str,
        area_name: str,
        figure: str,
        device_id: str | None = None,
        separate_device: bool = False,
    ) -> None:
        """Register a stable entity without scheduling queries while disabled."""
        self._coordinator = coordinator
        self._area_id = area_id
        self._figure = figure
        self._attr_entity_registry_enabled_default = (
            area_id == "household"
            and figure
            in {
                "energy",
                "cost",
            }
        )
        self._attr_unique_id = f"{entry_id}_analytics_{area_id}_{figure}"
        key = (
            _ENERGY_TRANSLATIONS.get(area_id, figure) if figure == "energy" else figure
        )
        self.entity_description = SensorEntityDescription(
            key=f"analytics_{figure}",
            translation_key=f"analytics_{key}",
            suggested_display_precision=2,
        )
        if area_id != "battery":
            self._attr_translation_placeholders = {"area": area_name}
        if separate_device:
            self._attr_device_info = DeviceInfo(
                identifiers={(DOMAIN, f"{entry_id}_analytics_{area_id}")},
                entry_type=DeviceEntryType.SERVICE,
                name=area_name,
            )
        elif device_id is not None:
            self._attr_device_info = DeviceInfo(
                identifiers={(DOMAIN, device_id)},
                entry_type=DeviceEntryType.SERVICE,
            )
        else:
            self._attr_device_info = DeviceInfo(
                identifiers={(DOMAIN, entry_id)},
                entry_type=DeviceEntryType.SERVICE,
                translation_key="total",
            )
        self._attr_native_unit_of_measurement = (
            _ANALYTICS_UNITS[figure].format(currency=coordinator.hass.config.currency)
            or None
        )

    async def async_added_to_hass(self) -> None:
        """Include this enabled entity in the shared analytics refresh."""
        await super().async_added_to_hass()
        cache = _analytics_cache(self._coordinator)
        cache.entities[(self._area_id, self._figure)] = self
        cache.updated_at = None

    async def async_will_remove_from_hass(self) -> None:
        """Drop this entity from future shared analytics refreshes."""
        cache = _analytics_cache(self._coordinator)
        cache.entities.pop((self._area_id, self._figure), None)
        cache.updated_at = None
        await super().async_will_remove_from_hass()

    async def async_update(self) -> None:
        """Read this figure from the shared hourly analytics calculation."""
        self._attr_native_value = None
        self._attr_extra_state_attributes = {}
        coordinator = self._coordinator
        cache = _analytics_cache(coordinator)
        key = f"{self._area_id}:{self._figure}"
        now = dt_util.utcnow()
        end = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start = end - timedelta(days=HISTORY_DAYS)
        async with cache.lock:
            if (
                cache.updated_at is None
                or cache.updated_at.date() != now.date()
                or now - cache.updated_at >= SCAN_INTERVAL
            ):
                cache.results = {}
                try:
                    figures = await async_figures(coordinator.hass, coordinator)
                except EnergyInterfaceError:
                    cache.updated_at = now
                    return
                if figures["calculating"]:
                    cache.updated_at = now
                    return
                sensors = {
                    (self._area_id, self._figure): self,
                    **cache.entities,
                }
                selections: dict[str, tuple[list[str], list[str], float]] = {}
                for (area_id, figure), sensor in sensors.items():
                    selection = analytics_selection(
                        coordinator, figures, area_id, figure
                    )
                    if selection is None:
                        sensor._attr_native_value = None
                        sensor._attr_extra_state_attributes = {}
                        continue
                    selections[f"{area_id}:{figure}"] = selection
                cache.results = await async_read_analytics_batch(
                    coordinator.hass,
                    selections,
                    start.timestamp(),
                    end.timestamp(),
                    coordinator=coordinator,
                )
                cache.updated_at = now
            result = cache.results.get(key)
        if result is None:
            return
        out_of_range_dates = (
            [
                (start + timedelta(days=HISTORY_DAYS - DAYS_PER_WEEK + offset))
                .date()
                .isoformat()
                for offset in result["unusual_days"]
            ]
            if result["range_test_days"]
            else None
        )
        self._attr_native_value = result["next_week_total"]
        self._attr_extra_state_attributes = {
            "forecast_start": end.isoformat(),
            "coverage_percent": result["coverage_percent"],
            "backtest_days": result["backtest_days"],
            "mae": result["mae"],
            "rmse": result["rmse"],
            "bias": result["bias"],
            "range_test_days": result["range_test_days"],
            "range_test_hits": result["range_test_hits"],
            "range_test_percent": result["range_test_percent"],
            "forecast_interval_level_percent": result[
                "forecast_interval_level_percent"
            ],
            "forecast_interval_samples": result["forecast_interval_samples"],
            "forecast_low": result["forecast_low"],
            "forecast_high": result["forecast_high"],
            "interval_test_days": result["interval_test_days"],
            "interval_test_hits": result["interval_test_hits"],
            "interval_test_percent": result["interval_test_percent"],
            "out_of_range_dates": out_of_range_dates,
            "out_of_range_days": (
                len(out_of_range_dates) if out_of_range_dates is not None else None
            ),
            "has_out_of_range_days": (
                bool(out_of_range_dates) if out_of_range_dates is not None else None
            ),
            "recent_week": result["recent_week"],
            "previous_week": result["previous_week"],
            "change_percent": result["change_percent"],
            "scenario_30_days": result["scenario_30_days"],
            "scenario_365_days": result["scenario_365_days"],
            "adaptive": result["adaptive"],
        }
        if self._figure in {"cost", "import_cost"}:
            profile = await coordinator.profiles.async_get(
                f"{self._area_id}:{self._figure}"
            )
            budget = profile["budget"] if profile is not None else None
            projected = result["scenario_30_days"]
            self._attr_extra_state_attributes.update(
                {
                    "budget": budget,
                    "budget_exceeded": (
                        projected > budget
                        if projected is not None and budget is not None
                        else None
                    ),
                }
            )
