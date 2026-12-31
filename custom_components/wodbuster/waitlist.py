"""Waiting list that takes a freed spot by itself.

When the member is on the waiting list for a class (joined with
"Notify me" on the card, by automatic booking, or in the app) and
a poll finds a free spot, the integration books it directly and
warns the member. The waiting identity comes from two sources:
the agenda flag (``BorrableAviso``, only present while the class
state is empty) and the services reply's ``Espera`` list, which
keeps naming the class by date + time after the state flips to
bookable when a spot frees. Keying on the agenda flag alone would
lose the class exactly when it becomes bookable.

Rule with another booking that day: never move it automatically.
Which the member chose last -- the existing booking or the
waiting list -- cannot be known reliably (either may have been
made in the app), and the card's waiting-list confirmation even
offers keeping the existing booking. So a freed spot with another
booking that day only warns ("spot free, decide") and leaves the
move to the member; without another booking the spot is booked
at once. This is documented in the README and release notes.

Attempts are throttled: one try per detected spot, and after a
rejection the same class is not retried until ``RETRY_AFTER`` has
passed, so a WodBuster refusal never becomes a loop.
"""

from dataclasses import dataclass
from datetime import timedelta

from .move import same_day_bookings

RETRY_AFTER = timedelta(minutes=15)


@dataclass(frozen=True)
class WaitlistCandidate:
    gym_class: object
    action: str  # "book" (take it) or "notify_only" (other booking)
    others: tuple = ()


def _waiting_keys(agendas, services):
    """(day, start) pairs the member is waiting for."""
    keys = set()
    for booking in getattr(services, "bookings", ()) or ():
        if booking.waiting:
            keys.add((booking.day, booking.start))
    for agenda in (agendas or {}).values():
        for gym_class in agenda.classes:
            if gym_class.waiting:
                keys.add((gym_class.day, gym_class.start))
    return keys


def decide_waitlist(agendas, services, now, *, enabled=True,
                    attempts=None, retry_after=RETRY_AFTER):
    """Classes on the waiting list that now have a free spot.

    ``attempts`` maps stable_key -> datetime of the last failed
    try; a class inside the retry window is skipped. Past or
    already-booked classes and classes without free spots yield
    nothing.
    """
    if not enabled:
        return []
    attempts = attempts or {}
    candidates = []
    for day, start in sorted(_waiting_keys(agendas, services)):
        agenda = (agendas or {}).get(day)
        if agenda is None:
            continue
        at_time = [c for c in agenda.classes if c.start == start]
        if not at_time:
            continue
        # Several activities can share an hour: the agenda waiting
        # flag names the right one; without it, a single class at
        # that time is unambiguous and anything else is not guessed.
        flagged = [c for c in at_time if c.waiting]
        if len(flagged) == 1:
            gym_class = flagged[0]
        elif len(at_time) == 1:
            gym_class = at_time[0]
        else:
            bookable = [c for c in at_time
                        if c.can_book_manually and c.free_spots > 0]
            if len(bookable) != 1:
                continue
            gym_class = bookable[0]
        if gym_class.is_booked or gym_class.is_past(now):
            continue
        if gym_class.free_spots <= 0 or gym_class.is_full_state:
            continue
        if not (gym_class.can_book_manually or gym_class.waiting):
            continue
        last = attempts.get(gym_class.stable_key)
        if last is not None and now - last < retry_after:
            continue
        others = tuple(same_day_bookings(agendas, gym_class, now))
        candidates.append(WaitlistCandidate(
            gym_class,
            "notify_only" if others else "book",
            others,
        ))
    return candidates
