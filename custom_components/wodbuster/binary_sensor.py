"""Binary sensors: booked today / tomorrow."""

from datetime import timedelta

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .entity import WodBusterEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        BookedSensor(coordinator, 0, "booked_today"),
        BookedSensor(coordinator, 1, "booked_tomorrow"),
    ])


class BookedSensor(WodBusterEntity, BinarySensorEntity):
    _attr_icon = "mdi:check-circle-outline"

    def __init__(self, coordinator, offset, key):
        super().__init__(coordinator, key)
        self._offset = offset
        self._attr_translation_key = key

    @property
    def _classes(self):
        day = dt_util.now().date() + timedelta(days=self._offset)
        agenda = self.agendas.get(day)
        return agenda.classes if agenda else ()

    @property
    def is_on(self):
        return any(c.is_booked for c in self._classes)

    @property
    def extra_state_attributes(self):
        return {
            "classes": [
                {"time": c.start.strftime("%H:%M"), "activity": c.activity,
                 "waiting": c.waiting}
                for c in self._classes if c.is_booked or c.waiting
            ]
        }
