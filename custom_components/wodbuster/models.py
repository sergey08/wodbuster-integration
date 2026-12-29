"""Data types for WodBuster classes, agendas and bookings."""

from dataclasses import dataclass, field
from datetime import date, datetime, time, timezone


@dataclass(frozen=True)
class Attendee:
    """One person signed up for a class, as shown by the app."""

    id: str
    name: str
    photo: str | None = None

    def as_dict(self):
        return {"id": self.id, "name": self.name, "photo": self.photo}


@dataclass(frozen=True)
class GymClass:
    """One bookable class on one day."""

    id: str
    day: date
    start: time
    activity: str
    capacity: int
    attendees: tuple = ()
    state: str = ""
    waiting: bool = False
    waitlist_count: int = 0

    @property
    def booked_count(self):
        return len(self.attendees)

    @property
    def free_spots(self):
        return max(0, self.capacity - self.booked_count)

    @property
    def full(self):
        return self.capacity > 0 and self.booked_count >= self.capacity

    @property
    def is_booked(self):
        return self.state == "Borrable"

    @property
    def is_bookable(self):
        return self.state == "Inscribible"

    @property
    def is_changeable(self):
        """Booked at another hour that day: moving here is allowed."""
        return self.state == "Cambiable"

    @property
    def can_book_manually(self):
        return self.state in ("Inscribible", "Cambiable")

    @property
    def is_full_state(self):
        return self.state == "Avisable"

    @property
    def is_finished(self):
        return self.state == "Finalizada"

    def is_past(self, now):
        """True once the class start has passed (local wall time) or it finished."""
        if self.is_finished:
            return True
        local_now = now.replace(tzinfo=None) if now.tzinfo else now
        return datetime.combine(self.day, self.start) <= local_now

    @property
    def stable_key(self):
        """Identity that survives agenda reloads.

        WodBuster's class Id is an opaque token that rotates on
        every agenda load, so nothing may key on it across loads:
        date + start time + activity is the stable identity.
        """
        return (self.day.isoformat(), self.start.strftime("%H:%M"),
                self.activity.strip().casefold())

    @property
    def start_datetime(self):
        return datetime.combine(self.day, self.start, tzinfo=timezone.utc)

    def as_dict(self, show_attendees=True):
        data = {
            "id": self.id,
            "date": self.day.isoformat(),
            "time": self.start.strftime("%H:%M"),
            "activity": self.activity,
            "capacity": self.capacity,
            "booked": self.booked_count,
            "free": self.free_spots,
            "full": self.full,
            "state": self.state,
            "booked_by_me": self.is_booked,
            "waiting": self.waiting,
            "waitlist_count": self.waitlist_count,
        }
        if show_attendees:
            data["attendees"] = [a.as_dict() for a in self.attendees]
        return data


def find_class(classes, class_id=None, start=None, activity=None):
    """Locate a class in a freshly loaded agenda.

    The rotating Id token is tried first; when it no longer matches
    (it changes on every load), fall back to the stable identity:
    start time plus activity. Without an activity, a single class
    at that time still matches; an ambiguous time does not guess.
    """
    classes = tuple(classes or ())
    if class_id is not None:
        for gym_class in classes:
            if gym_class.id == str(class_id):
                return gym_class
    if start is None:
        return None
    if isinstance(start, str):
        try:
            hour, minute = (int(part) for part in start.split(":")[:2])
            start = time(hour, minute)
        except (ValueError, TypeError):
            return None
    at_time = [c for c in classes if c.start == start]
    if activity:
        wanted = str(activity).strip().casefold()
        matches = [c for c in at_time
                   if c.activity.strip().casefold() == wanted]
        return matches[0] if len(matches) == 1 else None
    return at_time[0] if len(at_time) == 1 else None


@dataclass(frozen=True)
class DayAgenda:
    """All classes of one day plus publication info."""

    day: date
    classes: tuple = ()
    opens_in_seconds: float | None = None

    def find(self, class_id=None, start=None, activity=None):
        return find_class(self.classes, class_id, start, activity)

    @property
    def published(self):
        return bool(self.classes) or self.opens_in_seconds is None


@dataclass(frozen=True)
class Booking:
    id: str
    day: date
    start: time
    waiting: bool = False
    activity: str | None = None


@dataclass(frozen=True)
class ServicesInfo:
    """Bookings window and credits from Master_MisServicios."""

    start: date | None = None
    end: date | None = None
    credits: int | None = None
    credits_expires: date | None = None
    bookings: tuple = field(default_factory=tuple)
    # Plan fields Master_MisServicios may carry. The known body has no
    # plan name or next-payment date; those stay None unless the gym's
    # reply actually includes them (never invented).
    plan_name: str | None = None
    next_payment: date | None = None
    courtesy_days: int | None = None
    direct_debit: bool | None = None
