"""Pure automatic-booking decisions (no Home Assistant imports, testable)."""

from dataclasses import dataclass
from datetime import datetime, time, timedelta

from .const import (STATE_BOOKABLE, STATE_BOOKED, STATE_CHANGEABLE,
                    STATE_FINISHED, STATE_FULL, WEEKDAY_KEYS)


def parse_time(raw, fallback=None):
    """Parse "HH:MM" (seconds allowed); None when empty/invalid."""
    if raw is None:
        return fallback
    text = str(raw).strip()
    if not text:
        return None
    try:
        hour, minute = (int(part) for part in text.split(":")[:2])
        return time(hour, minute)
    except (ValueError, TypeError):
        return fallback


def migrated_day_times(options):
    """Per-day times, migrating the old fixed time + weekdays.

    Existing entries only have auto_time/auto_weekdays (e.g. Mon-Fri
    14:15); those days keep that time and the rest stay off, so
    switching to per-day mode loses nothing.
    """
    stored = options.get("auto_day_times")
    if isinstance(stored, dict) and stored:
        return {key: (str(stored.get(key) or "").strip()[:5]
                      if parse_time(stored.get(key)) else "")
                for key in WEEKDAY_KEYS}
    at = parse_time(options.get("auto_time"), time(14, 15))
    raw_days = options.get("auto_weekdays") or ["mon", "tue", "wed", "thu", "fri"]
    return {key: (at.strftime("%H:%M") if key in raw_days else "")
            for key in WEEKDAY_KEYS}


def migrated_day_enabled(options):
    """Days marked for pre-booking in per-day mode.

    Stored explicitly since the card got a mark per day, so an
    unmarked day keeps its hour for when it is marked again.
    Older entries derive the marks from the days with a time.
    """
    stored = options.get("auto_day_enabled")
    if isinstance(stored, (list, tuple)):
        return [key for key in WEEKDAY_KEYS if key in stored]
    times = migrated_day_times(options)
    return [key for key in WEEKDAY_KEYS if times[key]]


def _norm_time(raw):
    parsed = parse_time(raw)
    return parsed.strftime("%H:%M") if parsed else None


def validate_auto_config(data, current=None):
    """Validate a pre-booking config sent from the card.

    Returns the options patch to store, or raises ValueError with a
    short error key the service localizes. Both schedule sections
    are stored as sent, so switching mode in the card or in the
    integration options never loses the other section. Missing
    fields fall back to the stored options.
    """
    current = current or {}
    mode = data.get("auto_mode", current.get("auto_mode", "fixed"))
    if mode not in ("fixed", "per_day"):
        raise ValueError("invalid_mode")
    auto_time = _norm_time(data.get(
        "auto_time", current.get("auto_time", "14:15")))
    if auto_time is None:
        raise ValueError("invalid_time")
    raw_days = data.get("auto_weekdays",
                        current.get("auto_weekdays",
                                    ["mon", "tue", "wed", "thu", "fri"]))
    if (not isinstance(raw_days, (list, tuple))
            or any(day not in WEEKDAY_KEYS for day in raw_days)):
        raise ValueError("invalid_weekdays")
    weekdays = [day for day in WEEKDAY_KEYS if day in raw_days]
    if mode == "fixed" and not weekdays:
        raise ValueError("no_days")
    raw_day_times = data.get("auto_day_times")
    if raw_day_times is None:
        day_times = migrated_day_times(current)
    elif not isinstance(raw_day_times, dict):
        raise ValueError("invalid_time")
    else:
        day_times = {}
        for key in WEEKDAY_KEYS:
            raw = str(raw_day_times.get(key) or "").strip()
            if not raw:
                day_times[key] = ""
                continue
            normalized = _norm_time(raw)
            if normalized is None:
                raise ValueError("invalid_time")
            day_times[key] = normalized
    raw_enabled = data.get("auto_day_enabled")
    if raw_enabled is None:
        day_enabled = [key for key in WEEKDAY_KEYS if day_times[key]]
    elif (not isinstance(raw_enabled, (list, tuple))
            or any(day not in WEEKDAY_KEYS for day in raw_enabled)):
        raise ValueError("invalid_weekdays")
    else:
        day_enabled = [key for key in WEEKDAY_KEYS if key in raw_enabled]
    if mode == "per_day" and not any(day_times[key] for key in day_enabled):
        raise ValueError("no_days")
    sunday_mode = data.get("sunday_mode",
                           current.get("sunday_mode", "auto"))
    if sunday_mode not in ("auto", "fixed"):
        raise ValueError("invalid_sunday_mode")
    sunday_time = _norm_time(data.get(
        "sunday_time", current.get("sunday_time", "18:00")))
    if sunday_time is None:
        raise ValueError("invalid_sunday_time")
    return {
        "auto_mode": mode,
        "auto_time": auto_time,
        "auto_weekdays": weekdays,
        "auto_day_times": day_times,
        "auto_day_enabled": day_enabled,
        "sunday_mode": sunday_mode,
        "sunday_time": sunday_time,
    }


@dataclass(frozen=True)
class AutoRule:
    enabled: bool = False
    at: time = time(14, 15)
    weekdays: tuple = (0, 1, 2, 3, 4)  # Monday..Friday
    waitlist: bool = True
    activity: str | None = None  # optional filter; activity changes by day
    mode: str = "fixed"  # "fixed" same time, or "per_day"
    day_times: tuple = (None,) * 7  # per weekday Monday..Sunday, None = off
    sunday_mode: str = "auto"  # "auto" poll Sunday afternoon, or "fixed"
    sunday_time: time = time(18, 0)

    def time_for(self, weekday):
        """Automatic-booking time for a weekday, or None when off."""
        if self.mode == "per_day":
            return self.day_times[weekday]
        return self.at if weekday in self.weekdays else None

    @classmethod
    def from_options(cls, options):
        at = parse_time(options.get("auto_time"), time(14, 15)) or time(14, 15)
        raw_days = options.get("auto_weekdays") or ["mon", "tue", "wed", "thu", "fri"]
        weekdays = tuple(
            WEEKDAY_KEYS.index(d) for d in raw_days if d in WEEKDAY_KEYS) or (0, 1, 2, 3, 4)
        activity = options.get("auto_activity") or None
        per_day = migrated_day_times(options)
        marked = migrated_day_enabled(options)
        return cls(
            enabled=options.get("auto_enabled") is True,
            at=at,
            weekdays=weekdays,
            waitlist=options.get("auto_waitlist", True) is not False,
            activity=activity.strip() if isinstance(activity, str) and activity.strip() else None,
            mode="per_day" if options.get("auto_mode") == "per_day" else "fixed",
            # Unmarked days keep their stored hour in the options
            # but never pre-book: the rule only sees marked days.
            day_times=tuple(parse_time(per_day[key]) if key in marked else None
                            for key in WEEKDAY_KEYS),
            sunday_mode="fixed" if options.get("sunday_mode") == "fixed" else "auto",
            sunday_time=parse_time(options.get("sunday_time"), time(18, 0)) or time(18, 0),
        )


def auto_summary(rule, lang="es"):
    """Short readable schedule, e.g. "L-V 14:15" or "L 14:15 · X 18:30"."""
    letters = (["L", "M", "X", "J", "V", "S", "D"] if lang == "es"
               else ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
    if rule.mode != "per_day":
        days = sorted(rule.weekdays)
        label = ""
        if days:
            contiguous = days == list(range(days[0], days[-1] + 1))
            if contiguous and len(days) > 2:
                label = f"{letters[days[0]]}-{letters[days[-1]]}"
            else:
                label = "·".join(letters[d] for d in days) if lang == "es" \
                    else ", ".join(letters[d] for d in days)
        return f"{label} {rule.at:%H:%M}".strip()
    parts = [f"{letters[d]} {rule.day_times[d]:%H:%M}"
             for d in range(7) if rule.day_times[d] is not None]
    return " · ".join(parts)


@dataclass(frozen=True)
class AutoAction:
    action: str  # "book" or "waitlist_join"
    gym_class: object


def week_dates(today):
    """Monday..Sunday of the week containing ``today``."""
    monday = today - timedelta(days=today.weekday())
    return [monday + timedelta(days=i) for i in range(7)]


def agenda_dates(now, rule=None):
    """Dates to poll: current week, plus next week once it may open.

    Automatic Sunday mode polls next week from Sunday 12:00, when the
    gym opens it during the afternoon. Fixed Sunday mode only starts
    at the configured Sunday time, as the member asked.
    """
    dates = week_dates(now.date())
    if now.weekday() == 6:
        start = time(12, 0)
        if rule is not None and rule.sunday_mode == "fixed":
            start = rule.sunday_time
        if now.time() >= start:
            monday = dates[0] + timedelta(days=7)
            dates = dates + [monday + timedelta(days=i) for i in range(7)]
    return dates


SUNDAY_RETRY_MINUTES = 120


def poll_minutes(now, base_minutes, rule=None):
    """Poll faster while the new week is opening on Sunday.

    Automatic mode: every 5 minutes Sunday 12:00-23:00. Fixed mode:
    wake up at the configured time, then retry every 5 minutes for
    two hours if the week has not opened yet.
    """
    base = max(5, int(base_minutes or 30))
    if now.weekday() != 6:
        return base
    if rule is not None and rule.sunday_mode == "fixed":
        target = datetime.combine(now.date(), rule.sunday_time, tzinfo=now.tzinfo)
        if now < target:
            until = int((target - now).total_seconds() // 60)
            return max(1, min(base, until))
        if now <= target + timedelta(minutes=SUNDAY_RETRY_MINUTES):
            return 5
        return base
    if 12 <= now.hour < 23:
        return 5
    return base


def sunday_fixed_failed(agendas, rule, manual_cancellations, now):
    """Next-week targets still unbooked after the fixed-Sunday retries.

    True only in fixed Sunday mode, once the two-hour retry window
    has passed and a configured day next week is neither booked nor
    waiting nor manually cancelled: the week probably never opened
    or the class was not bookable, so the member gets one warning.
    """
    if not rule.enabled or rule.sunday_mode != "fixed" or now.weekday() != 6:
        return False
    target = datetime.combine(now.date(), rule.sunday_time, tzinfo=now.tzinfo)
    if now <= target + timedelta(minutes=SUNDAY_RETRY_MINUTES):
        return False
    monday = now.date() + timedelta(days=1)
    for offset in range(7):
        day = monday + timedelta(days=offset)
        wanted = rule.time_for(day.weekday())
        agenda = agendas.get(day)
        if wanted is None or agenda is None:
            continue
        if any(c.is_booked or c.waiting for c in agenda.classes):
            continue
        for gym_class in agenda.classes:
            if gym_class.start != wanted:
                continue
            if cancelled_key(gym_class) in manual_cancellations:
                continue
            if gym_class.state not in (STATE_BOOKED, STATE_CHANGEABLE):
                return True
    return False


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
        wanted = rule.time_for(day.weekday())
        if wanted is None:
            continue
        # Already booked that day (any hour): automatic booking must
        # never move or duplicate a manual booking. A "Cambiable"
        # target means exactly that situation, so it never acts.
        if any(c.is_booked for c in agendas[day].classes):
            continue
        for gym_class in agendas[day].classes:
            if gym_class.start != wanted:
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
        wanted = rule.time_for(day.weekday())
        if wanted is None:
            continue
        if day not in (now.date(), now.date() + timedelta(days=1)):
            continue
        for gym_class in agendas[day].classes:
            if gym_class.start != wanted:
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
