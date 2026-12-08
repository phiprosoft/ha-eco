"""Identify bounded operating periods from hourly device energy statistics."""

from __future__ import annotations

import math
from collections.abc import Sequence
from statistics import mean, median
from typing import TypedDict


class OperatingPeriod(TypedDict):
    """A complete contiguous run of above-threshold hourly energy."""

    start_hour: int
    end_hour: int
    energy_kwh: float


class OperationAnalysis(TypedDict):
    """Observed operating periods, not verified appliance cycles."""

    hours: int
    valid_hours: int
    active_hours: int
    idle_hours: int
    excluded_periods: int
    periods: list[OperatingPeriod]
    average_energy_kwh: float | None
    median_energy_kwh: float | None
    average_duration_hours: float | None
    idle_average_watts: float | None


def analyze_operation(
    hours: Sequence[float | None], threshold_watts: float
) -> OperationAnalysis:
    """Find runs bracketed by observed idle hours.

    Each slot is energy in kWh over one hour; its average power in watts is
    1000 times that energy. Missing, negative, and non-finite readings censor
    a run. Runs touching the observation boundaries are excluded. Short
    cycles within an hour cannot be distinguished by this method.

    Raises:
        ValueError: The threshold is invalid.
    """
    if not math.isfinite(threshold_watts) or not 0 < threshold_watts <= 1e6:
        raise ValueError("Invalid operating threshold")
    threshold = threshold_watts / 1000
    periods: list[OperatingPeriod] = []
    idle: list[float] = []
    active = excluded = 0
    start: int | None = None
    energy = 0.0
    left_idle = False
    previous_idle = False
    for index, value in enumerate(hours):
        valid = value is not None and math.isfinite(value) and value >= 0
        if valid and value is not None and value >= threshold:
            active += 1
            if start is None:
                start = index
                energy = 0.0
                left_idle = previous_idle
            energy += value
            previous_idle = False
            continue
        right_idle = valid and value is not None
        if start is not None:
            if left_idle and right_idle and math.isfinite(energy):
                periods.append(
                    {"start_hour": start, "end_hour": index, "energy_kwh": energy}
                )
            else:
                excluded += 1
            start = None
        if right_idle and value is not None:
            idle.append(value)
        previous_idle = right_idle
    if start is not None:
        excluded += 1
    energies = [period["energy_kwh"] for period in periods]
    return {
        "hours": len(hours),
        "valid_hours": active + len(idle),
        "active_hours": active,
        "idle_hours": len(idle),
        "excluded_periods": excluded,
        "periods": periods,
        "average_energy_kwh": mean(energies) if energies else None,
        "median_energy_kwh": median(energies) if energies else None,
        "average_duration_hours": mean(
            period["end_hour"] - period["start_hour"] for period in periods
        )
        if periods
        else None,
        "idle_average_watts": mean(idle) * 1000 if idle else None,
    }
