"""Base entity for CommaFeed (single server device)."""

from __future__ import annotations

from urllib.parse import urlparse

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import CommaFeedCoordinator


class CommaFeedEntity(CoordinatorEntity[CommaFeedCoordinator]):
    """Server-level entity."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: CommaFeedCoordinator) -> None:
        super().__init__(coordinator)

    @property
    def device_info(self) -> DeviceInfo:
        base_url: str = self.coordinator.config_entry.data.get("base_url", "")
        host = urlparse(base_url).netloc or base_url
        sw = (self.coordinator.data or {}).get("version")
        return DeviceInfo(
            identifiers={(DOMAIN, f"commafeed_{host}".lower())},
            name=f"CommaFeed {host}",
            manufacturer="CommaFeed",
            model="RSS reader",
            sw_version=sw,
            # The device stands for a server, not hardware: Home Assistant then
            # labels sw_version as "Version" instead of "Firmware".
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=base_url or None,
        )
