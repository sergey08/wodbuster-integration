"""Move a same-day booking: cancel the old, book the new, with a net.

WodBuster rejects booking a second class the same day while a
booking already exists (validated against a real account
2026-12-29: 13 free spots, still rejected), so booking the new
class first does not work. Its Calendario_Mover handler exists
upstream, but its parameters are not verifiable without guessing
against a real account: the Android app is a WebView with no
handler strings, the public box page ships no booking JS, and no
public project documents them.

So the move is: verify the new class has free spots on a fresh
agenda, cancel the previous booking, book the new class
immediately and verify it landed. If booking fails, the previous
booking is re-booked at once and the real verified state is
reported; if even that fails, the error says so urgently instead
of leaving the member silently without a booking. A full new
class touches nothing and the caller can offer the waiting list
while keeping the old booking.

Every step is logged (action, date, time, activity, result; never
personal data and never the rotating class Id token).
"""

import asyncio
import logging

from .models import find_class

_LOGGER = logging.getLogger(__name__)


class MoveBlocked(Exception):
    """The move did not happen; the old booking is in place."""


class MovePartial(Exception):
    """The move half-happened; ``result`` says the real state."""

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


async def _send(api, action, gym_class, *, confirm=False):
    """One write; returns (reply, error_text). Never raises."""
    try:
        reply = await api.async_send(action, gym_class, confirm=confirm)
    except Exception as err:
        _LOGGER.debug("WodBuster move: %s %s at %s raised %s",
                      action, gym_class.activity,
                      gym_class.start.strftime("%H:%M"),
                      type(err).__name__)
        return None, type(err).__name__
    if reply.get("correct"):
        return reply, None
    reason = reply.get("reason")
    error = reason or ("confirmation_required"
                       if reply.get("needs_confirm") else "rejected")
    _LOGGER.debug("WodBuster move: %s %s at %s rejected: %s",
                  action, gym_class.activity,
                  gym_class.start.strftime("%H:%M"), error)
    return reply, error


async def _restore(api, cancelled, reload_day):
    """Re-book cancelled previous bookings; returns (restored, failed)."""
    restored, failed = [], []
    agenda = await _reload(reload_day, cancelled[0].day) if cancelled else None
    for other in cancelled:
        current = _find(agenda, other)
        if current is not None and current.is_booked:
            restored.append(other)
            continue
        current = current or other
        _reply, error = await _send(api, "book", current)
        if error is None:
            restored.append(other)
        else:
            # One retry with a fresh copy before giving up.
            agenda = await _reload(reload_day, other.day)
            current = _find(agenda, other)
            if current is not None and current.is_booked:
                restored.append(other)
                continue
            current = current or other
            _reply, error = await _send(api, "book", current)
            if error is None:
                restored.append(other)
            else:
                failed.append({**_summary(other), "error": error})
    return restored, failed


async def book_replacing_same_day(api, agendas, target, *,
                                  confirm_cancel=False, now=None,
                                  reload_day=None, spanish=False):
    """Book ``target``, moving any other same-day booking to it.

    With no other booking this is a plain booking. With one, the
    order is cancel-then-book (WodBuster rejects a second booking
    the same day), guarded by a fresh free-spots check before
    cancelling and an immediate re-booking of the previous class
    if the new one fails. Raises MoveBlocked when nothing was
    lost, MovePartial when the member may be left without the
    booking they had.
    """
    others = same_day_bookings(agendas, target, now)
    _LOGGER.debug(
        "WodBuster move: book %s on %s at %s (state %r), %d other "
        "same-day booking(s)",
        target.activity, target.day.isoformat(),
        target.start.strftime("%H:%M"), target.state, len(others))
    if target.is_booked:
        _LOGGER.debug("WodBuster move: already booked, nothing to do")
        return {"booked": _summary(target), "moved_from": [],
                "cancel_failed": [], "already_booked": True}
    if not others:
        reply, error = await _send(api, "book", target)
        if error is not None:
            reason = reply.get("reason") if reply else None
            raise MoveBlocked(
                _text(spanish,
                      "WodBuster ha rechazado la reserva",
                      "WodBuster rejected the booking")
                + (f": {reason}" if reason else ""))
        return {"booked": _summary(target), "moved_from": [],
                "cancel_failed": [], "already_booked": False}
    if not confirm_cancel:
        raise MoveBlocked(
            "confirmation_required: " + _text(
                spanish,
                "ya estás apuntado ese día; confirma para cambiar "
                "la reserva a esta hora",
                "you are already booked that day; confirm to move "
                "the booking to this time"))
    if target.full or target.is_full_state:
        raise MoveBlocked(_text(
            spanish,
            "La clase nueva está llena; tu reserva actual se "
            "mantiene",
            "The new class is full; your existing booking was kept"))

    # Fresh check before touching the existing booking: the new
    # class must still have free spots, with current ids/state.
    if reload_day is not None:
        agenda = await _reload(reload_day, target.day)
        if agenda is None:
            raise MoveBlocked(_text(
                spanish,
                "No se pudo refrescar la agenda para comprobar "
                "las plazas; tu reserva actual se mantiene. "
                "Vuelve a intentarlo",
                "The agenda could not be refreshed to check free "
                "spots; your existing booking was kept. "
                "Try again"))
        fresh_target = _find(agenda, target)
        if fresh_target is None:
            raise MoveBlocked(_text(
                spanish,
                "La clase nueva ya no sale en la agenda; tu "
                "reserva actual se mantiene",
                "The new class no longer shows in the agenda; "
                "your existing booking was kept"))
        if fresh_target.is_booked:
            return {"booked": _summary(fresh_target),
                    "moved_from": [], "cancel_failed": [],
                    "already_booked": True}
        if fresh_target.full or fresh_target.is_full_state:
            raise MoveBlocked(_text(
                spanish,
                "La clase nueva está llena; tu reserva actual se "
                "mantiene",
                "The new class is full; your existing booking "
                "was kept"))
        target = fresh_target
        fresh_others = []
        for other in others:
            current = _find(agenda, other)
            if current is not None and current.is_booked:
                fresh_others.append(current)
            elif current is None:
                fresh_others.append(other)
        others = fresh_others
        if not others:
            # The previous booking vanished on its own: plain book.
            return await book_replacing_same_day(
                api, {target.day: agenda}, target,
                confirm_cancel=True, now=now,
                reload_day=reload_day, spanish=spanish)

    # Cancel the previous booking(s) first: WodBuster rejects a
    # second same-day booking while one exists.
    cancelled = []
    for other in others:
        _reply, error = await _send(api, "cancel", other, confirm=True)
        if error is not None:
            agenda = await _reload(reload_day, other.day)
            current = _find(agenda, other)
            if agenda is not None and (current is None
                                       or not current.is_booked):
                error = None  # it landed despite the reply
            elif current is not None:
                _reply, error = await _send(
                    api, "cancel", current, confirm=True)
                if error is None:
                    other = current
        if error is not None:
            # Restore anything already cancelled, keep the rest.
            restored, failed = await _restore(api, cancelled, reload_day)
            if failed:
                raise MovePartial(
                    _text(
                        spanish,
                        "ATENCIÓN: no se pudo completar el cambio "
                        "ni recuperar tu reserva anterior de las "
                        f"{failed[0]['time']}. Comprueba tu reserva "
                        "en la app y apúntate a mano si hace falta",
                        "WARNING: the move could not be completed "
                        "and your previous booking at "
                        f"{failed[0]['time']} could not be "
                        "restored. Check your booking in the app "
                        "and book by hand if needed"),
                    {"booked": None, "moved_from": [],
                     "cancel_failed": failed,
                     "already_booked": False})
            raise MoveBlocked(_text(
                spanish,
                "No se pudo borrar tu reserva anterior"
                + (f": {error}" if error != "rejected" else "")
                + "; el cambio no se ha hecho y tu reserva se "
                "mantiene",
                "Your previous booking could not be cancelled"
                + (f": {error}" if error != "rejected" else "")
                + "; the move was not made and your booking "
                "was kept"))
        cancelled.append(other)

    # Book the new class immediately.
    reply, error = await _send(api, "book", target)
    landed = error is None
    if landed and reload_day is not None:
        agenda = await _reload(reload_day, target.day)
        current = _find(agenda, target)
        if agenda is not None and (current is None
                                   or not current.is_booked):
            await asyncio.sleep(1)
            agenda = await _reload(reload_day, target.day)
            current = _find(agenda, target)
            if agenda is not None and (current is None
                                       or not current.is_booked):
                landed = False
                error = _text(
                    spanish,
                    "WodBuster aceptó la reserva, pero aún no "
                    "sale en la agenda",
                    "WodBuster accepted the booking but it does "
                    "not show in the agenda yet")
    if not landed:
        reason = reply.get("reason") if reply else None
        detail = reason or error
        restored, failed = await _restore(api, cancelled, reload_day)
        if failed:
            raise MovePartial(
                _text(
                    spanish,
                    "ATENCIÓN: WodBuster ha rechazado la nueva "
                    "reserva"
                    + (f" ({detail})" if detail else "")
                    + " y no se ha podido recuperar tu reserva "
                    f"anterior de las {failed[0]['time']}. "
                    "Comprueba tu reserva en la app y apúntate "
                    "a mano ya si hace falta",
                    "WARNING: WodBuster rejected the new booking"
                    + (f" ({detail})" if detail else "")
                    + " and your previous booking at "
                    f"{failed[0]['time']} could not be restored. "
                    "Check your booking in the app and book by "
                    "hand now if needed"),
                {"booked": None, "moved_from": [],
                 "cancel_failed": failed, "already_booked": False})
        times = ", ".join(o.start.strftime("%H:%M") for o in restored)
        raise MoveBlocked(
            _text(spanish,
                  "WodBuster ha rechazado la nueva reserva",
                  "WodBuster rejected the new booking")
            + (f": {detail}" if detail and detail != "rejected"
               else "")
            + _text(spanish,
                    f"; se ha recuperado tu reserva de las {times}",
                    f"; your booking at {times} was restored"))

    result = {"booked": _summary(target),
              "moved_from": [_summary(o) for o in cancelled],
              "cancel_failed": [], "already_booked": False}
    _LOGGER.debug("WodBuster move: done, moved_from=%s",
                  [m["time"] for m in result["moved_from"]])
    return result
