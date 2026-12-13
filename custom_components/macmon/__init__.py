"""The macmon integration: Apple Silicon Mac metrics from `macmon serve`."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant

from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
from .coordinator import MacmonCoordinator

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]

type MacmonConfigEntry = ConfigEntry[MacmonCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: MacmonConfigEntry) -> bool:
    interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    coordinator = MacmonCoordinator(hass, entry.data[CONF_HOST], entry.data[CONF_PORT], interval)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: MacmonConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: MacmonConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
