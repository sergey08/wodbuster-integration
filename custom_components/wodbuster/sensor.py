"""Sensors: agenda per weekday, next booking and credits."""

from datetime import datetime, time, timedelta, timezone

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.util import dt as dt_util

from .auto_book import week_dates
from .const import DOMAIN, WEEKDAY_KEYS
from .entity import WodBusterEntity

DAY_NAMES = {
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "es": ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"],
}


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [AgendaSensor(coordinator, i) for i in range(7)]
    entities += [NextBookingSensor(coordinator), CreditsSensor(coordinator),
                 BookingsSensor(coordinator)]
    async_add_entities(entities)


class AgendaSensor(WodBusterEntity, SensorEntity):
    """Classes of one weekday of the current week (date in attributes)."""

    _attr_icon = "mdi:calendar-clock"
    _attr_translation_key = "agenda"
    # Attendee names/photos live in "classes": never record them.
    _unrecorded_attributes = frozenset({"classes", "next_classes"})

    def __init__(self, coordinator, weekday):
        super().__init__(coordinator, f"agenda_{WEEKDAY_KEYS[weekday]}")
        self._weekday = weekday

    @property
    def _day(self):
        return week_dates(dt_util.now().date())[self._weekday]

    @property
    def _agenda(self):
        return self.agendas.get(self._day)

    @property
    def name(self):
        lang = (self.hass.config.language or "en")[:2] if self.hass else "en"
        names = DAY_NAMES.get(lang, DAY_NAMES["en"])
        return f"{names[self._weekday]} {self._day.strftime('%d/%m')}"

    @property
    def native_value(self):
        agenda = self._agenda
        return len(agenda.classes) if agenda else None

    @property
    def extra_state_attributes(self):
        agenda = self._agenda
        show = self.coordinator.entry.options.get("show_attendees", True) is not False
        return {
            "wodbuster_day": True,
            **self.account_attrs,
            "gym_name": (self.coordinator.data or {}).get("gym_name"),
            "box": self.coordinator.api.box,
            "date": self._day.isoformat(),
            "weekday": self._weekday,
            "published": agenda.published if agenda else False,
            "waitlist_auto_book": self.coordinator.entry.options.get(
                "waitlist_auto_book", True) is not False,
            "opens_in_seconds": agenda.opens_in_seconds if agenda else None,
            "classes": [c.as_dict(show_attendees=show)
                        for c in (agenda.classes if agenda else ())],
            **self._next_week_attrs(show),
        }

    def _next_week_attrs(self, show):
        # On Sunday afternoon the coordinator also polls next week so the
        # card can show it as soon as the gym publishes it.
        next_day = self._day + timedelta(days=7)
        agenda = self.agendas.get(next_day)
        if agenda is None:
            return {}
        return {
            "next_date": next_day.isoformat(),
            "next_published": agenda.published,
            "next_classes": [c.as_dict(show_attendees=show)
                             for c in agenda.classes],
        }


def _upcoming_bookings(coordinator, agendas):
    now = dt_util.now()
    found = []
    for day in sorted(agendas):
        for gym_class in agendas[day].classes:
            if not (gym_class.is_booked or gym_class.waiting):
                continue
            start = datetime.combine(day, gym_class.start, tzinfo=now.tzinfo)
            if start + timedelta(hours=2) >= now:
                found.append((start, gym_class))
    found.sort(key=lambda item: item[0])
    return found


class NextBookingSensor(WodBusterEntity, SensorEntity):
    _attr_icon = "mdi:dumbbell"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_translation_key = "next_booking"
    _unrecorded_attributes = frozenset({"attendees"})

    def __init__(self, coordinator):
        super().__init__(coordinator, "next_booking")

    @property
    def _next(self):
        upcoming = _upcoming_bookings(self.coordinator, self.agendas)
        return upcoming[0] if upcoming else None

    @property
    def native_value(self):
        nxt = self._next
        return nxt[0].astimezone(timezone.utc) if nxt else None

    @property
    def extra_state_attributes(self):
        nxt = self._next
        if not nxt:
            return {}
        gym_class = nxt[1]
        show = self.coordinator.entry.options.get("show_attendees", True) is not False
        attrs = gym_class.as_dict(show_attendees=show)
        attrs.pop("attendees", None) if not show else None
        return attrs


class CreditsSensor(WodBusterEntity, SensorEntity):
    _attr_icon = "mdi:ticket-confirmation-outline"
    _attr_translation_key = "credits"
    _attr_native_unit_of_measurement = "credits"

    def __init__(self, coordinator):
        super().__init__(coordinator, "credits")

    @property
    def native_value(self):
        info = self.services_info
        return info.credits if info else None

    @property
    def extra_state_attributes(self):
        info = self.services_info
        if not info:
            return {}
        # The card header finds its plan line by this marker. Only
        # fields WodBuster actually returned are non-null: the known
        # Master_MisServicios body has credits and their expiry, the
        # booking window, courtesy days and direct-debit flag, but
        # no plan name and no next-payment date.
        return {
            "wodbuster_plan": True,
            **self.account_attrs,
            "gym_name": (self.coordinator.data or {}).get("gym_name"),
            "box": self.coordinator.api.box,
            "plan_name": info.plan_name,
            "credits": info.credits,
            "expires": info.credits_expires.isoformat() if info.credits_expires else None,
            "next_payment": info.next_payment.isoformat() if info.next_payment else None,
            "courtesy_days": info.courtesy_days,
            "direct_debit": info.direct_debit,
            "window_start": info.start.isoformat() if info.start else None,
            "window_end": info.end.isoformat() if info.end else None,
        }


class BookingsSensor(WodBusterEntity, SensorEntity):
    _attr_icon = "mdi:clipboard-check-outline"
    _attr_translation_key = "bookings"
    _unrecorded_attributes = frozenset({"bookings"})

    def __init__(self, coordinator):
        super().__init__(coordinator, "bookings")

    @property
    def native_value(self):
        return len(_upcoming_bookings(self.coordinator, self.agendas))

    @property
    def extra_state_attributes(self):
        return {"bookings": [
            {"date": start.date().isoformat(),
             "time": gym_class.start.strftime("%H:%M"),
             "activity": gym_class.activity,
             "waiting": gym_class.waiting,
             "class_id": gym_class.id}
            for start, gym_class in _upcoming_bookings(self.coordinator, self.agendas)
        ]}
