"""WodBuster integration: gym agenda, booking and automatic sign-up."""

import json
import logging
from datetime import date
from pathlib import Path

import voluptuous as vol
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace.const import DOMAIN as LOVELACE_DOMAIN
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
import aiohttp
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .api import WodBusterApi
from .auto_book import AutoRule, auto_summary, validate_auto_config
from .const import CARD_URL, CONF_BOX, CONF_EMAIL, CONF_PASSWORD, DOMAIN, PLATFORMS
from .coordinator import WodBusterCoordinator
from .errors import (
    Blocked,
    LoginRejected,
    SessionExpired,
    UnexpectedResponse,
    Unreachable,
    WodBusterError,
)
from .models import find_class
from .move import MoveBlocked, MovePartial, book_replacing_same_day

_LOGGER = logging.getLogger(__name__)


def _spanish(hass) -> bool:
    return str(getattr(hass.config, "language", "") or "").startswith("es")


def _text(spanish: bool, es: str, en: str) -> str:
    return es if spanish else en


def _error_message(hass, err: Exception) -> str:
    """User-facing message in the HA language, no raw Python types."""
    spanish = _spanish(hass)
    if isinstance(err, LoginRejected):
        return _text(spanish,
                     "WodBuster ha rechazado el correo o la contraseña",
                     "WodBuster rejected the email or password")
    if isinstance(err, (SessionExpired,)):
        return _text(spanish,
                     "La sesión de WodBuster ha caducado; vuelve a "
                     "intentarlo",
                     "The WodBuster session expired; please try again")
    if isinstance(err, Blocked):
        return _text(spanish,
                     "WodBuster ha bloqueado la petición (comprobación "
                     "de seguridad); inténtalo en unos minutos",
                     "WodBuster blocked the request (security check); "
                     "try again in a few minutes")
    if isinstance(err, Unreachable):
        return _text(spanish,
                     "No se ha podido contactar con WodBuster; "
                     "inténtalo en unos minutos",
                     "Could not reach WodBuster; try again in a few "
                     "minutes")
    if isinstance(err, UnexpectedResponse):
        return _text(spanish,
                     "WodBuster ha devuelto una respuesta inesperada; "
                     "refresca y comprueba tu reserva antes de "
                     "intentarlo otra vez",
                     "WodBuster returned an unexpected response; "
                     "refresh and check your booking before trying "
                     "again")
    return _text(spanish,
                 "WodBuster no ha podido completar la acción; "
                 "refresca y comprueba tu reserva",
                 "WodBuster could not complete the action; refresh "
                 "and check your booking")

SERVICE_SCHEMA = vol.Schema({
    vol.Required("class_id"): cv.string,
    vol.Required("date"): cv.date,
    # Stable identity: the class_id token rotates on every agenda
    # load, so after the pre-action refresh the class is located by
    # time + activity when the token no longer matches.
    vol.Optional("time"): cv.string,
    vol.Optional("activity"): cv.string,
    vol.Optional("confirm", default=False): cv.boolean,
    vol.Optional("entry_id"): cv.string,
})

# Pre-booking schedule edited from the card. Values are validated
# again in validate_auto_config; the schema only shapes the call.
AUTO_CONFIG_SCHEMA = vol.Schema({
    vol.Required("auto_mode"): cv.string,
    vol.Optional("auto_time"): cv.string,
    vol.Optional("auto_weekdays"): [cv.string],
    vol.Optional("auto_day_times"): {cv.string: cv.string},
    vol.Optional("auto_day_enabled"): [cv.string],
    vol.Required("sunday_mode"): cv.string,
    vol.Optional("sunday_time"): cv.string,
    vol.Optional("entry_id"): cv.string,
})

_AUTO_CONFIG_ERRORS = {
    "invalid_mode": ("Modo de prerreserva no válido",
                     "Invalid pre-booking mode"),
    "invalid_time": ("Hora no válida: usa el formato HH:MM",
                     "Invalid time: use HH:MM format"),
    "invalid_weekdays": ("Días de la semana no válidos",
                         "Invalid weekdays"),
    "no_days": ("Elige al menos un día con hora",
                "Choose at least one day with a time"),
    "invalid_sunday_mode": ("Modo de revisión del domingo no válido",
                            "Invalid Sunday check mode"),
    "invalid_sunday_time": (
        "Hora de revisión del domingo no válida: usa HH:MM",
        "Invalid Sunday check time: use HH:MM"),
}


async def _async_register_lovelace_resource(hass: HomeAssistant, url: str) -> bool:
    lovelace = hass.data.get(LOVELACE_DOMAIN)
    resources = getattr(lovelace, "resources", None)
    if resources is None:
        return False
    try:
        await resources.async_load()
        for item in resources.async_items():
            previous = item.get("url", "").split("?", 1)[0]
            if previous.startswith("/wodbuster/wodbuster-card"):
                if item["url"] != url:
                    await resources.async_update_item(item["id"], {"url": url})
                return True
        await resources.async_create_item({"res_type": "module", "url": url})
        return True
    except (AttributeError, KeyError, TypeError, ValueError, OSError) as err:
        _LOGGER.warning("Could not register the WodBuster card resource: %s", err)
        return False


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    card_path = Path(__file__).parent / "www" / "wodbuster-card.js"
    if not card_path.is_file():
        _LOGGER.error("Bundled WodBuster card missing: %s", card_path)
        return False
    manifest = Path(__file__).with_name("manifest.json")
    version = json.loads(
        await hass.async_add_executor_job(manifest.read_text, "utf-8"))["version"]
    url = f"/wodbuster/wodbuster-card.{version}.js"
    await hass.http.async_register_static_paths([
        StaticPathConfig(path, str(card_path), cache_headers=False)
        for path in (CARD_URL, url)
    ])
    hass.data[f"{DOMAIN}_card_url"] = url
    _register_services(hass)
    return True


def _coordinator(hass, entry_id=None):
    entries = hass.data.get(DOMAIN, {})
    if entry_id:
        coordinator = entries.get(entry_id)
    elif len(entries) == 1:
        coordinator = next(iter(entries.values()))
    else:
        coordinator = None
    if coordinator is None:
        raise HomeAssistantError(_text(
            _spanish(hass),
            "WodBuster no está configurado (o falta entry_id)",
            "WodBuster is not configured (or entry_id is required)"))
    return coordinator


def _find_class(coordinator, day, class_id, start=None, activity=None):
    agendas = (coordinator.data or {}).get("agendas", {})
    agenda = agendas.get(day)
    if agenda is None:
        return None
    return find_class(agenda.classes, class_id, start, activity)


def _not_found_message(hass, day, start, activity):
    """Card-language error, never with the raw rotating token."""
    when = f"{start} " if start else ""
    if str(getattr(hass.config, "language", "") or "").startswith("es"):
        return (f"No se encontró la clase de las {when}del "
                f"{day.strftime('%d/%m')} al refrescar. "
                "Vuelve a intentarlo")
    return (f"The {when}class on {day.strftime('%d/%m')} was not "
            "found after refreshing. Please try again")


def _verified_bookings(coordinator, day):
    """Times the member is really booked that day, after a refresh."""
    agenda = (coordinator.data or {}).get("agendas", {}).get(day)
    if agenda is None:
        return []
    return [c.start.strftime("%H:%M") for c in agenda.classes
            if c.is_booked]


def _verified_text(hass, coordinator, day):
    times = _verified_bookings(coordinator, day)
    if not times:
        return ""
    joined = ", ".join(times)
    return _text(_spanish(hass),
                 f". Estado verificado: estás apuntado a las {joined}",
                 f". Verified state: you are booked at {joined}")


def _register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, "book"):
        return

    async def _action(call: ServiceCall, action: str):
        coordinator = _coordinator(hass, call.data.get("entry_id"))
        day = call.data["date"]
        if isinstance(day, str):
            day = date.fromisoformat(day)
        # Refresh first: polling is minutes apart, and acting on a
        # stale agenda (old ids, old booked state) is how a same-day
        # move used to fail intermittently.
        await coordinator.async_refresh()
        gym_class = _find_class(
            coordinator, day, call.data["class_id"],
            call.data.get("time"), call.data.get("activity"))
        if gym_class is None:
            _LOGGER.warning(
                "WodBuster %s: class not found after refresh "
                "(%s %s %s)", action, day.isoformat(),
                call.data.get("time") or "?",
                call.data.get("activity") or "?")
            raise HomeAssistantError(_not_found_message(
                hass, day, call.data.get("time"),
                call.data.get("activity")))
        now = dt_util.now()
        if gym_class.is_past(now):
            spanish = _spanish(hass)
            raise HomeAssistantError(
                f"La clase de las {gym_class.start:%H:%M} del "
                f"{day.strftime('%d/%m')} ya ha empezado o terminado"
                if spanish else
                f"The {gym_class.start:%H:%M} class on "
                f"{day.strftime('%d/%m')} has already started "
                "or finished")
        confirm = bool(call.data.get("confirm"))
        if action == "cancel" and gym_class.full and not confirm:
            raise HomeAssistantError(
                "confirmation_required: " + _text(
                    _spanish(hass),
                    "la clase está llena y al borrar puede que no "
                    "recuperes la plaza; confirma para borrar",
                    "the class is full and cancelling may lose the "
                    "spot; confirm to cancel"))
        if action == "book":
            # Booking another hour the same day moves the booking.
            # WodBuster rejects a second same-day booking, so the
            # order is cancel-then-book with an immediate restore
            # of the previous booking if the new one fails.
            # confirm here confirms the move (the card explains
            # the order with both hours named).
            try:
                result = await book_replacing_same_day(
                    coordinator.api,
                    (coordinator.data or {}).get("agendas", {}),
                    gym_class, confirm_cancel=confirm, now=now,
                    reload_day=coordinator.api.async_load_day,
                    spanish=_spanish(hass))
            except (MoveBlocked, MovePartial) as err:
                await coordinator.async_refresh()
                raise HomeAssistantError(
                    str(err) + _verified_text(hass, coordinator, day)
                ) from err
            except WodBusterError as err:
                await coordinator.async_refresh()
                raise HomeAssistantError(
                    _error_message(hass, err)
                    + _verified_text(hass, coordinator, day)) from err
            await coordinator.async_clear_manual_cancel(gym_class)
            # moved_from summaries carry the stable identity; the
            # classes themselves are in the refreshed agenda.
            agenda = (coordinator.data or {}).get("agendas", {}).get(day)
            for moved in result["moved_from"]:
                previous = find_class(
                    agenda.classes if agenda else (),
                    None, moved["time"], moved["activity"])
                if previous is not None:
                    await coordinator.async_record_manual_cancel(previous)
            await coordinator.async_request_refresh()
            when = gym_class.start.strftime("%H:%M")
            if result.get("already_booked"):
                result["message"] = _text(
                    _spanish(hass),
                    f"Ya estás apuntado a las {when}",
                    f"You are already booked at {when}")
            elif result.get("moved_from"):
                result["message"] = _text(
                    _spanish(hass),
                    f"Cambiado: reservada la de las {when}",
                    f"Moved: booked the {when} class")
            else:
                result["message"] = _text(
                    _spanish(hass),
                    f"Apuntado a las {when}",
                    f"Booked at {when}")
            return result
        try:
            reply = await coordinator.api.async_send(
                action, gym_class, confirm=confirm and action == "cancel")
        except WodBusterError as err:
            await coordinator.async_refresh()
            raise HomeAssistantError(
                _error_message(hass, err)
                + _verified_text(hass, coordinator, day)) from err
        if reply.get("needs_confirm") and not confirm:
            raise HomeAssistantError(
                "confirmation_required: " + _text(
                    _spanish(hass),
                    "cancelación tardía: cuenta como asistida y "
                    "gasta un crédito; confirma para borrar",
                    "late cancellation counts as attended and uses "
                    "a credit; confirm to cancel"))
        if not reply.get("correct"):
            reason = reply.get("reason")
            await coordinator.async_refresh()
            raise HomeAssistantError(
                _text(_spanish(hass),
                      "WodBuster ha rechazado la petición",
                      "WodBuster rejected the request")
                + (f": {reason}" if reason else "")
                + _verified_text(hass, coordinator, day))
        if action == "cancel":
            await coordinator.async_record_manual_cancel(gym_class)
        await coordinator.async_request_refresh()
        when = gym_class.start.strftime("%H:%M")
        messages = {
            "cancel": (f"Reserva de las {when} borrada",
                       f"Booking at {when} cancelled"),
            "waitlist_join": (
                f"En lista de espera de las {when}; si se libera "
                "una plaza te apuntará sola y te avisará",
                f"On the waiting list for {when}; if a spot "
                "frees you will be booked automatically and "
                "warned"),
            "waitlist_leave": (
                f"Has salido de la lista de espera de las {when}",
                f"You left the waiting list for {when}"),
        }
        es, en = messages.get(action, ("Hecho", "Done"))
        return {
            "action": action,
            "date": day.isoformat(),
            "time": when,
            "activity": gym_class.activity,
            "message": _text(_spanish(hass), es, en),
        }

    # Every wrapper returns the action dict: with
    # SupportsResponse.OPTIONAL, returning None is what produced
    # HA's "expected a dictionary, but got NoneType" after a move
    # that had actually landed.
    async def _book(call):
        return await _action(call, "book")

    async def _cancel(call):
        return await _action(call, "cancel")

    async def _join(call):
        return await _action(call, "waitlist_join")

    async def _leave(call):
        return await _action(call, "waitlist_leave")

    async def _refresh(call):
        coordinator = _coordinator(hass, call.data.get("entry_id"))
        await coordinator.async_request_refresh()
        return {"refreshed": True,
                "message": _text(_spanish(hass),
                                 "Agenda actualizada",
                                 "Agenda refreshed")}

    async def _set_auto_booking(call):
        """Save the pre-booking schedule edited from the card.

        Stored in the entry options, so the integration options
        show the same values and vice versa. The update listener
        applies it live, without reloading the entry.
        """
        coordinator = _coordinator(hass, call.data.get("entry_id"))
        entry = coordinator.entry
        try:
            patch = validate_auto_config(call.data, entry.options)
        except ValueError as err:
            es, en = _AUTO_CONFIG_ERRORS.get(
                str(err), _AUTO_CONFIG_ERRORS["invalid_time"])
            raise HomeAssistantError(
                _text(_spanish(hass), es, en)) from err
        hass.config_entries.async_update_entry(
            entry, options={**entry.options, **patch})
        rule = AutoRule.from_options(entry.options)
        return {
            "saved": True,
            **patch,
            "auto_summary_es": auto_summary(rule, "es"),
            "auto_summary_en": auto_summary(rule, "en"),
            "message": _text(_spanish(hass),
                             "Prerreserva guardada",
                             "Pre-booking saved"),
        }

    hass.services.async_register(
        DOMAIN, "book", _book, schema=SERVICE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL)
    for name, handler in (("cancel", _cancel),
                          ("waitlist_join", _join),
                          ("waitlist_leave", _leave)):
        hass.services.async_register(
            DOMAIN, name, handler, schema=SERVICE_SCHEMA,
            supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(
        DOMAIN, "refresh", _refresh,
        schema=vol.Schema({vol.Optional("entry_id"): cv.string}),
        supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(
        DOMAIN, "set_auto_booking", _set_auto_booking,
        schema=AUTO_CONFIG_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    await _async_register_lovelace_resource(
        hass, hass.data.get(f"{DOMAIN}_card_url", CARD_URL))
    api = WodBusterApi(
        # Own session with a dummy jar per entry: the shared HA
        # session would mix cookies between two accounts of the
        # same gym. The auth cookie travels in explicit headers.
        async_create_clientsession(hass, cookie_jar=aiohttp.DummyCookieJar()),
        entry.data[CONF_EMAIL],
        entry.data[CONF_PASSWORD],
        entry.data.get(CONF_BOX),
    )
    coordinator = WodBusterCoordinator(hass, entry, api)
    await coordinator.async_load_store()
    await coordinator.async_config_entry_first_refresh()
    if api.box and entry.data.get(CONF_BOX) != api.box:
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, CONF_BOX: api.box})
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    return True


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Apply option changes live instead of reloading the entry.

    Every option (pre-booking schedule from the card or the
    options flow, attendees, poll minutes, warnings, the auto
    switch) is read from entry.options on each poll and each
    entity update, so notifying listeners and refreshing applies
    the change without dropping the session or flickering the
    card. Reload only when the coordinator is not loaded.
    """
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if coordinator is None:
        await hass.config_entries.async_reload(entry.entry_id)
        return
    if entry.data.get(CONF_PASSWORD) != coordinator.api._password:
        # Reauth stored a new password: refreshing here would sign
        # in once more with the rejected one the client still
        # holds. The reload from the reauth flow rebuilds the
        # client with the new password.
        return
    coordinator.async_update_listeners()
    await coordinator.async_request_refresh()


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Drop the persisted session when the entry is removed."""
    await Store(hass, 1, f"{DOMAIN}.session.{entry.entry_id}",
                private=True).async_remove()
