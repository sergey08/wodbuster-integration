"""Plain-language config flow: email, password and optional gym."""

import logging

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
import aiohttp
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import WodBusterApi
from .const import (
    CONF_BOX,
    CONF_EMAIL,
    CONF_PASSWORD,
    DEFAULT_AUTO_TIME,
    DEFAULT_AUTO_WEEKDAYS,
    DOMAIN,
    WEEKDAY_KEYS,
)
from .auto_book import migrated_day_times, parse_time
from .errors import BoxNotFound, LoginRejected, MultipleBoxes, WodBusterError

_LOGGER = logging.getLogger(__name__)


class WodBusterConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self._pending = None  # (email, password, choices) for choose_box

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            email = user_input[CONF_EMAIL].strip()
            password = user_input[CONF_PASSWORD]
            gym = (user_input.get(CONF_BOX) or "").strip()
            api = WodBusterApi(
                async_create_clientsession(self.hass, cookie_jar=aiohttp.DummyCookieJar()), email, password)
            try:
                await api.async_resolve_gym(gym)
            except BoxNotFound:
                errors[CONF_BOX] = "box_not_found"
            except WodBusterError:
                errors["base"] = "cannot_connect"
            if not errors:
                return await self._async_finish(api, email, password, errors)
        return self._show_user_form(errors)

    def _show_user_form(self, errors):
        schema = vol.Schema({
            vol.Required(CONF_EMAIL): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.EMAIL)),
            vol.Required(CONF_PASSWORD): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
            vol.Optional(CONF_BOX, default=""): selector.TextSelector(),
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def _async_finish(self, api, email, password, errors):
        try:
            detected = await api.async_login()
        except LoginRejected:
            errors["base"] = "invalid_auth"
        except MultipleBoxes as err:
            self._pending = (email, password, err.choices)
            return await self.async_step_choose_box()
        except BoxNotFound:
            errors[CONF_BOX] = "box_not_found"
        except WodBusterError as err:
            _LOGGER.warning(
                "WodBuster setup failed at login: %s: %s",
                type(err).__name__, err)
            errors["base"] = "cannot_connect"
        else:
            await self.async_set_unique_id(f"{detected}:{email.casefold()}")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"WodBuster {detected}",
                data={CONF_EMAIL: email,
                      CONF_PASSWORD: password,
                      CONF_BOX: detected},
                options={
                    "auto_enabled": False,
                    "auto_time": DEFAULT_AUTO_TIME,
                    "auto_weekdays": DEFAULT_AUTO_WEEKDAYS,
                    "auto_waitlist": True,
                    "show_attendees": True,
                    "notify_not_booked": True,
                    "poll_minutes": 30,
                    "auto_mode": "fixed",
                    "sunday_mode": "auto",
                    "sunday_time": "18:00",
                },
            )
        return self._show_user_form(errors)

    async def async_step_choose_box(self, user_input=None):
        email, password, choices = self._pending
        if user_input is not None:
            api = WodBusterApi(
                async_create_clientsession(self.hass, cookie_jar=aiohttp.DummyCookieJar()), email, password,
                user_input[CONF_BOX])
            self._pending = None
            return await self._async_finish(api, email, password, {})
        schema = vol.Schema({
            vol.Required(CONF_BOX): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        selector.SelectOptionDict(value=host, label=label)
                        for host, label in choices
                    ],
                    mode=selector.SelectSelectorMode.LIST)),
        })
        return self.async_show_form(step_id="choose_box", data_schema=schema)

    async def async_step_reauth(self, entry_data=None):
        # Password rejected while polling: HA opens this flow
        # instead of the coordinator retrying the login.
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        errors = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            email = entry.data[CONF_EMAIL]
            password = user_input[CONF_PASSWORD]
            api = WodBusterApi(
                async_create_clientsession(
                    self.hass, cookie_jar=aiohttp.DummyCookieJar()),
                email, password, entry.data.get(CONF_BOX))
            try:
                await api.async_login()
            except LoginRejected:
                errors["base"] = "invalid_auth"
            except WodBusterError:
                errors["base"] = "cannot_connect"
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data={**entry.data, CONF_PASSWORD: password})
        schema = vol.Schema({
            vol.Required(CONF_PASSWORD): selector.TextSelector(
                selector.TextSelectorConfig(
                    type=selector.TextSelectorType.PASSWORD)),
        })
        return self.async_show_form(
            step_id="reauth_confirm", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return WodBusterOptionsFlow()


class WodBusterOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        options = self.config_entry.options
        errors = {}
        if user_input is not None:
            day_times = {}
            for key in WEEKDAY_KEYS:
                raw = str(user_input.pop(f"auto_day_{key}", "") or "").strip()
                if raw and parse_time(raw) is None:
                    errors[f"auto_day_{key}"] = "invalid_time"
                day_times[key] = raw[:5] if parse_time(raw) else ""
            if not errors:
                # Options keep empty = off; the marks follow the
                # days with a time, as the card derives them.
                data = {**options, **user_input, "auto_day_times": day_times,
                        "auto_day_enabled": [key for key in WEEKDAY_KEYS
                                             if day_times[key]]}
                return self.async_create_entry(title="", data=data)
            options = {**options, **user_input, "auto_day_times": day_times}
        per_day = migrated_day_times(options)
        schema = vol.Schema({
            vol.Required("auto_enabled",
                         default=options.get("auto_enabled", False)): bool,
            vol.Required("auto_mode",
                         default=options.get("auto_mode", "fixed")):
                selector.SelectSelector(selector.SelectSelectorConfig(
                    options=["fixed", "per_day"], translation_key="auto_mode")),
            vol.Required("auto_time",
                         default=options.get("auto_time", DEFAULT_AUTO_TIME)):
                selector.TimeSelector(),
            vol.Required("auto_weekdays",
                         default=options.get("auto_weekdays", DEFAULT_AUTO_WEEKDAYS)):
                selector.SelectSelector(selector.SelectSelectorConfig(
                    options=WEEKDAY_KEYS, multiple=True,
                    translation_key="weekdays")),
            **{
                vol.Optional(f"auto_day_{key}", default=per_day[key]):
                    selector.TextSelector()
                for key in WEEKDAY_KEYS
            },
            vol.Required("sunday_mode",
                         default=options.get("sunday_mode", "auto")):
                selector.SelectSelector(selector.SelectSelectorConfig(
                    options=["auto", "fixed"], translation_key="sunday_mode")),
            vol.Required("sunday_time",
                         default=options.get("sunday_time", "18:00")):
                selector.TimeSelector(),
            vol.Required("auto_waitlist",
                         default=options.get("auto_waitlist", True)): bool,
            vol.Required("waitlist_auto_book",
                         default=options.get("waitlist_auto_book", True)): bool,
            vol.Required("show_attendees",
                         default=options.get("show_attendees", True)): bool,
            vol.Required("notify_not_booked",
                         default=options.get("notify_not_booked", True)): bool,
            vol.Required("poll_minutes",
                         default=options.get("poll_minutes", 30)):
                selector.NumberSelector(selector.NumberSelectorConfig(
                    min=5, max=240, step=5, mode=selector.NumberSelectorMode.BOX)),
        })
        return self.async_show_form(step_id="init", data_schema=schema,
                                    errors=errors)
