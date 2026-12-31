"""Coordinator: polls the current week and runs automatic booking."""

import logging
from datetime import timedelta

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import WodBusterApi
from .auto_book import (AutoRule, agenda_dates, cancelled_key, decide,
                        not_booked_targets, poll_minutes, sunday_fixed_failed)
from .const import DOMAIN, KNOWN_STATES, OPT_WAITLIST_AUTO_BOOK
from .errors import LoginRejected, WodBusterError
from .models import find_class
from .move import MoveBlocked, MovePartial, book_replacing_same_day
from .waitlist import decide_waitlist

_LOGGER = logging.getLogger(__name__)


class WodBusterCoordinator(DataUpdateCoordinator):
    """Fetch the week agenda, credits, auto-book and warn when not booked."""

    def __init__(self, hass: HomeAssistant, entry, api: WodBusterApi):
        self.entry = entry
        self.api = api
        self._store = Store(hass, 1, f"{DOMAIN}.manual_cancellations.{entry.entry_id}",
                            private=True, atomic_writes=True)
        # Remembered-device session, private per entry: reusing it on
        # restart avoids a fresh password login, which WodBuster
        # emails the member about as a new sign-in.
        self._session_store = Store(
            hass, 1, f"{DOMAIN}.session.{entry.entry_id}",
            private=True, atomic_writes=True)
        self.manual_cancellations = set()
        self._auto_running = False
        self._waitlist_running = False
        # stable_key -> last failed attempt, and keys already
        # warned about a freed spot with another booking that day.
        self._waitlist_attempts = {}
        self._waitlist_warned = set()
        self._warned = set()
        self._unknown_states_logged = set()
        self.gym_name = None
        super().__init__(
            hass, _LOGGER, name=DOMAIN,
            update_interval=timedelta(minutes=30),
        )

    @property
    def rule(self):
        return AutoRule.from_options(self.entry.options)

    async def _async_save_session(self, session):
        await self._session_store.async_save(session or {})

    async def async_load_store(self):
        saved_session = await self._session_store.async_load()
        self.api.restore_session(saved_session, self._async_save_session)
        data = await self._store.async_load() or {}
        today = dt_util.now().date().isoformat()
        self.manual_cancellations = {
            key for key in data.get("cancelled", [])
            if isinstance(key, str) and key.split(":", 1)[0] >= today
        }

    async def _async_save_store(self):
        await self._store.async_save(
            {"cancelled": sorted(self.manual_cancellations)})

    async def async_record_manual_cancel(self, gym_class):
        self.manual_cancellations.add(cancelled_key(gym_class))
        await self._async_save_store()

    async def async_clear_manual_cancel(self, gym_class):
        if cancelled_key(gym_class) in self.manual_cancellations:
            self.manual_cancellations.discard(cancelled_key(gym_class))
            await self._async_save_store()

    async def _async_update_data(self):
        now = dt_util.now()
        self.update_interval = timedelta(minutes=poll_minutes(
            now, self.entry.options.get("poll_minutes", 30), self.rule))
        agendas = {}
        try:
            for day in agenda_dates(now, self.rule):
                agendas[day] = await self.api.async_load_day(day)
            services = await self.api.async_services()
            if self.gym_name is None:
                # Card header label; a failed probe just retries next poll.
                self.gym_name = await self.api.async_gym_name()
        except LoginRejected as err:
            # Stop polling with a rejected password: HA starts the
            # reauth flow instead of burning login attempts.
            raise ConfigEntryAuthFailed(
                "WodBuster rejected the email or password") from err
        except WodBusterError as err:
            raise UpdateFailed(str(err)) from err
        for agenda in agendas.values():
            for gym_class in agenda.classes:
                if (gym_class.state not in KNOWN_STATES
                        and gym_class.state not in self._unknown_states_logged):
                    self._unknown_states_logged.add(gym_class.state)
                    _LOGGER.warning(
                        "WodBuster returned an unknown class state %r "
                        "(%s %s); the card shows it as-is and offers no "
                        "booking action for it",
                        gym_class.state, gym_class.day,
                        gym_class.start.strftime("%H:%M"))
        data = {"agendas": agendas, "services": services,
                "gym_name": self.gym_name, "fetched_at": now}
        if not self._waitlist_running:
            await self._async_waitlist_grab(data, now)
        if not self._auto_running:
            await self._async_auto_book(data, now)
        self._warn_not_booked(data, now)
        self._warn_sunday_fixed(data, now)
        return data

    @property
    def _spanish(self):
        return (self.hass.config.language or "en").startswith("es")

    def _waitlist_notify(self, gym_class, kind, detail=""):
        """Persistent notification + bus event, member's language.

        kind: "booked" (spot taken), "spot_free" (another booking
        that day, member decides) or "failed". Event data carries
        entry, date, time and activity only, never personal data.
        """
        when = (f"{gym_class.day.isoformat()} "
                f"{gym_class.start.strftime('%H:%M')}")
        texts = {
            "booked": (
                f"Plaza libre en {gym_class.activity} · {when}: "
                "te he apuntado directamente desde la lista de "
                "espera.",
                f"A spot freed up in {gym_class.activity} · "
                f"{when}: you have been booked directly from "
                "the waiting list."),
            "spot_free": (
                f"Plaza libre en {gym_class.activity} · {when}, "
                "donde estás en lista de espera. Como ya tienes "
                "otra reserva ese día, no la he movido: cambia "
                "desde la tarjeta si quieres esa hora.",
                f"A spot freed up in {gym_class.activity} · "
                f"{when}, where you are on the waiting list. "
                "You already have another booking that day, so "
                "it was not moved: change from the card if you "
                "want this time."),
            "failed": (
                f"Plaza libre en {gym_class.activity} · {when}, "
                "pero WodBuster ha rechazado apuntarte desde la "
                "lista de espera"
                + (f" ({detail})" if detail else "")
                + ". Comprueba la tarjeta y apúntate a mano si "
                "la plaza sigue libre.",
                f"A spot freed up in {gym_class.activity} · "
                f"{when}, but WodBuster rejected booking you "
                "from the waiting list"
                + (f" ({detail})" if detail else "")
                + ". Check the card and book by hand if the "
                "spot is still free."),
        }
        es, en = texts[kind]
        persistent_notification.async_create(
            self.hass, es if self._spanish else en,
            title="WodBuster",
            notification_id=(
                f"{DOMAIN}_waitlist_{kind}_{gym_class.day}_"
                f"{gym_class.start:%H%M}"))
        event = {"booked": "wodbuster_waitlist_booked",
                 "spot_free": "wodbuster_waitlist_spot_free",
                 "failed": "wodbuster_waitlist_failed"}[kind]
        self.hass.bus.async_fire(event, {
            "entry_id": self.entry.entry_id,
            "date": gym_class.day.isoformat(),
            "time": gym_class.start.strftime("%H:%M"),
            "activity": gym_class.activity,
        })

    async def _async_waitlist_grab(self, data, now):
        """Take a freed spot for a waiting-list class, and warn.

        With another booking that day nothing is moved (see
        waitlist.py): the member is warned once per freed spot
        and decides. A rejection is recorded so the same class
        is not retried in a loop; the state is verified on a
        fresh agenda before claiming the booking.
        """
        enabled = self.entry.options.get(
            OPT_WAITLIST_AUTO_BOOK, True) is not False
        candidates = decide_waitlist(
            data["agendas"], data["services"], now,
            enabled=enabled, attempts=self._waitlist_attempts)
        # A class no longer candidate (full again, booked, left
        # the list) may warn again next time a spot frees.
        current = {c.gym_class.stable_key for c in candidates}
        self._waitlist_warned &= current
        if not candidates:
            return
        self._waitlist_running = True
        acted = False
        try:
            for candidate in candidates:
                gym_class = candidate.gym_class
                if candidate.action == "notify_only":
                    if gym_class.stable_key not in self._waitlist_warned:
                        self._waitlist_warned.add(gym_class.stable_key)
                        self._waitlist_notify(gym_class, "spot_free")
                    continue
                acted = True
                try:
                    await book_replacing_same_day(
                        self.api, data["agendas"], gym_class,
                        confirm_cancel=False, now=now,
                        reload_day=self.api.async_load_day,
                        spanish=self._spanish)
                except (MoveBlocked, MovePartial) as err:
                    self._waitlist_attempts[gym_class.stable_key] = now
                    _LOGGER.warning(
                        "WodBuster waitlist booking failed for "
                        "%s %s %s: %s", gym_class.day,
                        gym_class.start, gym_class.activity, err)
                    self._waitlist_notify(
                        gym_class, "failed", str(err))
                    continue
                # Verify on a fresh agenda before claiming it.
                verified = False
                try:
                    agenda = await self.api.async_load_day(gym_class.day)
                    fresh = find_class(agenda.classes, gym_class.id,
                                       gym_class.start,
                                       gym_class.activity)
                    verified = bool(fresh and fresh.is_booked)
                except WodBusterError:
                    verified = False
                if verified:
                    self._waitlist_attempts.pop(
                        gym_class.stable_key, None)
                    _LOGGER.info(
                        "WodBuster waitlist spot booked: %s %s %s",
                        gym_class.day, gym_class.start,
                        gym_class.activity)
                    self._waitlist_notify(gym_class, "booked")
                else:
                    self._waitlist_attempts[gym_class.stable_key] = now
                    self._waitlist_notify(gym_class, "failed")
            if acted:
                agendas = {}
                for day in agenda_dates(dt_util.now(), self.rule):
                    agendas[day] = await self.api.async_load_day(day)
                data["agendas"] = agendas
                data["services"] = await self.api.async_services()
        except WodBusterError as err:
            _LOGGER.warning(
                "WodBuster waitlist refresh failed: %s", err)
        finally:
            self._waitlist_running = False

    async def _async_auto_book(self, data, now):
        actions = decide(data["agendas"], self.rule,
                         self.manual_cancellations, now)
        if not actions:
            return
        self._auto_running = True
        try:
            for auto in actions:
                gym_class = auto.gym_class
                try:
                    reply = await self.api.async_send(auto.action, gym_class)
                except WodBusterError as err:
                    _LOGGER.warning(
                        "WodBuster auto %s failed for %s %s %s: %s",
                        auto.action, gym_class.day, gym_class.start,
                        gym_class.activity, err)
                    continue
                if reply.get("correct"):
                    _LOGGER.info(
                        "WodBuster auto %s done: %s %s %s",
                        auto.action, gym_class.day, gym_class.start,
                        gym_class.activity)
                    if auto.action == "waitlist_join":
                        persistent_notification.async_create(
                            self.hass,
                            f"{gym_class.activity} · {gym_class.day.isoformat()} "
                            f"{gym_class.start.strftime('%H:%M')} — waiting list / "
                            "lista de espera",
                            title="WodBuster",
                            notification_id=f"{DOMAIN}_waitlist_{gym_class.day}_{gym_class.start:%H%M}",
                        )
            # Refresh once so entities show the new state.
            agendas = {}
            for day in agenda_dates(dt_util.now(), self.rule):
                agendas[day] = await self.api.async_load_day(day)
            data["agendas"] = agendas
            data["services"] = await self.api.async_services()
        except WodBusterError as err:
            _LOGGER.warning("WodBuster auto-booking refresh failed: %s", err)
        finally:
            self._auto_running = False

    def _warn_not_booked(self, data, now):
        if self.entry.options.get("notify_not_booked", True) is False:
            return
        if not self.rule.enabled:
            return
        for gym_class in not_booked_targets(
                data["agendas"], self.rule, self.manual_cancellations, now):
            key = cancelled_key(gym_class)
            if key in self._warned:
                continue
            self._warned.add(key)
            persistent_notification.async_create(
                self.hass,
                f"{gym_class.activity} · {gym_class.day.isoformat()} "
                f"{gym_class.start.strftime('%H:%M')} — you are not booked / "
                "no estás apuntado",
                title="WodBuster",
                notification_id=f"{DOMAIN}_not_booked_{gym_class.day}_{gym_class.start:%H%M}",
            )


    def _warn_sunday_fixed(self, data, now):
        """One warning when the fixed Sunday check could not book."""
        if not sunday_fixed_failed(data["agendas"], self.rule,
                                   self.manual_cancellations, now):
            return
        key = f"sunday_{now.date()}"
        if key in self._warned:
            return
        self._warned.add(key)
        persistent_notification.async_create(
            self.hass,
            "The fixed Sunday check could not pre-book next week "
            "(the week may not have opened yet). Check the card. / "
            "La revisión fija del domingo no ha podido prerreservar "
            "la semana que viene (puede que aún no haya abierto). "
            "Revisa la tarjeta.",
            title="WodBuster",
            notification_id=f"{DOMAIN}_sunday_fixed_{now.date()}",
        )
