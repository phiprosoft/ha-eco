"""Measure analytics with synthetic history maps of selectable sizes."""

from __future__ import annotations

import argparse
import json
import tracemalloc
from collections.abc import Sequence
from statistics import median
from time import perf_counter
from typing import TypedDict

from custom_components.electricity_lens.analytics import (
    HISTORY_DAYS,
    HOUR,
    HOURS_PER_DAY,
    analyze,
    hourly_totals,
)

DEVICE_COUNTS = (10, 50, 100, 250, 500)
HISTORY_YEARS = (1, 5, 10)
REPEATS = 3


class Measurement(TypedDict):
    """Timing and Python allocation metrics for one synthetic workload."""

    devices: int
    history_days: int
    history_hours_per_device: int
    processed_hours_per_device: int
    median_seconds: float
    peak_python_bytes: int
    checksum: float


def run_batch(devices: int, history_days: int) -> float:
    """Build full history maps and process each device's latest four weeks."""
    checksum = 0.0
    history_hours = history_days * HOURS_PER_DAY
    recent_start = (history_hours - HISTORY_DAYS * HOURS_PER_DAY) * HOUR
    for device in range(devices):
        rows = {
            "meter": {
                float(index * HOUR): 0.1 + (index % HOURS_PER_DAY) / 100 + device / 1000
                for index in range(history_hours)
            }
        }
        result = analyze(hourly_totals(rows, ["meter"], recent_start))
        forecast = result["next_week_total"]
        assert forecast is not None
        checksum += forecast
    return checksum


def measure(devices: int, history_days: int, repeats: int) -> Measurement:
    """Measure timing without tracing and peak allocations in a separate run."""
    durations: list[float] = []
    for _ in range(repeats):
        start = perf_counter()
        run_batch(devices, history_days)
        durations.append(perf_counter() - start)
    tracemalloc.start()
    try:
        checksum = run_batch(devices, history_days)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return {
        "devices": devices,
        "history_days": history_days,
        "history_hours_per_device": history_days * HOURS_PER_DAY,
        "processed_hours_per_device": HISTORY_DAYS * HOURS_PER_DAY,
        "median_seconds": median(durations),
        "peak_python_bytes": peak,
        "checksum": checksum,
    }


def _selection(raw: str, allowed: Sequence[int], name: str) -> tuple[int, ...]:
    """Parse a comma-separated selection and reject unsupported values."""
    try:
        selected = tuple(dict.fromkeys(int(item.strip()) for item in raw.split(",")))
    except ValueError as err:
        raise argparse.ArgumentTypeError(
            f"{name} must be comma-separated integers"
        ) from err
    if not selected or any(item not in allowed for item in selected):
        choices = ", ".join(str(item) for item in allowed)
        raise argparse.ArgumentTypeError(
            f"{name} values must be selected from {choices}"
        )
    return selected


def main() -> None:
    """Print reproducible JSON measurements for explicitly selected workloads."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--devices",
        default=",".join(map(str, DEVICE_COUNTS)),
        help="comma-separated device counts (default: all supported counts)",
    )
    parser.add_argument(
        "--years",
        default="28d",
        help="history: 28d, or comma-separated 1, 5 and 10 year maps",
    )
    parser.add_argument("--repeats", type=int, default=REPEATS)
    args = parser.parse_args()
    devices = _selection(args.devices, DEVICE_COUNTS, "--devices")
    years = (
        (None,)
        if args.years == "28d"
        else _selection(args.years, HISTORY_YEARS, "--years")
    )
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")
    results = [
        measure(
            count,
            HISTORY_DAYS if year is None else year * 365,
            args.repeats,
        )
        for year in years
        for count in devices
    ]
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
