"""Measure the local analytics engine on synthetic four-week device histories."""

from __future__ import annotations

import json
import tracemalloc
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

DEVICE_COUNTS = (10, 50, 100, 250)
REPEATS = 3


class Measurement(TypedDict):
    """Timing and Python allocation metrics for one synthetic workload."""

    devices: int
    median_seconds: float
    peak_python_bytes: int
    checksum: float


def run_batch(devices: int) -> float:
    """Run the read-only engine for each synthetic device and sum forecasts."""
    checksum = 0.0
    for device in range(devices):
        rows = {
            "meter": {
                float(index * HOUR): 0.1 + (index % HOURS_PER_DAY) / 100 + device / 1000
                for index in range(HISTORY_DAYS * HOURS_PER_DAY)
            }
        }
        result = analyze(hourly_totals(rows, ["meter"], 0))
        forecast = result["next_week_total"]
        assert forecast is not None
        checksum += forecast
    return checksum


def measure(devices: int) -> Measurement:
    """Measure timing without tracing and peak allocations in a separate run."""
    durations: list[float] = []
    for _ in range(REPEATS):
        start = perf_counter()
        run_batch(devices)
        durations.append(perf_counter() - start)
    tracemalloc.start()
    try:
        checksum = run_batch(devices)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return {
        "devices": devices,
        "median_seconds": median(durations),
        "peak_python_bytes": peak,
        "checksum": checksum,
    }


def main() -> None:
    """Print comparable JSON measurements without writing to Home Assistant."""
    print(json.dumps([measure(devices) for devices in DEVICE_COUNTS], indent=2))


if __name__ == "__main__":
    main()
