"""Switch: automatic booking on/off, also toggled from the card.

Manual booking comes first: this stays off until the user turns it
on here, in the options, or from the card's own toggle. The state
lives in the entry options, so every surface agrees.
"""

from homeassistant.components.switch import SwitchEntity

from .const import (
    DEFAULT_AUTO_TIME,
    DEFAULT_AUTO_WEEKDAYS,
    DOMAIN,
    OPT_AUTO_ENABLED,
    OPT_AUTO_TIME,
    OPT_AUTO_WEEKDAYS,
)
from .auto_book import (AutoRule, auto_summary, migrated_day_enabled,
                        migrated_day_times)
from .entity import WodBusterEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([AutoBookingSwitch(coordinator)])


class AutoBookingSwitch(WodBusterEntity, SwitchEntity):
    _attr_icon = "mdi:calendar-check"
    _attr_translation_key = "auto_booking"

    def __init__(self, coordinator):
        super().__init__(coordinator, "auto_booking")

    @property
    def is_on(self):
        return self.coordinator.entry.options.get(OPT_AUTO_ENABLED) is True

    @property
    def extra_state_attributes(self):
        options = self.coordinator.entry.options
        return {
            # The card finds its toggle by this marker, not by entity id.
            "wodbuster_auto_switch": True,
            **self.account_attrs,
            "auto_time": options.get(OPT_AUTO_TIME, DEFAULT_AUTO_TIME),
            "auto_weekdays": options.get(
                OPT_AUTO_WEEKDAYS, DEFAULT_AUTO_WEEKDAYS),
            "auto_mode": options.get("auto_mode", "fixed"),
            "auto_day_times": migrated_day_times(options),
            "auto_day_enabled": migrated_day_enabled(options),
            "sunday_mode": options.get("sunday_mode", "auto"),
            "sunday_time": str(options.get("sunday_time", "18:00"))[:5],
            "auto_summary_es": auto_summary(AutoRule.from_options(options), "es"),
            "auto_summary_en": auto_summary(AutoRule.from_options(options), "en"),
        }

    async def _async_set(self, enabled):
        entry = self.coordinator.entry
        if self.is_on is enabled:
            return
        self.hass.config_entries.async_update_entry(
            entry, options={**entry.options, OPT_AUTO_ENABLED: enabled})
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs):
        await self._async_set(True)

    async def async_turn_off(self, **kwargs):
        await self._async_set(False)
