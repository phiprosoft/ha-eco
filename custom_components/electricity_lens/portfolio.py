"""Bounded multi-device scheduling and PV-backed storage scenarios."""

from __future__ import annotations

import math
import statistics
from collections.abc import Mapping
from typing import NamedTuple, TypedDict, cast

from .planning import (
    InputError,
    validated_integer,
    validated_number,
    validated_series,
)

MAX_PORTFOLIO_SLOTS = 192
_MAX_DEVICES = 8
_MAX_DEVICE_ID_LENGTH = 64


class PortfolioRun(TypedDict):
    """One combined schedule and its energy flows."""

    cost: float
    grid_kwh: float
    solar_kwh: float
    battery_charge_kwh: float
    battery_discharge_kwh: float
    battery_loss_kwh: float
    final_soc_kwh: float | None
    starts: dict[str, int]
    battery_strategy: str | None
    battery_discharge_slots: list[float] | None
    peak_device_power_kw: float
    limit_excess_kwh: float


class PortfolioSimulation(TypedDict):
    """A bounded portfolio recommendation and the user-supplied reference."""

    slot_minutes: int
    best: PortfolioRun | None
    reference: PortfolioRun
    saving: float | None
    evaluated_schedules: int
    search: str


_Device = tuple[str, list[float], int, int, int]
_Storage = tuple[float, float, float, float, float, float]


class _RunContext(NamedTuple):
    devices: list[_Device]
    prices: list[float]
    surplus: list[float]
    feed_in: float
    slot_hours: float
    storage: _Storage | None
    max_device_power_kw: float | None


def _devices(raw: object, slot_count: int) -> list[_Device]:
    if not isinstance(raw, list):
        raise InputError("Supply between 1 and 8 devices")
    items = cast(list[object], raw)
    if not 1 <= len(items) <= _MAX_DEVICES:
        raise InputError("Supply between 1 and 8 devices")
    devices: list[_Device] = []
    device_ids: set[str] = set()
    for raw_device in items:
        if not isinstance(raw_device, Mapping):
            raise InputError("Each device must be an object")
        device = cast(Mapping[str, object], raw_device)
        device_id = device.get("id")
        if (
            not isinstance(device_id, str)
            or not device_id.strip()
            or len(device_id) > _MAX_DEVICE_ID_LENGTH
        ):
            raise InputError("Each device needs a short unique ID")
        if device_id in device_ids:
            raise InputError("Device IDs must be unique")
        device_ids.add(device_id)
        raw_profile = validated_series(
            device.get("profile"), minimum=0, max_slots=slot_count
        )
        if any(value is None for value in raw_profile):
            raise InputError("Device load profiles must be complete")
        profile = [value for value in raw_profile if value is not None]
        if not profile or sum(profile) <= 0:
            raise InputError("Each device profile must use energy")
        earliest = validated_integer(
            device.get("earliest_slot", 0), minimum=0, maximum=slot_count - 1
        )
        latest = validated_integer(
            device.get("latest_slot", slot_count), minimum=1, maximum=slot_count
        )
        reference = validated_integer(
            device.get("reference_start_slot", earliest),
            minimum=0,
            maximum=slot_count - 1,
        )
        last_start = latest - len(profile)
        if earliest > last_start:
            raise InputError("Device operating window is shorter than its profile")
        if not earliest <= reference <= last_start:
            raise InputError("Reference start is outside the device operating window")
        devices.append((device_id, profile, earliest, last_start, reference))
    return devices


def _storage(raw: object) -> _Storage | None:
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise InputError("Storage must be an object")
    config = cast(Mapping[str, object], raw)
    capacity = validated_number(config.get("capacity_kwh"), minimum=0.001)
    initial = validated_number(
        config.get("initial_soc_kwh"), minimum=0, maximum=capacity
    )
    reserve = validated_number(
        config.get("reserve_kwh", 0), minimum=0, maximum=capacity
    )
    charge_power = validated_number(config.get("charge_power_kw"), minimum=0.001)
    discharge_power = validated_number(config.get("discharge_power_kw"), minimum=0.001)
    efficiency = validated_number(
        config.get("round_trip_efficiency"), minimum=0.5, maximum=1
    )
    if reserve > initial:
        raise InputError("Storage reserve cannot exceed initial state of charge")
    return capacity, initial, reserve, charge_power, discharge_power, efficiency


def _power_metrics(context: _RunContext, loads: list[float]) -> tuple[float, float]:
    peak = max(loads) / context.slot_hours
    excess = (
        sum(
            max(0.0, load - context.max_device_power_kw * context.slot_hours)
            for load in loads
        )
        if context.max_device_power_kw is not None
        else 0.0
    )
    return peak, excess


def _run(
    context: _RunContext,
    starts: tuple[int, ...],
    *,
    minimum_discharge_price: float | None = None,
) -> PortfolioRun:
    devices = context.devices
    prices = context.prices
    surplus = context.surplus
    feed_in = context.feed_in
    slot_hours = context.slot_hours
    storage = context.storage
    loads = [0.0] * len(prices)
    for (_, profile, _, _, _), start in zip(devices, starts, strict=True):
        for offset, energy in enumerate(profile):
            loads[start + offset] += energy
    peak_device_power, limit_excess = _power_metrics(context, loads)

    grid = solar = charge = discharge = losses = cost = 0.0
    final_soc: float | None = None
    discharge_slots: list[float] | None = None
    if storage is None:
        for demand, available_solar, price in zip(loads, surplus, prices, strict=True):
            pv_used = min(demand, available_solar)
            solar += pv_used
            grid_energy = demand - pv_used
            grid += grid_energy
            cost += grid_energy * price + pv_used * feed_in
    else:
        capacity, initial, reserve, charge_power, discharge_power, efficiency = storage
        charge_efficiency = math.sqrt(efficiency)
        discharge_efficiency = math.sqrt(efficiency)
        state = initial
        discharge_slots = []
        for demand, available_solar, price in zip(loads, surplus, prices, strict=True):
            pv_used = min(demand, available_solar)
            remaining = demand - pv_used
            excess = available_solar - pv_used
            solar += pv_used
            cost += pv_used * feed_in

            charge_input = min(
                excess,
                charge_power * slot_hours,
                max(0.0, capacity - state) / charge_efficiency,
            )
            stored = charge_input * charge_efficiency
            state += stored
            charge += charge_input
            solar += charge_input
            losses += charge_input - stored
            cost += charge_input * feed_in

            available_from_storage = max(0.0, state - reserve)
            delivered = min(
                remaining,
                discharge_power * slot_hours,
                available_from_storage * discharge_efficiency,
            )
            if minimum_discharge_price is not None and price < minimum_discharge_price:
                delivered = 0.0
            discharge_slots.append(delivered)
            removed = delivered / discharge_efficiency
            state -= removed
            discharge += delivered
            losses += removed - delivered
            grid_energy = remaining - delivered
            grid += grid_energy
            cost += grid_energy * price
        final_soc = state
        # Value both gains and losses of stored energy at the same assumed
        # replacement cost, so a full battery at the horizon is not discarded.
        cost += (initial - final_soc) / charge_efficiency * feed_in

    return {
        "cost": cost,
        "grid_kwh": grid,
        "solar_kwh": solar,
        "battery_charge_kwh": charge,
        "battery_discharge_kwh": discharge,
        "battery_loss_kwh": losses,
        "final_soc_kwh": final_soc,
        "battery_strategy": (
            None
            if storage is None
            else "price_threshold"
            if minimum_discharge_price is not None
            else "self_consumption"
        ),
        "battery_discharge_slots": discharge_slots,
        "peak_device_power_kw": peak_device_power,
        "limit_excess_kwh": limit_excess,
        "starts": {
            device[0]: start for device, start in zip(devices, starts, strict=True)
        },
    }


def _best_dispatch(context: _RunContext, starts: tuple[int, ...]) -> PortfolioRun:
    immediate = _run(context, starts)
    if context.storage is None:
        return immediate
    deferred = _run(
        context,
        starts,
        minimum_discharge_price=statistics.median(context.prices),
    )
    return deferred if deferred["cost"] < immediate["cost"] else immediate


def _score(run: PortfolioRun) -> tuple[float, float]:
    """First reduce excess load, then reduce cost within the same excess."""
    return (round(run["limit_excess_kwh"], 10), run["cost"])


def simulate_portfolio(data: Mapping[str, object]) -> PortfolioSimulation:
    """Compare a bounded multi-device schedule with its supplied reference.

    Prices, available PV surplus, and device profiles are energy per 15- or
    60-minute slot. Each device must run once, contiguously, inside its allowed
    start window. The optimizer uses deterministic coordinate descent, so the
    result is a recommendation rather than a global-optimum guarantee.

    Optional storage charges only from remaining PV surplus. For each device
    schedule, compare immediate self-consumption with a strategy that holds
    energy when the price is below the median forecast price. The cheaper
    scenario is selected. Round-trip losses, power limits, capacity and
    reserve are simulated. This heuristic does not guarantee optimal battery
    dispatch. No device or battery is controlled. Missing prices or surplus
    make the complete scenario unavailable rather than being treated as zero.

    Raises:
        InputError: The scenario is malformed, incomplete, or exceeds bounds.
    """
    minutes = validated_integer(data.get("slot_minutes"), minimum=15, maximum=60)
    if minutes not in (15, 60):
        raise InputError("Expected 15- or 60-minute intervals")
    slot_hours = minutes / 60
    raw_prices = validated_series(data.get("prices"), max_slots=MAX_PORTFOLIO_SLOTS)
    if any(value is None for value in raw_prices):
        raise InputError("Complete tariff coverage is required")
    prices = [value for value in raw_prices if value is not None]
    slot_count = len(prices)
    has_surplus = "surplus" in data
    grid_only = data.get("grid_only", False)
    if not isinstance(grid_only, bool) or (not has_surplus and not grid_only):
        raise InputError("Supply PV surplus or explicitly select grid-only")
    if has_surplus and grid_only:
        raise InputError("Choose PV surplus or grid-only, not both")
    raw_surplus = (
        validated_series(data["surplus"], minimum=0, max_slots=MAX_PORTFOLIO_SLOTS)
        if has_surplus
        else [0.0] * slot_count
    )
    if len(raw_surplus) != slot_count or any(value is None for value in raw_surplus):
        raise InputError("Complete and equally sized surplus coverage is required")
    surplus = [value for value in raw_surplus if value is not None]
    feed_in = validated_number(data.get("feed_in", 0))
    devices = _devices(data.get("devices"), slot_count)
    storage = _storage(data.get("storage"))
    max_device_power = (
        validated_number(data["max_device_power_kw"], minimum=0.001)
        if "max_device_power_kw" in data
        else None
    )
    context = _RunContext(
        devices, prices, surplus, feed_in, slot_hours, storage, max_device_power
    )

    reference_starts = tuple(device[4] for device in devices)
    evaluated: dict[tuple[int, ...], PortfolioRun] = {}

    def evaluate(starts: tuple[int, ...]) -> PortfolioRun:
        if starts not in evaluated:
            evaluated[starts] = _best_dispatch(context, starts)
        return evaluated[starts]

    best_run = evaluate(reference_starts)
    seeds = dict.fromkeys(
        (
            reference_starts,
            tuple(device[2] for device in devices),
            tuple(device[3] for device in devices),
        )
    )
    for seed in seeds:
        current_starts = seed
        current_run = evaluate(seed)
        for _ in range(4):
            changed = False
            for index, (_, _, earliest, last_start, _) in enumerate(devices):
                selected = current_starts
                selected_run = current_run
                for candidate in range(earliest, last_start + 1):
                    trial = (
                        *current_starts[:index],
                        candidate,
                        *current_starts[index + 1 :],
                    )
                    trial_run = evaluate(trial)
                    if _score(trial_run) < _score(selected_run):
                        selected, selected_run = trial, trial_run
                if selected != current_starts:
                    current_starts, current_run = selected, selected_run
                    changed = True
            if not changed:
                break
        if _score(current_run) < _score(best_run):
            best_run = current_run

    reference = _run(context, reference_starts)
    feasible = best_run["limit_excess_kwh"] <= 1e-9
    return {
        "slot_minutes": minutes,
        "best": best_run if feasible else None,
        "reference": reference,
        "saving": reference["cost"] - best_run["cost"]
        if feasible and reference["limit_excess_kwh"] <= 1e-9
        else None,
        "evaluated_schedules": len(evaluated),
        "search": "coordinate_descent",
    }
