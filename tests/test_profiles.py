"""Benchmark profile validation and local persistence tests."""

import pytest
from homeassistant.core import HomeAssistant

from custom_components.electricity_lens.profiles import (
    ProfileStore,
    profile_store,
    validate_profile,
)


def test_validate_profile() -> None:
    assert validate_profile(
        {
            "reference": "2.5",
            "quantity": 3,
            "budget": 100,
            "quantity_unit": " cycles ",
            "source": " label ",
        },
        additive=True,
        allows_budget=True,
    ) == {
        "reference": 2.5,
        "quantity": 3,
        "budget": 100,
        "quantity_unit": "cycles",
        "source": "label",
    }
    assert (
        validate_profile({}, additive=False, allows_budget=False)["reference"] is None
    )


@pytest.mark.parametrize(
    ("values", "additive", "allows_budget"),
    [
        ({"reference": True}, True, True),
        ({"reference": []}, True, True),
        ({"reference": float("inf")}, True, True),
        ({"reference": 10**400}, True, True),
        ({"reference": "bad"}, True, True),
        ({"quantity": 0}, True, True),
        ({"quantity": 2}, False, True),
        ({"budget": -1}, True, True),
        ({"budget": 1}, True, False),
        ({"source": "x" * 501}, True, True),
        ({"quantity_unit": 3}, True, True),
    ],
)
def test_invalid_profile(
    values: dict[str, object], additive: bool, allows_budget: bool
) -> None:
    with pytest.raises(ValueError, match=r"reference|Reference|quantity|budget|float"):
        validate_profile(values, additive=additive, allows_budget=allows_budget)


async def test_profile_storage(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("custom_components.electricity_lens.profiles.MAX_PROFILES", 1)
    profiles = ProfileStore(hass, "test")
    profile = validate_profile({"reference": 1}, additive=True, allows_budget=False)
    assert await profiles.async_get("device:energy") is None
    await profiles.async_put("device:energy", profile)
    assert await ProfileStore(hass, "test").async_get("device:energy") == profile
    with pytest.raises(ValueError, match="Too many"):
        await profiles.async_put("other:energy", profile)
    await profiles.async_put("device:energy", profile)
    await profiles.async_delete("device:energy")
    assert await profiles.async_get("device:energy") is None
    await profile_store(hass, "test").async_remove()
