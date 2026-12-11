"""Tests for conservative energy-meter registry identity lookup."""

from types import SimpleNamespace
from typing import cast
from unittest.mock import MagicMock, patch

from homeassistant.core import HomeAssistant

from custom_components.electricity_lens.sources import device_identity


def test_meter_identity_requires_a_linked_complete_device() -> None:
    hass = cast(HomeAssistant, MagicMock())
    entities, devices = MagicMock(), MagicMock()
    with (
        patch(
            "custom_components.electricity_lens.sources.er.async_get",
            return_value=entities,
        ),
        patch(
            "custom_components.electricity_lens.sources.dr.async_get",
            return_value=devices,
        ),
    ):
        entities.async_get.return_value = None
        assert device_identity(hass, "external:meter") is None
        devices.async_get.assert_not_called()
        entities.async_get.return_value = SimpleNamespace(device_id=None)
        assert device_identity(hass, "sensor.meter") is None
        entities.async_get.return_value = SimpleNamespace(device_id="device-1")
        devices.async_get.return_value = None
        assert device_identity(hass, "sensor.meter") is None
        devices.async_get.return_value = SimpleNamespace(
            manufacturer="Beko", model=None
        )
        assert device_identity(hass, "sensor.meter") is None
        devices.async_get.return_value = SimpleNamespace(
            manufacturer="Beko", model="Model A"
        )
        assert device_identity(hass, "sensor.meter") == ("Beko", "Model A")
        devices.async_get.assert_called_with(
            "device-1", include_child_devices=False, include_composite_devices=False
        )
