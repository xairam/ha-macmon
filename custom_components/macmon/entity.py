"""Base entity for macmon."""
from __future__ import annotations

from homeassistant.const import CONF_NAME
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MacmonCoordinator


class MacmonEntity(CoordinatorEntity[MacmonCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: MacmonCoordinator, entry_id: str, name: str, key: str) -> None:
        super().__init__(coordinator)
        soc = (coordinator.data or {}).get("soc") or {}
        self._attr_unique_id = f"{entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name=name,
            manufacturer="Apple",
            model=soc.get("chip_name"),
            model_id=soc.get("mac_model"),
            configuration_url=f"http://{coordinator.host}:{coordinator.port}/json",
        )
