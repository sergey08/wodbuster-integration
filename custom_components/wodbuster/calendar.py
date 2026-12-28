"""Calendar with the member's bookings."""

from datetime import datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .entity import WodBusterEntity
from .sensor import _upcoming_bookings


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([BookingsCalendar(coordinator)])


class BookingsCalendar(WodBusterEntity, CalendarEntity):
    _attr_icon = "mdi:calendar-check"
    _attr_translation_key = "bookings_calendar"

    def __init__(self, coordinator):
        super().__init__(coordinator, "bookings_calendar")

    def _events(self):
        now = dt_util.now()
        events = []
        for start, gym_class in _upcoming_bookings(self.coordinator, self.agendas):
            summary = gym_class.activity
            if gym_class.waiting:
                summary = f"{summary} (waiting list)"
            events.append(CalendarEvent(
                start=start, end=start + timedelta(hours=1),
                summary=summary, uid=f"{gym_class.day}-{gym_class.id}"))
        return events

    @property
    def event(self):
        events = self._events()
        now = dt_util.now()
        upcoming = [e for e in events if e.end >= now]
        return upcoming[0] if upcoming else None

    async def async_get_events(self, hass, start_date, end_date):
        return [e for e in self._events()
                if e.end >= start_date and e.start <= end_date]
