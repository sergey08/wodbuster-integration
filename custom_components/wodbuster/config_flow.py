"""Plain-language config flow: email, password and optional gym."""

import logging

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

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
                async_get_clientsession(self.hass), email, password)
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
                },
            )
        return self._show_user_form(errors)

    async def async_step_choose_box(self, user_input=None):
        email, password, choices = self._pending
        if user_input is not None:
            api = WodBusterApi(
                async_get_clientsession(self.hass), email, password,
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

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return WodBusterOptionsFlow()


class WodBusterOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        options = self.config_entry.options
        if user_input is not None:
            return self.async_create_entry(title="", data={**options, **user_input})
        schema = vol.Schema({
            vol.Required("auto_enabled",
                         default=options.get("auto_enabled", False)): bool,
            vol.Required("auto_time",
                         default=options.get("auto_time", DEFAULT_AUTO_TIME)):
                selector.TimeSelector(),
            vol.Required("auto_weekdays",
                         default=options.get("auto_weekdays", DEFAULT_AUTO_WEEKDAYS)):
                selector.SelectSelector(selector.SelectSelectorConfig(
                    options=WEEKDAY_KEYS, multiple=True,
                    translation_key="weekdays")),
            vol.Required("auto_waitlist",
                         default=options.get("auto_waitlist", True)): bool,
            vol.Required("show_attendees",
                         default=options.get("show_attendees", True)): bool,
            vol.Required("notify_not_booked",
                         default=options.get("notify_not_booked", True)): bool,
            vol.Required("poll_minutes",
                         default=options.get("poll_minutes", 30)):
                selector.NumberSelector(selector.NumberSelectorConfig(
                    min=5, max=240, step=5, mode=selector.NumberSelectorMode.BOX)),
        })
        return self.async_show_form(step_id="init", data_schema=schema)
