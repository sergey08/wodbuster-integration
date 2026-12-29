"""Move a same-day booking: book the new class, then cancel the old.

WodBuster has a Calendario_Mover handler upstream, but no public
project documents its parameters (wodbuster-cli does not use it), so
guessing them against a real account is worse than the two known
handlers. Order matters: the new booking is confirmed first and the
old one cancelled only after, so a failure never leaves the member
without a booking. If the new class is full, nothing is touched and
the caller can offer the waiting list while keeping the old booking.

Every step is logged (action, date, time, activity, result; never
personal data and never the rotating class Id token) and, when a ``reload_day`` callable is given, the
agenda is re-read after booking to verify the new booking really
landed before the old one is cancelled, and again before retrying
a failed cancellation so a retry never duplicates anything.
"""

import asyncio
import logging

from .models import find_class

_LOGGER = logging.getLogger(__name__)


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
        if gym_class.is_booked
        and gym_class.stable_key != target.stable_key
        and not (now is not None and gym_class.is_past(now))
    ]


def _text(spanish, es, en):
    return es if spanish else en


def _summary(gym_class):
    return {
        "date": gym_class.day.isoformat(),
        "time": gym_class.start.strftime("%H:%M"),
        "activity": gym_class.activity,
    }


def _find(agenda, reference):
    """Fresh copy of ``reference`` in a reloaded agenda.

    The Id token rotates on every load, so after a reload the class
    is located by its stable identity (time + activity).
    """
    if agenda is None:
        return None
    return find_class(agenda.classes, reference.id,
                      reference.start, reference.activity)


async def _reload(reload_day, day):
    if reload_day is None:
        return None
    try:
        return await reload_day(day)
    except Exception as err:  # verification is best effort
        _LOGGER.debug("WodBuster move: agenda reload failed (%s)",
                      type(err).__name__)
        return None


async def book_replacing_same_day(api, agendas, target, *,
                                  confirm_cancel=False, now=None,
                                  reload_day=None, spanish=False):
    """Book ``target``; cancel other same-day bookings after it lands.

    Returns a result dict for the service response / card notice.
    Raises MoveBlocked before touching anything when the target is
    full or WodBuster rejects it (with its reason when it gives
    one), and MovePartial when the new booking succeeded but an old
    cancellation did not (member keeps both, never none).
    """
    others = same_day_bookings(agendas, target, now)
    _LOGGER.debug(
        "WodBuster move: book %s on %s at %s (state %r), %d other "
        "same-day booking(s) to cancel after",
        target.activity, target.day.isoformat(),
        target.start.strftime("%H:%M"), target.state, len(others))
    if target.is_booked:
        _LOGGER.debug("WodBuster move: already booked, nothing to do")
        return {"booked": _summary(target), "moved_from": [],
                "cancel_failed": [], "already_booked": True}
    if others and not confirm_cancel:
        raise MoveBlocked(
            "confirmation_required: " + _text(
                spanish,
                "ya estás apuntado ese día; confirma para cambiar "
                "la reserva a esta hora",
                "you are already booked that day; confirm to move "
                "the booking to this time"))
    if others and (target.full or target.is_full_state):
        raise MoveBlocked(_text(
            spanish,
            "La clase nueva está llena; tu reserva actual se "
            "mantiene",
            "The new class is full; your existing booking was kept"))
    reply = await api.async_send("book", target)
    if not reply.get("correct"):
        reason = reply.get("reason")
        raise MoveBlocked(
            _text(spanish,
                  "WodBuster ha rechazado la nueva reserva",
                  "WodBuster rejected the new booking")
            + (f": {reason}" if reason else "")
            + _text(spanish,
                    "; tu reserva actual se mantiene",
                    "; your existing booking was kept"))
    # Verify the booking really landed before cancelling the old
    # one. A correct reply with no booking visible after a reload
    # (and one short wait + second reload) means do not cancel.
    agenda = await _reload(reload_day, target.day)
    if agenda is not None:
        landed = _find(agenda, target)
        if landed is None or not landed.is_booked:
            await asyncio.sleep(1)
            agenda = await _reload(reload_day, target.day)
            landed = _find(agenda, target) if agenda else None
        if agenda is not None and (landed is None or not landed.is_booked):
            raise MoveBlocked(_text(
                spanish,
                "WodBuster aceptó la reserva, pero aún no sale en "
                "la agenda; tu reserva actual se mantiene. "
                "Refresca y compruébalo antes de intentarlo otra vez",
                "WodBuster accepted the booking but it does not "
                "show in the agenda yet; your existing booking was "
                "kept. Refresh and check before trying again"))
        if landed is not None:
            # Fresh copies of the old bookings, with current ids/state.
            fresh = []
            for other in others:
                current = _find(agenda, other)
                if current is not None and current.is_booked:
                    fresh.append(current)
                elif current is None:
                    fresh.append(other)
                else:
                    _LOGGER.debug(
                        "WodBuster move: previous booking %s at %s "
                        "already gone, nothing to cancel",
                        other.activity, other.start.strftime("%H:%M"))
            others = fresh
    result = {"booked": _summary(target), "moved_from": [],
              "cancel_failed": [], "already_booked": False}
    for other in others:
        error = None
        for attempt in (1, 2):
            try:
                cancel = await api.async_send(
                    "cancel", other, confirm=True)
            except Exception as err:  # keep both, report the real state
                error = type(err).__name__
                _LOGGER.debug(
                    "WodBuster move: cancel %s at %s attempt %d "
                    "raised %s", other.activity,
                    other.start.strftime("%H:%M"), attempt, error)
            else:
                if cancel.get("correct"):
                    error = None
                    break
                error = (cancel.get("reason")
                         or ("confirmation_required"
                             if cancel.get("needs_confirm") else "rejected"))
                _LOGGER.debug(
                    "WodBuster move: cancel %s at %s attempt %d "
                    "rejected: %s", other.activity,
                    other.start.strftime("%H:%M"), attempt, error)
            if attempt == 1:
                # Re-read before retrying: if it is already gone,
                # the first cancel landed despite the reply.
                agenda = await _reload(reload_day, other.day)
                current = _find(agenda, other) if agenda else None
                if agenda is not None and (current is None
                                           or not current.is_booked):
                    error = None
                    break
                if current is not None:
                    other = current
                await asyncio.sleep(1)
        if error is None:
            result["moved_from"].append(_summary(other))
        else:
            result["cancel_failed"].append(
                {**_summary(other), "error": error})
    _LOGGER.debug("WodBuster move: done, moved_from=%s cancel_failed=%s",
                  [m["time"] for m in result["moved_from"]],
                  [m["time"] for m in result["cancel_failed"]])
    if result["cancel_failed"]:
        failed = ", ".join(
            f"{m['time']} ({m['error']})" for m in result["cancel_failed"])
        raise MovePartial(
            _text(
                spanish,
                "Reservada la clase nueva, pero no se pudo borrar "
                f"la anterior ({failed}); estás apuntado en las "
                "dos, borra una a mano",
                "Booked the new class, but cancelling the previous "
                f"one failed for {failed}; you are booked in both, "
                "cancel one by hand"),
            result)
    return result
