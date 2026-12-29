"""Shared entity base."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_EMAIL, DOMAIN, masked_account_label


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
    def account_attrs(self):
        """Stable account identity for the card's account selector.

        The entry id survives restarts, so a card configured in the
        visual editor keeps pointing at the same user and gym. The
        label distinguishes users of one gym without the email.
        """
        entry = self.coordinator.entry
        return {
            "account_id": entry.entry_id,
            "account_label": masked_account_label(
                entry.data.get(CONF_EMAIL),
                (self.coordinator.data or {}).get("gym_name"),
                self.coordinator.api.box),
        }

    @property
    def agendas(self):
        return (self.coordinator.data or {}).get("agendas", {})

    @property
    def services_info(self):
        return (self.coordinator.data or {}).get("services")
