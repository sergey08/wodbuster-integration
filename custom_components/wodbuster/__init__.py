"""WodBuster integration: gym agenda, booking and automatic sign-up."""

import json
import logging
from datetime import date, datetime
from zoneinfo import ZoneInfo
from pathlib import Path

import voluptuous as vol
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace.const import DOMAIN as LOVELACE_DOMAIN
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store

from .api import WodBusterApi
from .const import CARD_URL, CONF_BOX, CONF_EMAIL, CONF_PASSWORD, DOMAIN, PLATFORMS
from .coordinator import WodBusterCoordinator
from .errors import WodBusterError
from .models import find_class
from .move import MoveBlocked, MovePartial, book_replacing_same_day

_LOGGER = logging.getLogger(__name__)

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
        raise HomeAssistantError("WodBuster is not configured (or entry_id is required)")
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
        now = datetime.now(ZoneInfo(hass.config.time_zone))
        if gym_class.is_past(now):
            spanish = str(getattr(hass.config, "language", "")
                          or "").startswith("es")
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
                "confirmation_required: the class is full, cancelling may "
                "lose the spot; call again with confirm: true")
        if action == "book":
            # Booking another hour the same day moves the booking:
            # new class first, old one cancelled only after it lands,
            # so a failure never leaves the member without a booking.
            # confirm here confirms cancelling the previous booking
            # (the card asks with both hours named).
            try:
                result = await book_replacing_same_day(
                    coordinator.api,
                    (coordinator.data or {}).get("agendas", {}),
                    gym_class, confirm_cancel=confirm, now=now,
                    reload_day=coordinator.api.async_load_day)
            except MoveBlocked as err:
                await coordinator.async_request_refresh()
                raise HomeAssistantError(str(err)) from err
            except MovePartial as err:
                await coordinator.async_request_refresh()
                raise HomeAssistantError(str(err)) from err
            except WodBusterError as err:
                await coordinator.async_request_refresh()
                raise HomeAssistantError(str(err)) from err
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
            return result
        try:
            reply = await coordinator.api.async_send(
                action, gym_class, confirm=confirm and action == "cancel")
        except WodBusterError as err:
            raise HomeAssistantError(str(err)) from err
        if reply.get("needs_confirm") and not confirm:
            raise HomeAssistantError(
                "confirmation_required: late cancellation counts as attended "
                "and uses a credit; call again with confirm: true")
        if not reply.get("correct"):
            reason = reply.get("reason")
            raise HomeAssistantError(
                "WodBuster rejected the request"
                + (f": {reason}" if reason else ""))
        if action == "cancel":
            await coordinator.async_record_manual_cancel(gym_class)
        await coordinator.async_request_refresh()
        return None

    async def _book(call):
        await _action(call, "book")

    async def _cancel(call):
        await _action(call, "cancel")

    async def _join(call):
        await _action(call, "waitlist_join")

    async def _leave(call):
        await _action(call, "waitlist_leave")

    async def _refresh(call):
        coordinator = _coordinator(hass, call.data.get("entry_id"))
        await coordinator.async_request_refresh()

    hass.services.async_register(
        DOMAIN, "book", _book, schema=SERVICE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(DOMAIN, "cancel", _cancel, schema=SERVICE_SCHEMA)
    hass.services.async_register(DOMAIN, "waitlist_join", _join, schema=SERVICE_SCHEMA)
    hass.services.async_register(DOMAIN, "waitlist_leave", _leave, schema=SERVICE_SCHEMA)
    hass.services.async_register(
        DOMAIN, "refresh", _refresh,
        schema=vol.Schema({vol.Optional("entry_id"): cv.string}))


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    await _async_register_lovelace_resource(
        hass, hass.data.get(f"{DOMAIN}_card_url", CARD_URL))
    api = WodBusterApi(
        async_get_clientsession(hass),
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
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Drop the persisted session when the entry is removed."""
    await Store(hass, 1, f"{DOMAIN}.session.{entry.entry_id}",
                private=True).async_remove()
