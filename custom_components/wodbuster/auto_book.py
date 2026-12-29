"""Pure automatic-booking decisions (no Home Assistant imports, testable)."""

from dataclasses import dataclass
from datetime import datetime, time, timedelta

from .const import (STATE_BOOKABLE, STATE_BOOKED, STATE_CHANGEABLE,
                    STATE_FINISHED, STATE_FULL, WEEKDAY_KEYS)


@dataclass(frozen=True)
class AutoRule:
    enabled: bool = False
    at: time = time(14, 15)
    weekdays: tuple = (0, 1, 2, 3, 4)  # Monday..Friday
    waitlist: bool = True
    activity: str | None = None  # optional filter; activity changes by day

    @classmethod
    def from_options(cls, options):
        raw_time = str(options.get("auto_time") or "14:15")
        try:
            hour, minute = (int(p) for p in raw_time.split(":")[:2])
            at = time(hour, minute)
        except (ValueError, TypeError):
            at = time(14, 15)
        raw_days = options.get("auto_weekdays") or ["mon", "tue", "wed", "thu", "fri"]
        weekdays = tuple(
            WEEKDAY_KEYS.index(d) for d in raw_days if d in WEEKDAY_KEYS) or (0, 1, 2, 3, 4)
        activity = options.get("auto_activity") or None
        return cls(
            enabled=options.get("auto_enabled") is True,
            at=at,
            weekdays=weekdays,
            waitlist=options.get("auto_waitlist", True) is not False,
            activity=activity.strip() if isinstance(activity, str) and activity.strip() else None,
        )


@dataclass(frozen=True)
class AutoAction:
    action: str  # "book" or "waitlist_join"
    gym_class: object


def week_dates(today):
    """Monday..Sunday of the week containing ``today``."""
    monday = today - timedelta(days=today.weekday())
    return [monday + timedelta(days=i) for i in range(7)]


def agenda_dates(now):
    """Dates to poll: current week, plus next week on Sunday afternoon.

    The gym only allows booking the current week; the new week opens on
    Sunday afternoon, so from Sunday 12:00 local time we also poll next
    Monday..Sunday to catch the opening and auto-book.
    """
    dates = week_dates(now.date())
    if now.weekday() == 6 and now.hour >= 12:
        monday = dates[0] + timedelta(days=7)
        dates = dates + [monday + timedelta(days=i) for i in range(7)]
    return dates


def poll_minutes(now, base_minutes):
    """Poll faster on Sunday afternoon, when the new week opens."""
    if now.weekday() == 6 and 12 <= now.hour < 23:
        return 5
    return max(5, int(base_minutes or 30))


def cancelled_key(gym_class):
    """Stable manual-cancellation key: date, time and activity.

    Never the class Id: that token rotates on every agenda load,
    which would let the automatic booking re-book a class the
    member cancelled by hand.
    """
    day, start, activity = gym_class.stable_key
    return f"{day}:{start}:{activity}"


def decide(agendas, rule, manual_cancellations, now):
    """Return the auto-booking actions to perform now.

    ``agendas`` maps date -> DayAgenda. ``manual_cancellations`` is a set
    of ``cancelled_key`` strings: a class the user cancelled by hand is
    never re-booked that day. Past classes and already booked/waiting
    classes are skipped; a full class joins the waiting list when the
    rule allows it.
    """
    if not rule.enabled:
        return []
    actions = []
    for day in sorted(agendas):
        if day.weekday() not in rule.weekdays:
            continue
        # Already booked that day (any hour): automatic booking must
        # never move or duplicate a manual booking. A "Cambiable"
        # target means exactly that situation, so it never acts.
        if any(c.is_booked for c in agendas[day].classes):
            continue
        for gym_class in agendas[day].classes:
            if gym_class.start != rule.at:
                continue
            if rule.activity and gym_class.activity.casefold() != rule.activity.casefold():
                continue
            if datetime.combine(day, gym_class.start, tzinfo=now.tzinfo) <= now:
                continue
            if cancelled_key(gym_class) in manual_cancellations:
                continue
            if gym_class.state == STATE_BOOKABLE:
                actions.append(AutoAction("book", gym_class))
            elif gym_class.state == STATE_FULL and rule.waitlist and not gym_class.waiting:
                actions.append(AutoAction("waitlist_join", gym_class))
    return actions


def not_booked_targets(agendas, rule, manual_cancellations, now):
    """Rule classes today/tomorrow the user is not booked or waiting for.

    Used for the "you are not signed up" warning. Manual cancellations
    and finished classes never warn.
    """
    targets = []
    for day in sorted(agendas):
        if day.weekday() not in rule.weekdays:
            continue
        if day not in (now.date(), now.date() + timedelta(days=1)):
            continue
        for gym_class in agendas[day].classes:
            if gym_class.start != rule.at:
                continue
            if rule.activity and gym_class.activity.casefold() != rule.activity.casefold():
                continue
            if gym_class.state in (STATE_BOOKED, STATE_CHANGEABLE,
                                   STATE_FINISHED) or gym_class.waiting:
                continue
            if datetime.combine(day, gym_class.start, tzinfo=now.tzinfo) <= now:
                continue
            if cancelled_key(gym_class) in manual_cancellations:
                continue
            targets.append(gym_class)
    return targets
