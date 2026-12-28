"""Move a same-day booking: book the new class, then cancel the old.

WodBuster has a Calendario_Mover handler upstream, but no public
project documents its parameters (wodbuster-cli does not use it), so
guessing them against a real account is worse than the two known
handlers. Order matters: the new booking is confirmed first and the
old one cancelled only after, so a failure never leaves the member
without a booking. If the new class is full, nothing is touched and
the caller can offer the waiting list while keeping the old booking.
"""


class MoveBlocked(Exception):
    """The new class cannot take the member; old booking untouched."""


class MovePartial(Exception):
    """New booking made, but cancelling an old one failed.

    The member is booked in both; ``result`` says exactly what
    happened so the card can show the real state.
    """

    def __init__(self, message, result):
        super().__init__(message)
        self.result = result


def same_day_bookings(agendas, target, now=None):
    """Other classes that day the member is booked into (not waiting)."""
    agenda = (agendas or {}).get(target.day)
    if agenda is None:
        return []
    return [
        gym_class for gym_class in agenda.classes
        if gym_class.is_booked and gym_class.id != target.id
        and not (now is not None and gym_class.is_past(now))
    ]


def _summary(gym_class):
    return {
        "class_id": gym_class.id,
        "date": gym_class.day.isoformat(),
        "time": gym_class.start.strftime("%H:%M"),
        "activity": gym_class.activity,
    }


async def book_replacing_same_day(api, agendas, target, *,
                                  confirm_cancel=False, now=None):
    """Book ``target``; cancel other same-day bookings after it lands.

    Returns a result dict for the service response / card notice.
    Raises MoveBlocked before touching anything when the target is
    full, and MovePartial when the new booking succeeded but an old
    cancellation did not (member keeps both, never none).
    """
    others = same_day_bookings(agendas, target, now)
    if others and (target.full or target.is_full_state):
        raise MoveBlocked(
            "the new class is full; your existing booking was kept")
    reply = await api.async_send("book", target)
    if not reply.get("correct"):
        raise MoveBlocked("WodBuster rejected the new booking; "
                          "your existing booking was kept")
    result = {"booked": _summary(target), "moved_from": [],
              "cancel_failed": []}
    for other in others:
        try:
            cancel = await api.async_send(
                "cancel", other, confirm=confirm_cancel)
        except Exception as err:  # keep both, report the real state
            result["cancel_failed"].append(
                {**_summary(other), "error": type(err).__name__})
            continue
        if cancel.get("correct"):
            result["moved_from"].append(_summary(other))
        else:
            reason = ("confirmation_required" if cancel.get("needs_confirm")
                      else "rejected")
            result["cancel_failed"].append(
                {**_summary(other), "error": reason})
    if result["cancel_failed"]:
        raise MovePartial(
            "booked the new class, but cancelling the previous one "
            "failed; you are booked in both, cancel one by hand",
            result)
    return result
