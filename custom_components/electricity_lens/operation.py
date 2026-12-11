"""Identify bounded operating periods from hourly device energy statistics."""

from __future__ import annotations

import math
from collections.abc import Sequence
from itertools import pairwise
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
    idle_energy_kwh: float | None


class PowerOperatingPeriod(TypedDict):
    """A complete period found in recorded device power samples."""

    start_timestamp: float
    end_timestamp: float
    energy_kwh: float


class PowerOperationAnalysis(TypedDict):
    """Time-weighted operating periods based on a device power sensor."""

    hours: float
    valid_hours: float
    active_hours: float
    idle_hours: float
    excluded_periods: int
    periods: list[PowerOperatingPeriod]
    average_energy_kwh: float | None
    median_energy_kwh: float | None
    average_duration_hours: float | None
    idle_average_watts: float | None
    idle_energy_kwh: float | None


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
        "idle_energy_kwh": sum(idle) if idle else None,
    }


def analyze_power_operation(
    samples: Sequence[tuple[float, float | None]],
    threshold_watts: float,
    *,
    max_gap_seconds: float = 900,
) -> PowerOperationAnalysis:
    """Find complete, time-weighted periods in recorded power samples.

    Each sample is a UTC Unix timestamp and power in watts. A reading is held
    until the next sample; intervals longer than ``max_gap_seconds`` are
    censored rather than estimated. A period must have measured idle intervals
    on both sides. These are operating periods, not verified appliance cycles.

    Raises:
        ValueError: The threshold, maximum gap, timestamps or sample order are
            invalid.
    """
    if not math.isfinite(threshold_watts) or not 0 < threshold_watts <= 1e6:
        raise ValueError("Invalid operating threshold")
    if not math.isfinite(max_gap_seconds) or not 1 <= max_gap_seconds <= 3600:
        raise ValueError("Invalid maximum sample gap")
    previous_timestamp: float | None = None
    for timestamp, _ in samples:
        if not math.isfinite(timestamp) or (
            previous_timestamp is not None and timestamp <= previous_timestamp
        ):
            raise ValueError("Invalid power sample timestamps")
        previous_timestamp = timestamp

    periods, excluded_periods, active_hours, idle_hours, idle_watt_hours = (
        _power_periods(samples, threshold_watts, max_gap_seconds)
    )
    energies = [period["energy_kwh"] for period in periods]
    valid_hours = active_hours + idle_hours
    return {
        "hours": (samples[-1][0] - samples[0][0]) / 3600 if len(samples) > 1 else 0,
        "valid_hours": valid_hours,
        "active_hours": active_hours,
        "idle_hours": idle_hours,
        "excluded_periods": excluded_periods,
        "periods": periods,
        "average_energy_kwh": mean(energies) if energies else None,
        "median_energy_kwh": median(energies) if energies else None,
        "average_duration_hours": mean(
            (period["end_timestamp"] - period["start_timestamp"]) / 3600
            for period in periods
        )
        if periods
        else None,
        "idle_average_watts": idle_watt_hours / idle_hours if idle_hours else None,
        "idle_energy_kwh": idle_watt_hours / 1000 if idle_hours else None,
    }


def _power_periods(
    samples: Sequence[tuple[float, float | None]],
    threshold_watts: float,
    max_gap_seconds: float,
) -> tuple[list[PowerOperatingPeriod], int, float, float, float]:
    """Return bounded periods and time-weighted active and idle totals."""
    periods: list[PowerOperatingPeriod] = []
    active_hours = idle_hours = idle_watt_hours = 0.0
    excluded_periods = 0
    run_start: float | None = None
    run_energy = 0.0
    run_left_idle = False
    previous_idle = False

    for (timestamp, watts), (next_timestamp, next_watts) in pairwise(samples):
        duration = next_timestamp - timestamp
        valid = (
            0 < duration <= max_gap_seconds
            and watts is not None
            and next_watts is not None
            and math.isfinite(watts)
            and math.isfinite(next_watts)
            and 0 <= watts <= 1e6
            and 0 <= next_watts <= 1e6
        )
        if not valid:
            if run_start is not None:
                excluded_periods += 1
                run_start = None
            elif (
                watts is not None and math.isfinite(watts) and watts >= threshold_watts
            ):
                excluded_periods += 1
            previous_idle = False
            continue

        assert watts is not None
        hours = duration / 3600
        if watts >= threshold_watts:
            if run_start is None:
                run_start = timestamp
                run_energy = 0.0
                run_left_idle = previous_idle
            energy = watts * hours / 1000
            if not math.isfinite(energy) or not math.isfinite(run_energy + energy):
                excluded_periods += 1
                run_start = None
                previous_idle = False
                continue
            run_energy += energy
            active_hours += hours
        else:
            idle_hours += hours
            idle_watt_hours += watts * hours
            if run_start is not None:
                if run_left_idle and math.isfinite(run_energy):
                    periods.append(
                        {
                            "start_timestamp": run_start,
                            "end_timestamp": timestamp,
                            "energy_kwh": run_energy,
                        }
                    )
                else:
                    excluded_periods += 1
                run_start = None
            previous_idle = True

    if run_start is not None:
        excluded_periods += 1
    return periods, excluded_periods, active_hours, idle_hours, idle_watt_hours
