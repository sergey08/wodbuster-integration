"""Shared entity base."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


class WodBusterEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, key):
        super().__init__(coordinator)
        self._key = key
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{key}"
        box = coordinator.api.box or "WodBuster"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            name=f"WodBuster {box}",
            manufacturer="WodBuster",
            model="Member agenda",
        )

    @property
    def agendas(self):
        return (self.coordinator.data or {}).get("agendas", {})

    @property
    def services_info(self):
        return (self.coordinator.data or {}).get("services")
