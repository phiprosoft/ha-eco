"""Align explicitly selected forecast attributes to complete UTC hours."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import TypedDict, cast

from .planning import MAX_HOURS, MAX_QUARTER_HOURS, InputError, validated_number

MAX_ROWS = 1000


class ForecastInputs(TypedDict):
    """Aligned price and optional surplus forecasts for energy planning."""

    start: str
    prices: list[float | None]
    surplus: list[float | None] | None
    price_hours: int
    surplus_hours: int | None


def _hour(value: object, *, minutes: int = 60) -> datetime:
    if not isinstance(value, str):
        raise InputError("Expected an ISO timestamp with UTC offset")
    try:
        moment = datetime.fromisoformat(value)
        if moment.utcoffset() is None:
            raise ValueError("Missing UTC offset")
        moment = moment.astimezone(UTC)
    except (ValueError, OverflowError) as err:
        raise InputError("Invalid forecast timestamp") from err
    if moment.minute % minutes or moment.second or moment.microsecond:
        raise InputError(
            "Expected a complete UTC hour"
            if minutes == 60
            else "Expected a complete UTC quarter-hour"
        )
    return moment


def _aligned(
    raw: object,
    slots: dict[datetime, int],
    *,
    scale: float,
    nonnegative: bool,
    minutes: int = 60,
    timestamp_field: object = None,
    value_field: object = None,
) -> list[float | None]:
    if isinstance(raw, dict):
        mapping = cast(dict[object, object], raw)
        if len(mapping) > MAX_ROWS:
            raise InputError("Too many forecast values")
        rows = list(mapping.items())
    elif isinstance(raw, list) and minutes == 15:
        if (
            not isinstance(timestamp_field, str)
            or not isinstance(value_field, str)
            or not 1 <= len(timestamp_field) <= 100
            or not 1 <= len(value_field) <= 100
        ):
            raise InputError("Select timestamp and value fields for forecast lists")
        records = cast(list[object], raw)
        if len(records) > MAX_ROWS:
            raise InputError("Too many forecast values")
        rows = [
            (row.get(timestamp_field), row.get(value_field))
            for item in records
            if isinstance(item, dict)
            for row in [cast(dict[object, object], item)]
        ]
    else:
        raise InputError("Expected an object mapping timestamps to numbers")
    result: list[float | None] = [None] * len(slots)
    seen: set[int] = set()
    for key, value in rows:
        try:
            index = slots.get(_hour(key, minutes=minutes))
        except InputError:
            continue
        if index is None:
            continue
        if index in seen:
            result[index] = None
            continue
        seen.add(index)
        if isinstance(value, bool) or not isinstance(value, int | float):
            continue
        if not -1e9 <= value <= 1e9 or (nonnegative and value < 0):
            continue
        result[index] = float(value) * scale
    return result


def _slots(start_value: object, hours: object) -> tuple[datetime, dict[datetime, int]]:
    start = _hour(start_value)
    if (
        isinstance(hours, bool)
        or not isinstance(hours, int)
        or not 1 <= hours <= MAX_HOURS
    ):
        raise InputError("Expected 1 to 168 whole forecast hours")
    try:
        slots = {start + timedelta(hours=index): index for index in range(hours)}
    except OverflowError as err:
        raise InputError("Forecast horizon outside supported dates") from err
    return start, slots


def forecast_inputs(data: Mapping[str, object]) -> ForecastInputs:
    """Normalize timestamped prices and optional predicted surplus.

    Prices must be in currency/kWh or cents/kWh, surplus in kWh or Wh.
    The caller selects the units. PV generation is not interchangeable with
    surplus. Duplicate or missing hours are unavailable, never interpolated.

    Raises:
        InputError: The horizon, start, units or mapping format is invalid.
    """
    start, slots = _slots(data.get("start"), data.get("hours", 48))
    price_unit = data.get("price_unit", "currency")
    surplus_unit = data.get("surplus_unit", "kWh")
    if price_unit not in ("currency", "cent") or surplus_unit not in ("kWh", "Wh"):
        raise InputError("Unsupported forecast unit")
    prices = _aligned(
        data.get("prices"),
        slots,
        scale=0.01 if price_unit == "cent" else 1,
        nonnegative=False,
    )
    surplus = (
        _aligned(
            data["surplus"],
            slots,
            scale=0.001 if surplus_unit == "Wh" else 1,
            nonnegative=True,
        )
        if "surplus" in data
        else None
    )
    return {
        "start": start.isoformat(),
        "prices": prices,
        "surplus": surplus,
        "price_hours": sum(value is not None for value in prices),
        "surplus_hours": sum(value is not None for value in surplus)
        if surplus is not None
        else None,
    }


class IntervalForecastInputs(TypedDict):
    """Quarter-hourly prices and optional surplus aligned to UTC slots."""

    start: str
    prices: list[float | None]
    surplus: list[float | None] | None
    price_slots: int
    surplus_slots: int | None


class NordpoolInputs(TypedDict):
    """One area's Nord Pool rates aligned to 15-minute slots."""

    start: str
    area: str
    prices: list[float | None]
    price_slots: int


def nordpool_inputs(data: Mapping[str, object]) -> NordpoolInputs:
    """Normalize an explicitly selected Nord Pool action response area.

    Prices from ``nordpool.get_prices_for_date`` are currency/MWh. Each
    interval must state aligned start and end times and be 15 or 60 minutes.
    An hourly rate applies to its four constituent quarter-hours. Duplicate,
    overlapping, invalid and missing intervals remain unavailable. Spot rates
    are multiplied by an explicit factor and an additive per-kWh fee
    is then applied. The caller must model their contract and taxes.

    Raises:
        InputError: The horizon, area, tariff adjustment or response is invalid.
    """
    start = _hour(data.get("start"), minutes=15)
    count = data.get("slots", 96)
    if (
        isinstance(count, bool)
        or not isinstance(count, int)
        or not 1 <= count <= MAX_QUARTER_HOURS
    ):
        raise InputError("Expected 1 to 672 forecast intervals")
    area = data.get("area")
    response = data.get("response")
    if not isinstance(area, str) or not area or not isinstance(response, dict):
        raise InputError("Select one Nord Pool area from the response")
    areas = cast(dict[object, object], response)
    raw_rows = areas.get(area)
    if not isinstance(raw_rows, list):
        raise InputError("Selected Nord Pool area is unavailable")
    rows = cast(list[object], raw_rows)
    if len(rows) > MAX_ROWS:
        raise InputError("Too many forecast values")
    fee = validated_number(data.get("per_kwh_fee", 0))
    multiplier = validated_number(
        data.get("price_multiplier", 1), minimum=0, maximum=10
    )
    try:
        slots = {start + timedelta(minutes=15 * index): index for index in range(count)}
    except OverflowError as err:
        raise InputError("Forecast horizon outside supported dates") from err
    prices: list[float | None] = [None] * count
    seen: set[int] = set()
    for raw_row in rows:
        if not isinstance(raw_row, dict):
            continue
        row = cast(dict[object, object], raw_row)
        try:
            first = _hour(row.get("start"), minutes=15)
            end = _hour(row.get("end"), minutes=15)
        except InputError:
            continue
        duration = end - first
        if duration not in (timedelta(minutes=15), timedelta(hours=1)):
            continue
        raw_price = row.get("price")
        rate = None
        if (
            not isinstance(raw_price, bool)
            and isinstance(raw_price, int | float)
            and -1e9 <= raw_price <= 1e9
        ):
            rate = float(raw_price) / 1000 * multiplier + fee
        for offset in range(int(duration.total_seconds() // 900)):
            index = slots.get(first + timedelta(minutes=15 * offset))
            if index is None:
                continue
            if index in seen:
                prices[index] = None
            else:
                seen.add(index)
                prices[index] = rate
    return {
        "start": start.isoformat(),
        "area": area,
        "prices": prices,
        "price_slots": sum(price is not None for price in prices),
    }


def forecast_interval_inputs(data: Mapping[str, object]) -> IntervalForecastInputs:
    """Align explicit 15-minute forecast values without interpolation.

    Surplus values represent energy per interval, not instantaneous power.
    Duplicates, missing values and timestamps off the UTC grid are unavailable.

    Raises:
        InputError: The start, horizon, units or mapping format is invalid.
    """
    start = _hour(data.get("start"), minutes=15)
    count = data.get("slots", 96)
    if (
        isinstance(count, bool)
        or not isinstance(count, int)
        or not 1 <= count <= MAX_QUARTER_HOURS
    ):
        raise InputError("Expected 1 to 672 forecast intervals")
    try:
        slots = {start + timedelta(minutes=15 * index): index for index in range(count)}
    except OverflowError as err:
        raise InputError("Forecast horizon outside supported dates") from err
    price_unit = data.get("price_unit", "currency")
    surplus_unit = data.get("surplus_unit", "kWh")
    if price_unit not in ("currency", "cent") or surplus_unit not in ("kWh", "Wh"):
        raise InputError("Unsupported forecast unit")
    prices = _aligned(
        data.get("prices"),
        slots,
        scale=0.01 if price_unit == "cent" else 1,
        nonnegative=False,
        minutes=15,
        timestamp_field=data.get("price_timestamp_field"),
        value_field=data.get("price_value_field"),
    )
    has_generation = "generation" in data
    has_demand = "base_demand" in data
    if has_generation != has_demand:
        raise InputError("Supply both solar generation and base demand forecasts")
    if "surplus" in data and has_generation:
        raise InputError("Choose surplus or generation and base demand")
    surplus = (
        _aligned(
            data["surplus"],
            slots,
            scale=0.001 if surplus_unit == "Wh" else 1,
            nonnegative=True,
            minutes=15,
            timestamp_field=data.get("surplus_timestamp_field"),
            value_field=data.get("surplus_value_field"),
        )
        if "surplus" in data
        else None
    )
    if has_generation:
        generation_unit = data.get("generation_unit", "kWh")
        demand_unit = data.get("base_demand_unit", "kWh")
        if generation_unit not in ("kWh", "Wh") or demand_unit not in ("kWh", "Wh"):
            raise InputError("Unsupported forecast unit")
        generation = _aligned(
            data["generation"],
            slots,
            scale=0.001 if generation_unit == "Wh" else 1,
            nonnegative=True,
            minutes=15,
            timestamp_field=data.get("generation_timestamp_field"),
            value_field=data.get("generation_value_field"),
        )
        demand = _aligned(
            data["base_demand"],
            slots,
            scale=0.001 if demand_unit == "Wh" else 1,
            nonnegative=True,
            minutes=15,
            timestamp_field=data.get("base_demand_timestamp_field"),
            value_field=data.get("base_demand_value_field"),
        )
        surplus = [
            max(0.0, pv - load) if pv is not None and load is not None else None
            for pv, load in zip(generation, demand, strict=True)
        ]
    return {
        "start": start.isoformat(),
        "prices": prices,
        "surplus": surplus,
        "price_slots": sum(value is not None for value in prices),
        "surplus_slots": sum(value is not None for value in surplus)
        if surplus is not None
        else None,
    }


class SolarEstimate(TypedDict):
    """Gross production and illustrative surplus after a constant base load."""

    start: str
    generation: list[float | None]
    surplus: dict[str, float]
    complete_hours: int


def solar_estimate(
    forecasts: Sequence[object], *, start: str, hours: int, base_load_watts: float
) -> SolarEstimate:
    """Combine configured PV forecasts only where every source has a value.

    The base load excludes the planned device. Batteries, curtailment and
    other flexible loads are not simulated. No missing forecast is zero.

    Raises:
        InputError: The horizon, base load or forecast format is invalid.
    """
    if not math.isfinite(base_load_watts) or not 0 <= base_load_watts <= 1e6:
        raise InputError("Invalid assumed base load")
    beginning, slots = _slots(start, hours)
    if not forecasts:
        raise InputError("No solar forecasts configured")
    aligned = [_aligned(raw, slots, scale=0.001, nonnegative=True) for raw in forecasts]
    generation: list[float | None] = []
    surplus: dict[str, float] = {}
    for moment, index in slots.items():
        values = [series[index] for series in aligned]
        if any(value is None for value in values):
            generation.append(None)
            continue
        gross = sum(value for value in values if value is not None)
        generation.append(gross)
        surplus[moment.isoformat()] = max(0.0, gross - base_load_watts / 1000)
    return {
        "start": beginning.isoformat(),
        "generation": generation,
        "surplus": surplus,
        "complete_hours": len(surplus),
    }
