"""Local decision-support models with explicit, bounded scenario inputs."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TypedDict, cast

MAX_HOURS = 168
MAX_YEARS = 50
MAX_AMOUNT = 1_000_000_000.0


class InputError(ValueError):
    """The supplied scenario is incomplete or invalid."""


class Window(TypedDict):
    """One contiguous operating window, in offsets from the first price hour."""

    start_hour: int
    end_hour: int
    cost: float
    grid_kwh: float
    solar_kwh: float


class Schedule(TypedDict):
    """The least-cost window and the reference window."""

    best: Window | None
    reference: Window | None
    saving: float | None
    valid_windows: int


class Economics(TypedDict):
    """Nominal and discounted cash flows of an explicitly entered scenario."""

    nominal_balance: list[float]
    discounted_balance: list[float]
    cash_flow: list[float]
    payback_year: int | None
    discounted_payback_year: int | None


class Tariffs(TypedDict):
    """Cost comparison over the supplied hours."""

    energy_kwh: float
    dynamic_cost: float
    fixed_cost: float
    saving: float


class Emissions(TypedDict):
    """Operational grid emissions over the supplied hours."""

    energy_kwh: float
    emissions_kg: float


def _number(
    value: object, *, minimum: float = -MAX_AMOUNT, maximum: float = MAX_AMOUNT
) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise InputError("Expected a numeric input")
    if not minimum <= value <= maximum:
        raise InputError("Input outside the supported range")
    return float(value)


def _integer(value: object, *, minimum: int, maximum: int) -> int:
    number = _number(value, minimum=minimum, maximum=maximum)
    if not number.is_integer():
        raise InputError("Expected a whole number")
    return int(number)


def _series(
    value: object, *, minimum: float = -MAX_AMOUNT
) -> list[float | None]:
    if not isinstance(value, list):
        raise InputError("Expected an hourly list")
    items = cast(list[object], value)
    if not 1 <= len(items) <= MAX_HOURS:
        raise InputError("Expected between 1 and 168 hourly values")
    return [
        None if item is None else _number(item, minimum=minimum) for item in items
    ]


def _matched(
    data: Mapping[str, object], first: str, second: str
) -> tuple[list[float], list[float]]:
    left = _series(data.get(first), minimum=0)
    right = _series(
        data.get(second), minimum=0 if second == "intensity" else -MAX_AMOUNT
    )
    if len(left) != len(right):
        raise InputError("Hourly lists must have equal lengths")
    if any(value is None for value in [*left, *right]):
        raise InputError("Missing hours prevent a complete comparison")
    return (
        [value for value in left if value is not None],
        [value for value in right if value is not None],
    )


def schedule(data: Mapping[str, object]) -> Schedule:
    """Find a contiguous least-cost window for a constant-power device.

    Prices are in currency/kWh; solar surplus and requested energy are kWh.
    PV use is valued at the forgone feed-in compensation. Missing hours make a
    window unavailable. The reference defaults to the first possible start.
    No device is controlled and no forecast is inferred.

    Raises:
        InputError: The inputs are missing, malformed or outside the bounds.
    """
    prices = _series(data.get("prices"))
    duration = _integer(data.get("duration"), minimum=1, maximum=len(prices))
    energy = _number(data.get("energy"), minimum=0)
    feed_in = _number(data.get("feed_in", 0))
    reference_index = _integer(
        data.get("reference_start", 0), minimum=0, maximum=len(prices) - duration
    )
    solar = (
        _series(data["surplus"], minimum=0)
        if "surplus" in data
        else [0.0] * len(prices)
    )
    if len(solar) != len(prices):
        raise InputError("Price and surplus lists must have equal lengths")
    hourly = energy / duration
    windows: list[Window] = []
    for start in range(len(prices) - duration + 1):
        cost = grid = pv = 0.0
        for offset in range(start, start + duration):
            price, surplus = prices[offset], solar[offset]
            if price is None or surplus is None:
                break
            used = min(hourly, surplus)
            pv += used
            grid += hourly - used
            cost += (hourly - used) * price + used * feed_in
        else:
            windows.append(
                {
                    "start_hour": start,
                    "end_hour": start + duration,
                    "cost": cost,
                    "grid_kwh": grid,
                    "solar_kwh": pv,
                }
            )
    best = min(windows, key=lambda window: window["cost"], default=None)
    reference = next(
        (window for window in windows if window["start_hour"] == reference_index),
        None,
    )
    return {
        "best": best,
        "reference": reference,
        "saving": reference["cost"] - best["cost"] if reference and best else None,
        "valid_windows": len(windows),
    }


def economics(data: Mapping[str, object]) -> Economics:
    """Model investment, grants, annual costs, degradation and one replacement.

    Rates are percentages; cash flows occur at year end. Results are scenarios,
    not investment advice, guarantees or a financing model.

    Raises:
        InputError: A scenario input is invalid.
    """
    investment = _number(data.get("investment"), minimum=0)
    grants = _number(data.get("grants", 0), minimum=0, maximum=investment)
    annual_saving = _number(data.get("annual_saving"))
    annual_cost = _number(data.get("annual_cost", 0), minimum=0)
    growth = _number(data.get("growth_pct", 0), minimum=-100, maximum=100) / 100
    degradation = (
        _number(data.get("degradation_pct", 0), minimum=0, maximum=100) / 100
    )
    discount = _number(data.get("discount_pct", 0), minimum=0, maximum=100) / 100
    years = _integer(data.get("years", 25), minimum=1, maximum=MAX_YEARS)
    replacement_year = _integer(
        data.get("replacement_year", 0), minimum=0, maximum=years
    )
    replacement_cost = _number(data.get("replacement_cost", 0), minimum=0)
    if replacement_cost and not replacement_year:
        raise InputError("A replacement cost needs a replacement year")
    nominal = [grants - investment]
    discounted = nominal.copy()
    cash_flow = nominal.copy()
    for year in range(1, years + 1):
        saving = annual_saving * ((1 + growth) * (1 - degradation)) ** (year - 1)
        flow = saving - annual_cost
        if year == replacement_year:
            flow -= replacement_cost
        cash_flow.append(flow)
        nominal.append(nominal[-1] + flow)
        discounted.append(discounted[-1] + flow / (1 + discount) ** year)
    return {
        "nominal_balance": nominal,
        "discounted_balance": discounted,
        "cash_flow": cash_flow,
        "payback_year": next(
            (year for year, value in enumerate(nominal) if value >= 0), None
        ),
        "discounted_payback_year": next(
            (year for year, value in enumerate(discounted) if value >= 0), None
        ),
    }


def tariffs(data: Mapping[str, object]) -> Tariffs:
    """Compare the supplied hourly grid energy at dynamic and fixed tariffs.

    Standing charges must cover the same supplied period; prices include all
    per-kWh charges. Feed-in revenue is outside this comparison.

    Raises:
        InputError: The data is missing or invalid.
    """
    energy, prices = _matched(data, "energy", "prices")
    fixed = _number(data.get("fixed_price"))
    dynamic_fee = _number(data.get("dynamic_fee", 0), minimum=0)
    fixed_fee = _number(data.get("fixed_fee", 0), minimum=0)
    total = sum(energy)
    dynamic_cost = sum(
        amount * price for amount, price in zip(energy, prices, strict=True)
    ) + dynamic_fee
    fixed_cost = total * fixed + fixed_fee
    return {
        "energy_kwh": total,
        "dynamic_cost": dynamic_cost,
        "fixed_cost": fixed_cost,
        "saving": fixed_cost - dynamic_cost,
    }


def emissions(data: Mapping[str, object]) -> Emissions:
    """Multiply hourly grid energy by supplied emission factors in kg/kWh.

    Raises:
        InputError: The energy or emission series is missing or invalid.
    """
    energy, intensity = _matched(data, "energy", "intensity")
    return {
        "energy_kwh": sum(energy),
        "emissions_kg": sum(
            amount * factor for amount, factor in zip(energy, intensity, strict=True)
        ),
    }
