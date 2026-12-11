"""Read-only Home Assistant actions for scheduled energy reports."""

from __future__ import annotations

import math
from datetime import timedelta
from typing import Any

import probatio
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import (
    ElectricityLensCoordinator,
    computed_hourly_query,
    restore_computed_zeros,
)
from .reports import (
    aggregate_report,
    compare_daily_anomalies,
    new_sustained_anomalies,
    report_csv,
    report_windows,
)
from .sources import async_hourly_changes
from .websocket_api import analytics_selection, async_figures

_REPORT_UNITS = {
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
    "solar_share": "%",
    "battery_throughput_ratio": "%",
}


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register the response-only report action."""

    async def report(call: ServiceCall) -> dict[str, Any]:
        entries = hass.config_entries.async_loaded_entries(DOMAIN)
        if not entries:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="not_loaded"
            )
        coordinator: ElectricityLensCoordinator = entries[0].runtime_data
        period = str(call.data["period"])
        if period not in ("day", "week", "month", "year"):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_report_period"
            )
        windows = report_windows(period, dt_util.now())
        current_start, current_end, previous_start = windows
        figures = await async_figures(hass, coordinator)
        area = str(call.data["area"])
        figure = str(call.data["figure"])
        selection = analytics_selection(coordinator, figures, area, figure)
        if selection is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_report_selection"
            )
        ids, denominator_ids, scale = selection
        context_start = current_start - timedelta(days=3)
        anomaly_start = context_start - timedelta(days=8 * 7)
        read_start = min(previous_start, anomaly_start)
        query_ids, evidence = computed_hourly_query(
            [*ids, *denominator_ids], coordinator
        )
        rows = await async_hourly_changes(
            hass, query_ids, read_start.timestamp(), current_end.timestamp()
        )
        restore_computed_zeros(
            rows, evidence, tariff_saving=area == "grid" and figure == "cheap_saving"
        )
        current = aggregate_report(
            rows,
            ids,
            current_start,
            current_end,
            denominator_ids=denominator_ids,
            scale=scale,
        )
        previous = aggregate_report(
            rows,
            ids,
            previous_start,
            current_start,
            denominator_ids=denominator_ids,
            scale=scale,
        )
        anomaly_history = aggregate_report(
            rows,
            ids,
            anomaly_start,
            current_start,
            denominator_ids=denominator_ids,
            scale=scale,
        )
        anomalies = compare_daily_anomalies(anomaly_history["daily"], current["daily"])
        anomalies["new_sustained_runs"] = new_sustained_anomalies(
            anomaly_history["daily"], current["daily"], current_start.date()
        )
        change = None
        if current["total"] is not None and previous["total"] not in (None, 0):
            percent_change = (
                (current["total"] - previous["total"]) / abs(previous["total"]) * 100
            )
            if math.isfinite(percent_change):
                change = round(percent_change, 1)
        profile = (
            await coordinator.profiles.async_get(f"{area}:{figure}")
            if figure in {"cost", "import_cost"}
            else None
        )
        budget_30_day = profile["budget"] if profile is not None else None
        budget = (
            budget_30_day * current["expected_days"] / 30
            if budget_30_day is not None
            else None
        )
        if budget is not None and not math.isfinite(budget):
            budget = None
        budget_exceeded = (
            current["total"] > budget
            if current["total"] is not None and budget is not None
            else None
        )
        return {
            "report_id": f"{area}:{figure}:{period}:{current_start.date().isoformat()}",
            "area": area,
            "figure": figure,
            "period": period,
            "unit": _REPORT_UNITS.get(figure, "").format(currency=hass.config.currency),
            "current": {
                "start": current_start.isoformat(),
                "end": current_end.isoformat(),
                **current,
            },
            "previous": {
                "start": previous_start.isoformat(),
                "end": current_start.isoformat(),
                **previous,
            },
            "anomalies": anomalies,
            "csv": report_csv(current, previous),
            "change_percent": change,
            "budget_30_day": budget_30_day,
            "budget": budget,
            "budget_exceeded": budget_exceeded,
        }

    hass.services.async_register(  # pyright: ignore[reportUnknownMemberType]
        DOMAIN,
        "report",
        report,
        schema=probatio.Schema(
            {
                probatio.Required("area"): str,
                probatio.Required("figure"): str,
                probatio.Required("period"): str,
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
