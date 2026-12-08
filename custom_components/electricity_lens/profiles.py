"""Persist household benchmark references separately from recorded statistics."""

from __future__ import annotations

import asyncio
import math
from collections.abc import Mapping
from typing import TypedDict

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN

MAX_PROFILES = 2000


class Profile(TypedDict):
    """User-supplied reference, normalization, budget and source information."""

    reference: float | None
    quantity: float | None
    budget: float | None
    quantity_unit: str
    source: str


def _optional_number(value: object) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, int | float | str):
        raise ValueError("Expected a numeric reference")
    try:
        number = float(value)
    except OverflowError as err:
        raise ValueError("Reference outside the supported range") from err
    if not math.isfinite(number) or abs(number) > 1e9:
        raise ValueError("Reference outside the supported range")
    return number


def _text(value: object, limit: int) -> str:
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError("Invalid reference text")
    return value.strip()


def validate_profile(
    values: Mapping[str, object], *, additive: bool, allows_budget: bool
) -> Profile:
    """Validate benchmark inputs; source is a user assertion, not verification.

    Raises:
        ValueError: A number, text or figure-specific option is invalid.
    """
    reference = _optional_number(values.get("reference"))
    quantity = _optional_number(values.get("quantity"))
    budget = _optional_number(values.get("budget"))
    if quantity is not None and (quantity <= 0 or not additive):
        raise ValueError("Invalid reference quantity")
    if budget is not None and (budget < 0 or not allows_budget):
        raise ValueError("Invalid cost budget")
    return {
        "reference": reference,
        "quantity": quantity,
        "budget": budget,
        "quantity_unit": _text(values.get("quantity_unit", ""), 40),
        "source": _text(values.get("source", ""), 500),
    }


def profile_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Profile]]:
    """Return storage scoped to the integration entry."""
    return Store(hass, 1, f"{DOMAIN}.{entry_id}.profiles")


class ProfileStore:
    """Serialize writes to the entry's benchmark references."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Create the store without reading or writing during setup."""
        self._store = profile_store(hass, entry_id)
        self._lock = asyncio.Lock()

    async def async_get(self, key: str) -> Profile | None:
        """Read a saved profile, if any."""
        async with self._lock:
            profiles = await self._store.async_load() or {}
            return profiles.get(key)

    async def async_put(self, key: str, profile: Profile) -> None:
        """Create or replace a validated profile.

        Raises:
            ValueError: The maximum number of saved profiles was reached.
        """
        async with self._lock:
            profiles = dict(await self._store.async_load() or {})
            if key not in profiles and len(profiles) >= MAX_PROFILES:
                raise ValueError("Too many benchmark profiles")
            profiles[key] = profile
            await self._store.async_save(profiles)

    async def async_delete(self, key: str) -> None:
        """Remove a profile without changing statistics or other profiles."""
        async with self._lock:
            profiles = dict(await self._store.async_load() or {})
            profiles.pop(key, None)
            await self._store.async_save(profiles)
