"""Align explicitly selected forecast attributes to complete UTC hours."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import TypedDict, cast

from .planning import MAX_HOURS, InputError

MAX_ROWS = 1000


class ForecastInputs(TypedDict):
    """Aligned price and optional surplus forecasts for energy planning."""

    start: str
    prices: list[float | None]
    surplus: list[float | None] | None
    price_hours: int
    surplus_hours: int | None


def _hour(value: object) -> datetime:
    if not isinstance(value, str):
        raise InputError("Expected an ISO timestamp with UTC offset")
    try:
        moment = datetime.fromisoformat(value)
        if moment.utcoffset() is None:
            raise ValueError("Missing UTC offset")
        moment = moment.astimezone(UTC)
    except (ValueError, OverflowError) as err:
        raise InputError("Invalid forecast timestamp") from err
    if moment.minute or moment.second or moment.microsecond:
        raise InputError("Expected a complete UTC hour")
    return moment


def _aligned(
    raw: object, slots: dict[datetime, int], *, scale: float, nonnegative: bool
) -> list[float | None]:
    if not isinstance(raw, dict):
        raise InputError("Expected an object mapping timestamps to numbers")
    rows = cast(dict[object, object], raw)
    if len(rows) > MAX_ROWS:
        raise InputError("Too many forecast values")
    result: list[float | None] = [None] * len(slots)
    seen: set[int] = set()
    for key, value in rows.items():
        try:
            index = slots.get(_hour(key))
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


def forecast_inputs(data: Mapping[str, object]) -> ForecastInputs:
    """Normalize timestamped prices and optional predicted surplus.

    Prices must be in currency/kWh or cents/kWh, surplus in kWh or Wh.
    The caller selects the units. PV generation is not interchangeable with
    surplus. Duplicate or missing hours are unavailable, never interpolated.

    Raises:
        InputError: The horizon, start, units or mapping format is invalid.
    """
    start = _hour(data.get("start"))
    hours = data.get("hours", 48)
    if (
        isinstance(hours, bool)
        or not isinstance(hours, int)
        or not 1 <= hours <= MAX_HOURS
    ):
        raise InputError("Expected 1 to 168 whole forecast hours")
    price_unit = data.get("price_unit", "currency")
    surplus_unit = data.get("surplus_unit", "kWh")
    if price_unit not in ("currency", "cent") or surplus_unit not in ("kWh", "Wh"):
        raise InputError("Unsupported forecast unit")
    try:
        slots = {start + timedelta(hours=index): index for index in range(hours)}
    except OverflowError as err:
        raise InputError("Forecast horizon outside supported dates") from err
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
