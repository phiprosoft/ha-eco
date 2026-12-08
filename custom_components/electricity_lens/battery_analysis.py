"""Battery energy accounting with explicit capacity and storage assumptions."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TypedDict, cast

from .planning import InputError

DAYS = 28


class BatteryAnalysis(TypedDict):
    """Observed energy on matched days and optional full-period estimates."""

    matched_days: int
    coverage_percent: float
    charge_kwh: float | None
    discharge_kwh: float | None
    balance_kwh: float | None
    throughput_kwh: float | None
    discharge_charge_percent: float | None
    equivalent_cycles: float | None
    annual_cycle_scenario: float | None
    stored_delta_kwh: float | None
    estimated_loss_kwh: float | None
    balanced_efficiency_percent: float | None
    capacity_kwh: float | None
    annual_net_saving: float | None
    simple_payback_years: float | None
    saving_per_discharged_kwh: float | None


def _optional(
    data: Mapping[str, object], key: str, *, minimum: float, maximum: float = 1e9
) -> float | None:
    value = data.get(key)
    if value is None:
        return None
    if (
        isinstance(value, bool)
        or not isinstance(value, int | float)
        or not minimum <= value <= maximum
    ):
        raise InputError(f"Invalid {key}")
    return float(value)


def _daily(raw: object) -> list[float | None]:
    if not isinstance(raw, list):
        raise InputError("Expected 28 daily energy slots")
    values = cast(list[object], raw)
    if len(values) != DAYS:
        raise InputError("Expected 28 daily energy slots")
    return [
        float(value)
        if isinstance(value, int | float)
        and not isinstance(value, bool)
        and 0 <= value <= 1e9
        else None
        for value in values
    ]


def battery_analysis(data: Mapping[str, object]) -> BatteryAnalysis:
    """Summarize matched daily charge/discharge and optional battery scenarios.

    Energy totals describe only paired complete days. Equivalent full cycles
    divide discharged energy by user-entered usable capacity; these are not
    BMS cycle counts. A full-period loss estimate requires start/end SOC and
    usable capacity. Efficiency is only reported at equal SOC and with a
    nonnegative inferred loss. Meter boundaries and SOC accuracy matter.

    Period saving is an independently supplied net saving for the same 28
    days (before annual maintenance); no savings are inferred from throughput.

    Raises:
        InputError: Input lengths or scenario assumptions are invalid.
    """
    charged = _daily(data.get("charge"))
    discharged = _daily(data.get("discharge"))
    capacity = _optional(data, "capacity_kwh", minimum=0.001)
    start_soc = _optional(data, "start_soc", minimum=0, maximum=100)
    end_soc = _optional(data, "end_soc", minimum=0, maximum=100)
    saving = _optional(data, "period_saving", minimum=-1e9)
    investment = _optional(data, "investment", minimum=0)
    maintenance = _optional(data, "annual_cost", minimum=0) or 0
    pairs = [
        (charge, discharge)
        for charge, discharge in zip(charged, discharged, strict=True)
        if charge is not None and discharge is not None
    ]
    incoming = sum(charge for charge, _ in pairs) if pairs else None
    outgoing = sum(discharge for _, discharge in pairs) if pairs else None
    complete = len(pairs) == DAYS
    balance = (
        incoming - outgoing if incoming is not None and outgoing is not None else None
    )
    throughput = (
        incoming + outgoing if incoming is not None and outgoing is not None else None
    )
    ratio = (
        outgoing / incoming * 100
        if incoming is not None and incoming > 0 and outgoing is not None
        else None
    )
    cycles = outgoing / capacity if outgoing is not None and capacity else None
    delta = (
        (end_soc - start_soc) / 100 * capacity
        if capacity is not None and start_soc is not None and end_soc is not None
        else None
    )
    loss = (
        balance - delta
        if complete and balance is not None and delta is not None
        else None
    )
    # Inconsistent meter/SOC boundaries can yield negative apparent losses.
    if loss is not None and loss < 0:
        loss = None
    efficiency = ratio if loss is not None and delta == 0 else None
    annual = saving * 365 / DAYS - maintenance if saving is not None else None
    return {
        "matched_days": len(pairs),
        "coverage_percent": len(pairs) / DAYS * 100,
        "charge_kwh": incoming,
        "discharge_kwh": outgoing,
        "balance_kwh": balance,
        "throughput_kwh": throughput,
        "discharge_charge_percent": ratio,
        "equivalent_cycles": cycles,
        "annual_cycle_scenario": cycles * 365 / DAYS
        if complete and cycles is not None
        else None,
        "stored_delta_kwh": delta,
        "estimated_loss_kwh": loss,
        "balanced_efficiency_percent": efficiency,
        "capacity_kwh": capacity,
        "annual_net_saving": annual,
        "simple_payback_years": investment / annual
        if investment is not None and annual is not None and annual > 0
        else None,
        "saving_per_discharged_kwh": saving / outgoing
        if complete and saving is not None and outgoing is not None and outgoing > 0
        else None,
    }
