"""Binary sensors for macmon (battery state)."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import MacmonConfigEntry
from .entity import MacmonEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: MacmonConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coord = entry.runtime_data
    if (coord.data or {}).get("battery_percent") is None:
        return  # desktop Mac, no battery
    name = entry.data[CONF_NAME]
    async_add_entities([
        MacmonBinary(coord, entry.entry_id, name, "battery_charging", "Charging",
                     BinarySensorDeviceClass.BATTERY_CHARGING),
        MacmonBinary(coord, entry.entry_id, name, "battery_plugged", "Plugged in",
                     BinarySensorDeviceClass.PLUG),
    ])


class MacmonBinary(MacmonEntity, BinarySensorEntity):
    def __init__(self, coord, entry_id, name, key, label, device_class) -> None:
        super().__init__(coord, entry_id, name, key)
        self._key = key
        self._attr_name = label
        self._attr_device_class = device_class

    @property
    def is_on(self) -> bool | None:
        return (self.coordinator.data or {}).get(self._key)
