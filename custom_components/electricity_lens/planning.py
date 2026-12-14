"""Local decision-support models with explicit, bounded scenario inputs."""

from __future__ import annotations

from collections.abc import Mapping
from itertools import pairwise
from typing import TypedDict, cast

MAX_HOURS = 168
MAX_QUARTER_HOURS = MAX_HOURS * 4
MAX_PORTFOLIO_SLOTS = 192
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


class IntervalWindow(TypedDict):
    """One operating window, in offsets from the first price interval."""

    start_slot: int
    end_slot: int
    cost: float
    grid_kwh: float
    solar_kwh: float


class IntervalSchedule(TypedDict):
    """A schedule with explicit interval duration."""

    slot_minutes: int
    best: IntervalWindow | None
    reference: IntervalWindow | None
    saving: float | None
    valid_windows: int


class EconomicsCase(TypedDict):
    """Cash-flow results for one annual-saving assumption."""

    annual_saving: float
    nominal_balance: list[float]
    discounted_balance: list[float]
    cash_flow: list[float]
    payback_year: int | None
    discounted_payback_year: int | None
    irr_percent: float | None
    net_present_value: float
    assumed_lifecycle_cost: float
    financing: FinancingResults | None


class FinancingResults(TypedDict):
    """Equity returns after the assumed annual loan payments."""

    loan_amount: float
    annual_interest_pct: float
    loan_years: int
    annual_payment: float
    total_interest: float
    cash_flow: list[float]
    nominal_balance: list[float]
    discounted_balance: list[float]
    payback_year: int | None
    irr_percent: float | None


class LoanPlan(TypedDict):
    """Fixed-rate loan payments shared by all saving scenarios."""

    amount: float
    annual_interest_pct: float
    years: int
    annual_payment: float
    payments: list[float]
    total_interest: float


class Economics(EconomicsCase):
    """Nominal, discounted and optional sensitivity case results."""

    scenarios: dict[str, EconomicsCase] | None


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
    value: object, *, minimum: float = -MAX_AMOUNT, max_slots: int = MAX_HOURS
) -> list[float | None]:
    if not isinstance(value, list):
        raise InputError("Expected an hourly list")
    items = cast(list[object], value)
    if not 1 <= len(items) <= max_slots:
        unit = " hourly" if max_slots == MAX_HOURS else ""
        raise InputError(f"Expected between 1 and {max_slots}{unit} values")
    return [None if item is None else _number(item, minimum=minimum) for item in items]


def validated_number(
    value: object, *, minimum: float = -MAX_AMOUNT, maximum: float = MAX_AMOUNT
) -> float:
    """Validate and normalize one finite scenario number.

    Raises:
        InputError: The value is not numeric or outside the supported range.
    """
    return _number(value, minimum=minimum, maximum=maximum)


def validated_integer(value: object, *, minimum: int, maximum: int) -> int:
    """Validate and normalize one whole-number scenario input.

    Raises:
        InputError: The value is not an integer or outside the supported range.
    """
    return _integer(value, minimum=minimum, maximum=maximum)


def validated_series(
    value: object, *, minimum: float = -MAX_AMOUNT, max_slots: int = MAX_HOURS
) -> list[float | None]:
    """Validate a bounded numeric scenario series.

    Raises:
        InputError: The value is not a list or exceeds the supported bounds.
    """
    return _series(value, minimum=minimum, max_slots=max_slots)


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
    has_surplus = "surplus" in data
    grid_only = data.get("grid_only")
    if "grid_only" in data and not isinstance(grid_only, bool):
        raise InputError("Grid-only choice must be a boolean")
    if grid_only is True and has_surplus:
        raise InputError("Choose PV surplus or grid-only, not both")
    if grid_only is False and not has_surplus:
        raise InputError("Supply PV surplus or explicitly select grid-only")
    return _schedule(data, max_slots=MAX_HOURS)


def _schedule(
    data: Mapping[str, object],
    *,
    max_slots: int,
    earliest: object = 0,
    latest: object = None,
    profile: list[float] | None = None,
) -> Schedule:
    prices = _series(data.get("prices"), max_slots=max_slots)
    duration = _integer(data.get("duration"), minimum=1, maximum=len(prices))
    first = _integer(earliest, minimum=0, maximum=len(prices) - 1)
    end = _integer(
        len(prices) if latest is None else latest, minimum=1, maximum=len(prices)
    )
    if first >= end:
        raise InputError("Operating window must end after it starts")
    energy = _number(data.get("energy"), minimum=0)
    feed_in = _number(data.get("feed_in", 0))
    reference_index = _integer(
        data.get("reference_start", 0), minimum=0, maximum=len(prices) - duration
    )
    solar = (
        _series(data["surplus"], minimum=0, max_slots=max_slots)
        if "surplus" in data
        else [0.0] * len(prices)
    )
    if len(solar) != len(prices):
        raise InputError("Price and surplus lists must have equal lengths")
    hourly = energy / duration
    if profile is not None and len(profile) != duration:
        raise InputError("Load profile must match the operating duration")
    windows: list[Window] = []
    for start in range(first, end - duration + 1):
        cost = grid = pv = 0.0
        for offset in range(start, start + duration):
            price, surplus = prices[offset], solar[offset]
            if price is None or surplus is None:
                break
            demand = profile[offset - start] if profile is not None else hourly
            used = min(demand, surplus)
            pv += used
            grid += demand - used
            cost += (demand - used) * price + used * feed_in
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


def schedule_intervals(data: Mapping[str, object]) -> IntervalSchedule:
    """Plan operation in 15- or 60-minute intervals.

    Each surplus value is energy in kWh during that interval. Omitting the
    surplus series requires an explicit grid-only assumption. The maximum is
    seven days, or 672 quarter-hourly intervals. Optional earliest and latest
    offsets bound the whole operation; the latest boundary is exclusive.
    Supply either total energy for constant power or a complete nonnegative
    per-slot load profile matching the duration.

    Raises:
        InputError: The inputs or the grid-only assumption are invalid.
    """
    minutes = _integer(data.get("slot_minutes"), minimum=15, maximum=60)
    if minutes not in (15, 60):
        raise InputError("Expected 15- or 60-minute intervals")
    has_surplus = "surplus" in data
    grid_only = data.get("grid_only", False)
    if not isinstance(grid_only, bool) or (not has_surplus and not grid_only):
        raise InputError("Supply surplus or explicitly select grid-only")
    if has_surplus and grid_only:
        raise InputError("Choose surplus or grid-only, not both")
    profile: list[float] | None = None
    if "load_profile" in data:
        if "energy" in data:
            raise InputError("Choose total energy or a load profile, not both")
        raw_profile = _series(
            data["load_profile"], minimum=0, max_slots=MAX_HOURS * 60 // minutes
        )
        if any(value is None for value in raw_profile):
            raise InputError("Load profile must be complete")
        profile = [value for value in raw_profile if value is not None]
        total_energy: object = _number(sum(profile), minimum=0)
    else:
        total_energy = data.get("energy")
    inputs: dict[str, object] = {
        "prices": data.get("prices"),
        "duration": data.get("duration_slots"),
        "energy": total_energy,
        "feed_in": data.get("feed_in", 0),
        "reference_start": data.get("reference_start_slot", 0),
    }
    if has_surplus:
        inputs["surplus"] = data["surplus"]
    result = _schedule(
        inputs,
        max_slots=MAX_HOURS * 60 // minutes,
        earliest=data.get("earliest_slot", 0),
        latest=data.get("latest_slot"),
        profile=profile,
    )

    def convert(window: Window | None) -> IntervalWindow | None:
        if window is None:
            return None
        return {
            "start_slot": window["start_hour"],
            "end_slot": window["end_hour"],
            "cost": window["cost"],
            "grid_kwh": window["grid_kwh"],
            "solar_kwh": window["solar_kwh"],
        }

    return {
        "slot_minutes": minutes,
        "best": convert(result["best"]),
        "reference": convert(result["reference"]),
        "saving": result["saving"],
        "valid_windows": result["valid_windows"],
    }


def _irr(cash_flow: list[float]) -> float | None:
    """Return the unique IRR within -99.9% to 1000%, if bracketed."""
    signs = [value > 0 for value in cash_flow if value != 0]
    if sum(left != right for left, right in pairwise(signs)) != 1:
        return None

    def net_present_value(rate: float) -> float:
        return sum(value / (1 + rate) ** year for year, value in enumerate(cash_flow))

    lower, upper = -0.999, 10.0
    lower_value, upper_value = net_present_value(lower), net_present_value(upper)
    if lower_value == 0:
        return lower * 100
    if upper_value == 0:
        return upper * 100
    if (lower_value > 0) == (upper_value > 0):
        return None
    for _ in range(80):
        middle = (lower + upper) / 2
        value = net_present_value(middle)
        if (value > 0) == (lower_value > 0):
            lower = middle
        else:
            upper = middle
    return (lower + upper) * 50


def _loan_plan(amount: float, interest_pct: float, years: int) -> LoanPlan | None:
    """Schedule a fixed-rate loan with end-of-year payments."""
    if amount == 0:
        return None
    rate = interest_pct / 100
    annual_payment = (
        amount / years if rate == 0 else amount * rate / (1 - (1 + rate) ** -years)
    )
    remaining = amount
    payments: list[float] = []
    total_interest = 0.0
    for year in range(1, years + 1):
        interest = remaining * rate
        payment = annual_payment if year < years else remaining + interest
        remaining -= payment - interest
        payments.append(payment)
        total_interest += interest
    return {
        "amount": amount,
        "annual_interest_pct": interest_pct,
        "years": years,
        "annual_payment": annual_payment,
        "payments": payments,
        "total_interest": total_interest,
    }


def _economics_case(
    *,
    investment: float,
    grants: float,
    annual_saving: float,
    annual_cost: float,
    growth: float,
    degradation: float,
    discount: float,
    years: int,
    replacement_year: int,
    replacement_cost: float,
    loan: LoanPlan | None,
) -> EconomicsCase:
    """Project cash flows for one annual saving assumption."""
    initial_balance = grants - investment
    nominal = [initial_balance]
    discounted = [initial_balance]
    cash_flow = [initial_balance]
    for year in range(1, years + 1):
        saving = annual_saving * ((1 + growth) * (1 - degradation)) ** (year - 1)
        flow = saving - annual_cost
        if year == replacement_year:
            flow -= replacement_cost
        cash_flow.append(flow)
        nominal.append(nominal[-1] + flow)
        discounted.append(discounted[-1] + flow / (1 + discount) ** year)
    financing: FinancingResults | None = None
    if loan is not None:
        equity_flow = [cash_flow[0] + loan["amount"]] + [
            flow - (loan["payments"][year - 1] if year <= loan["years"] else 0)
            for year, flow in enumerate(cash_flow[1:], start=1)
        ]
        equity_nominal = [equity_flow[0]]
        equity_discounted = [equity_flow[0]]
        for year, flow in enumerate(equity_flow[1:], start=1):
            equity_nominal.append(equity_nominal[-1] + flow)
            equity_discounted.append(
                equity_discounted[-1] + flow / (1 + discount) ** year
            )
        financing = {
            "loan_amount": loan["amount"],
            "annual_interest_pct": loan["annual_interest_pct"],
            "loan_years": loan["years"],
            "annual_payment": loan["annual_payment"],
            "total_interest": loan["total_interest"],
            "cash_flow": equity_flow,
            "nominal_balance": equity_nominal,
            "discounted_balance": equity_discounted,
            "payback_year": next(
                (year for year, value in enumerate(equity_nominal) if value >= 0),
                None,
            ),
            "irr_percent": _irr(equity_flow),
        }
    return {
        "annual_saving": annual_saving,
        "nominal_balance": nominal,
        "discounted_balance": discounted,
        "cash_flow": cash_flow,
        "irr_percent": _irr(cash_flow),
        "payback_year": next(
            (year for year, value in enumerate(nominal) if value >= 0), None
        ),
        "discounted_payback_year": next(
            (year for year, value in enumerate(discounted) if value >= 0), None
        ),
        "net_present_value": discounted[-1],
        "assumed_lifecycle_cost": investment
        - grants
        + annual_cost * years
        + replacement_cost,
        "financing": financing,
    }


def economics(data: Mapping[str, object]) -> Economics:
    """Model project cash flows and optional fixed-rate annual financing.

    Rates are percentages; cash flows occur at year end. Results are scenarios,
    not investment advice or guarantees. Project returns exclude financing;
    equity returns after debt service are reported separately.

    Raises:
        InputError: A scenario input is invalid.
    """
    investment = _number(data.get("investment"), minimum=0)
    grants = _number(data.get("grants", 0), minimum=0, maximum=investment)
    annual_saving = _number(data.get("annual_saving"))
    annual_cost = _number(data.get("annual_cost", 0), minimum=0)
    growth = _number(data.get("growth_pct", 0), minimum=-100, maximum=100) / 100
    degradation = _number(data.get("degradation_pct", 0), minimum=0, maximum=100) / 100
    discount = _number(data.get("discount_pct", 0), minimum=0, maximum=100) / 100
    years = _integer(data.get("years", 25), minimum=1, maximum=MAX_YEARS)
    replacement_year = _integer(
        data.get("replacement_year", 0), minimum=0, maximum=years
    )
    replacement_cost = _number(data.get("replacement_cost", 0), minimum=0)
    if replacement_cost and not replacement_year:
        raise InputError("A replacement cost needs a replacement year")
    loan_amount = _number(
        data.get("loan_amount", 0), minimum=0, maximum=investment - grants
    )
    loan_interest_pct = _number(
        data.get("loan_interest_pct", 0), minimum=0, maximum=100
    )
    loan_years = _integer(data.get("loan_years", 0), minimum=0, maximum=years)
    if loan_amount > 0 and loan_years == 0:
        raise InputError("A loan amount needs a repayment term")
    if loan_amount == 0 and (loan_interest_pct > 0 or loan_years > 0):
        raise InputError("A loan rate or term needs a loan amount")
    loan = _loan_plan(loan_amount, loan_interest_pct, loan_years)
    base = _economics_case(
        investment=investment,
        grants=grants,
        annual_saving=annual_saving,
        annual_cost=annual_cost,
        growth=growth,
        degradation=degradation,
        discount=discount,
        years=years,
        replacement_year=replacement_year,
        replacement_cost=replacement_cost,
        loan=loan,
    )
    has_pessimistic = "pessimistic_annual_saving" in data
    has_optimistic = "optimistic_annual_saving" in data
    if has_pessimistic != has_optimistic:
        raise InputError("Supply both pessimistic and optimistic annual savings")
    scenarios: dict[str, EconomicsCase] | None = None
    if has_pessimistic and has_optimistic:
        pessimistic = _number(data["pessimistic_annual_saving"])
        optimistic = _number(data["optimistic_annual_saving"])
        if pessimistic > annual_saving or optimistic < annual_saving:
            raise InputError(
                "Annual savings must satisfy pessimistic <= realistic <= optimistic"
            )
        scenarios = {
            "pessimistic": _economics_case(
                investment=investment,
                grants=grants,
                annual_saving=pessimistic,
                annual_cost=annual_cost,
                growth=growth,
                degradation=degradation,
                discount=discount,
                years=years,
                replacement_year=replacement_year,
                replacement_cost=replacement_cost,
                loan=loan,
            ),
            "realistic": base,
            "optimistic": _economics_case(
                investment=investment,
                grants=grants,
                annual_saving=optimistic,
                annual_cost=annual_cost,
                growth=growth,
                degradation=degradation,
                discount=discount,
                years=years,
                replacement_year=replacement_year,
                replacement_cost=replacement_cost,
                loan=loan,
            ),
        }
    return {**base, "scenarios": scenarios}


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
    dynamic_cost = (
        sum(amount * price for amount, price in zip(energy, prices, strict=True))
        + dynamic_fee
    )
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
