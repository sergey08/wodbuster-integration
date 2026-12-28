"""Async client for the WodBuster member web endpoints.

The endpoint shapes, ASP.NET login form fields and state names were
documented by the MIT-licensed wodbuster-cli project
(https://github.com/javierborrallo/wodbuster-cli, Copyright (c) 2026
javierborrallo). This client is an independent async reimplementation
for Home Assistant; see NOTICE for the attribution. Unlike the CLI it
keeps attendee names/photos, because the card mirrors what the app
already shows the member.
"""

import json
import re
from datetime import date, datetime, time, timedelta, timezone
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

try:  # Home Assistant provides aiohttp; tests import the pure parsers only.
    import aiohttp
except ImportError:  # pragma: no cover
    aiohttp = None

from .errors import (
    Blocked,
    BoxNotFound,
    ConfigError,
    LoginRejected,
    SessionExpired,
    UnexpectedResponse,
    Unreachable,
)
from .models import Attendee, Booking, DayAgenda, GymClass, ServicesInfo

LOGIN_URL = "https://wodbuster.com/account/login.aspx"
ROADTOBOX_URL = "https://wodbuster.com/account/roadtobox.aspx"
RESERVAS_PATH = "/athlete/reservas.aspx"
HANDLERS_PATH = "/athlete/handlers/"
SERVICES_PATH = "/api/ui/Master_MisServicios"
HANDLER_OF = {
    "book": "Calendario_Inscribir",
    "cancel": "Calendario_Borrar",
    "waitlist_join": "Calendario_Avisar",
    "waitlist_leave": "Calendario_NoAvisar",
}
RESERVED_HOSTS = frozenset({"wodbuster.com", "www.wodbuster.com", "my.wodbuster.com"})
PREFIX = "ctl00$ctl00$body$body$"
EMAIL_FIELD = f"{PREFIX}CtlLogin$IoEmail"
PASSWORD_FIELD = f"{PREFIX}CtlLogin$IoPassword"
SUBMIT_FIELD = f"{PREFIX}CtlLogin$CtlAceptar"
REMEMBER_FIELD = f"{PREFIX}CtlConfiar$dispositivo"
REMEMBER_CHOICE = "CtlSeguro"
REMEMBER_TARGET = f"{PREFIX}CtlConfiar$CtlSeguro"
BOX_HOST_PATTERN = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.wodbuster\.com", re.ASCII)
ATTEMPTS_PATTERN = re.compile(r"te quedan (\d{1,3}) intentos", re.ASCII | re.IGNORECASE)
IDU_TOKEN_PATTERN = re.compile(r"(?<![0-9a-fA-F])[0-9a-fA-F]{32}(?![0-9a-fA-F])", re.ASCII)
HOUR_PATTERN = re.compile(r"(\d\d):(\d\d):(\d\d)", re.ASCII)
EPOCH = date(1970, 1, 1)
SECONDS_PER_DAY = 86400


def parse_box(raw):
    """Normalise and validate a box host name, or raise ConfigError."""
    value = (raw or "").strip()
    if value.lower().startswith("https://"):
        value = value[8:]
    if value.endswith("/"):
        value = value[:-1]
    value = value.lower()
    if value in RESERVED_HOSTS or not BOX_HOST_PATTERN.fullmatch(value):
        raise ConfigError("box host is not valid")
    return value


def is_platform_url(url):
    """Return True for an HTTPS URL on wodbuster.com or a subdomain."""
    if any(ord(c) <= 0x20 or ord(c) == 0x7F or c.isspace() or c == "\\" for c in url):
        return False
    try:
        parsed = urlsplit(url)
    except ValueError:
        return False
    if parsed.scheme != "https" or not parsed.netloc or "@" in parsed.netloc or ":" in parsed.netloc:
        return False
    host = parsed.netloc.lower()
    if parsed.hostname != host:
        return False
    return host == "wodbuster.com" or host.endswith(".wodbuster.com")


def _time_of(text):
    parts = HOUR_PATTERN.fullmatch(text) if isinstance(text, str) else None
    if parts is None:
        return None
    h, m, sec = (int(p) for p in parts.groups())
    if h > 23 or m > 59 or sec > 59:
        return None
    return time(h, m, sec)


def _day_of(value):
    if type(value) is not int or value % SECONDS_PER_DAY != 0:
        return None
    try:
        return EPOCH + timedelta(days=value // SECONDS_PER_DAY)
    except (ValueError, OverflowError):
        return None


def ticks_of(day):
    return str(int(datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp()))


def _attendee(raw):
    if not isinstance(raw, dict):
        return None
    name = raw.get("DisplayName")
    if not isinstance(name, str) or not name.strip():
        return None
    photo = raw.get("UrlFoto")
    if not isinstance(photo, str) or not photo.startswith(("https://", "http://")):
        photo = None
    raw_id = raw.get("Id")
    return Attendee(str(raw_id) if raw_id is not None else "", name.strip(), photo)


def parse_day(day, body):
    """Parse a LoadClass.ashx body into a DayAgenda (pure, testable)."""
    if not isinstance(body, dict) or not isinstance(body.get("Data"), list):
        raise UnexpectedResponse("response has an unexpected shape")
    if str(body.get("ToDay")) != ticks_of(day):
        raise UnexpectedResponse("response is not for the requested day")
    classes = []
    seen = set()
    for hour in body["Data"]:
        if not isinstance(hour, dict):
            raise UnexpectedResponse("response has an unexpected shape")
        at = _time_of(hour.get("Hora"))
        values = hour.get("Valores")
        if at is None or not isinstance(values, list):
            raise UnexpectedResponse("response has an unexpected shape")
        for item in values:
            classes.append(_parse_class(day, at, item, seen))
    classes.sort(key=lambda c: (c.start, c.activity))
    opens_in = None
    raw_opens = body.get("SegundosHastaPublicacion")
    if not classes and type(raw_opens) in (int, float) and raw_opens > 0 \
            and body.get("TipoNoClases", "") == "":
        opens_in = float(raw_opens)
    return DayAgenda(day=day, classes=tuple(classes), opens_in_seconds=opens_in)


def _parse_class(day, at, item, seen):
    valor = item.get("Valor") if isinstance(item, dict) else None
    state = item.get("TipoEstado") if isinstance(item, dict) else None
    waiting = item.get("BorrableAviso", False) if isinstance(item, dict) else None
    if not isinstance(valor, dict) or not isinstance(state, str) or not isinstance(waiting, bool):
        raise UnexpectedResponse("response has an unexpected shape")
    raw_id = valor.get("Id")
    name = valor.get("Nombre")
    capacity = valor.get("Plazas")
    athletes = valor.get("AtletasEntrenando")
    if not (type(raw_id) is int or (isinstance(raw_id, str) and raw_id)):
        raise UnexpectedResponse("response has an unexpected shape")
    if not isinstance(name, str) or not name or type(capacity) is not int or capacity < 0 \
            or not isinstance(athletes, list):
        raise UnexpectedResponse("response has an unexpected shape")
    class_id = str(raw_id)
    if class_id in seen:
        raise UnexpectedResponse("response has an unexpected shape")
    seen.add(class_id)
    attendees = tuple(a for a in (_attendee(x) for x in athletes) if a is not None)
    # Keep the booked count honest even if an attendee entry is malformed.
    if len(attendees) < len(athletes):
        attendees = attendees + tuple(
            Attendee("", "—") for _ in range(len(athletes) - len(attendees)))
    waitlist = valor.get("AtletasEnListaDeEspera")
    return GymClass(
        id=class_id, day=day, start=at, activity=name, capacity=capacity,
        attendees=attendees, state=state, waiting=waiting and state == "",
        waitlist_count=waitlist if type(waitlist) is int and waitlist >= 0 else 0,
    )


def parse_services(body):
    """Parse a Master_MisServicios body into ServicesInfo (pure, testable)."""
    if not isinstance(body, dict):
        raise UnexpectedResponse("response has an unexpected shape")
    credits = body.get("Bonos")
    if type(credits) is float and credits == int(credits):
        credits = int(credits)
    if type(credits) is not int:
        credits = None
    bookings = []
    for key, waiting in (("Reservas", False), ("Espera", True)):
        days = body.get(key)
        if not isinstance(days, list):
            continue
        for entry in days:
            day = _day_of(entry.get("Fecha")) if isinstance(entry, dict) else None
            items = entry.get("Clases") if isinstance(entry, dict) else None
            if day is None or not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                if not waiting and (item.get("Perdida") or item.get("Borrada")):
                    continue
                at = _time_of(item.get("Hora"))
                if at is None or item.get("Id") is None:
                    continue
                bookings.append(Booking(str(item["Id"]), day, at, waiting))
    bookings.sort(key=lambda b: (b.day, b.start))
    return ServicesInfo(
        start=_day_of(body.get("Desde")), end=_day_of(body.get("Hasta")),
        credits=credits, credits_expires=_day_of(body.get("BonosFechaFin")),
        bookings=tuple(bookings),
    )


class _FormParser(HTMLParser):
    """Extract forms (action, hidden fields, field types/options) and text."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.forms = []
        self._form = None
        self._select = None
        self._skip = 0
        self._text = []

    @property
    def visible_text(self):
        return " ".join("".join(self._text).split())

    def handle_starttag(self, tag, attrs):
        name = tag.lower()
        if name in ("script", "style"):
            self._skip += 1
            return
        attr = {k.lower(): ("" if v is None else v) for k, v in attrs}
        if name == "form":
            self._form = {"action": attr.get("action", ""),
                          "method": attr.get("method", "get").strip().lower(),
                          "hidden": {}, "fields": {}, "options": {}}
            self.forms.append(self._form)
            return
        if self._form is None or "disabled" in attr:
            return
        if name == "select":
            self._select = attr.get("name") or None
            if self._select:
                self._form["fields"][self._select] = ("select", "")
            return
        if name == "option" and self._select:
            self._form["options"].setdefault(self._select, set()).add(attr.get("value", ""))
            return
        if name in ("input", "button"):
            field = attr.get("name", "")
            if not field:
                return
            ftype = attr.get("type", "submit" if name == "button" else "text").strip().lower()
            value = attr.get("value", "")
            if ftype == "hidden":
                self._form["hidden"][field] = value
            self._form["fields"][field] = (ftype, value)
            self._form["options"].setdefault(field, set()).add(value)

    def handle_endtag(self, tag):
        name = tag.lower()
        if name in ("script", "style") and self._skip > 0:
            self._skip -= 1
        elif name == "form":
            self._form = None
            self._select = None
        elif name == "select":
            self._select = None

    def handle_data(self, data):
        if self._skip == 0:
            self._text.append(data)


def _parse_page(html):
    parser = _FormParser()
    parser.feed(html)
    parser.close()
    return parser


class WodBusterApi:
    """Member session client. One login, cached cookie + idu, re-login once."""

    def __init__(self, session, email, password, box=None):
        self._session = session  # aiohttp ClientSession owned by HA
        self._email = email
        self._password = password
        self.box = parse_box(box) if box else None
        self._auth = None
        self._idu = None

    @property
    def base_url(self):
        return f"https://{self.box}" if self.box else None

    async def async_login(self):
        """Log in, detect the box when needed and verify the session."""
        if not self._email.strip() or not self._password:
            raise ConfigError("email or password is missing")
        jar = aiohttp.CookieJar(unsafe=False)
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(cookie_jar=jar, timeout=timeout) as client:
            auth = await self._authenticate(client)
            if self.box is None:
                detected, auth = await self._detect_box(client, auth)
                if detected is None:
                    raise BoxNotFound("could not detect the box automatically")
                self.box = detected
            reservas = await self._send_step(
                client, "GET", f"{self.base_url}{RESERVAS_PATH}")
            html = await reservas.text(errors="replace")
            matches = set(IDU_TOKEN_PATTERN.findall(html))
            if len(matches) != 1:
                raise UnexpectedResponse("cannot determine unique idu")
            self._idu = next(iter(matches))
            auth = self._cookie(jar) or auth
        self._auth = auth
        # Verify against a real handler before declaring success.
        await self.async_load_day(date.today())
        return self.box

    async def _authenticate(self, client):
        page = await self._send_step(client, "GET", LOGIN_URL)
        parsed = _parse_page(await page.text(errors="replace"))
        form = None
        for candidate in parsed.forms:
            if candidate["method"] != "post":
                continue
            email = candidate["fields"].get(EMAIL_FIELD)
            password = candidate["fields"].get(PASSWORD_FIELD)
            submit = candidate["fields"].get(SUBMIT_FIELD)
            if email and password and submit and password[0] == "password" \
                    and submit[0] == "submit" \
                    and email[0] not in ("hidden", "submit", "button", "radio", "checkbox"):
                form = candidate
                break
        if form is None:
            raise UnexpectedResponse("unexpected login page")
        after = await self._post_form(client, str(page.url), form, {
            EMAIL_FIELD: self._email,
            PASSWORD_FIELD: self._password,
            SUBMIT_FIELD: form["fields"][SUBMIT_FIELD][1],
        })
        auth = self._cookie(client.cookie_jar)
        if auth:
            return auth
        parsed = _parse_page(await after.text(errors="replace"))
        if any(t == "password" for f in parsed.forms for t, _ in f["fields"].values()):
            match = ATTEMPTS_PATTERN.search(parsed.visible_text)
            raise LoginRejected(attempts_left=int(match.group(1)) if match else None)
        remember = None
        for candidate in parsed.forms:
            if candidate["method"] == "post" \
                    and REMEMBER_CHOICE in candidate["options"].get(REMEMBER_FIELD, set()):
                remember = candidate
                break
        if remember is None:
            raise UnexpectedResponse("unexpected page after login")
        await self._post_form(client, str(after.url), remember, {
            REMEMBER_FIELD: REMEMBER_CHOICE,
            "__EVENTTARGET": REMEMBER_TARGET,
        })
        auth = self._cookie(client.cookie_jar)
        if not auth:
            raise UnexpectedResponse("login did not issue a session cookie")
        return auth

    async def _detect_box(self, client, auth):
        try:
            response = await client.get(ROADTOBOX_URL, allow_redirects=False)
        except aiohttp.ClientError as err:
            raise Unreachable("platform is unreachable") from err
        self._check_challenge(response)
        auth = self._cookie(client.cookie_jar) or auth
        if response.status in (301, 302, 303):
            location = response.headers.get("Location", "")
            target = urljoin(str(response.url), location)
            if not location or not is_platform_url(target):
                raise UnexpectedResponse("redirect target is not allowed")
            host = urlsplit(target).hostname
            try:
                return parse_box(host), auth
            except ConfigError:
                return None, auth
        if response.status == 200:
            parsed = _parse_page(await response.text(errors="replace"))
            if any(t == "password" for f in parsed.forms for t, _ in f["fields"].values()):
                raise UnexpectedResponse("unexpected login page while detecting box")
            return None, auth
        raise UnexpectedResponse(f"unexpected response: status {response.status}")

    @staticmethod
    def _cookie(jar):
        values = [c.value for c in jar if c.key == ".WBAuth" and c.value]
        if len(values) > 1:
            raise UnexpectedResponse("unexpected session cookie")
        return values[0] if values else None

    @staticmethod
    def _check_challenge(response):
        if response.headers.get("cf-mitigated", "").strip().lower() == "challenge":
            raise Blocked("request blocked by a challenge")

    async def _send_step(self, client, method, url, data=None, headers=None):
        try:
            response = await client.request(
                method, url, data=data, headers=headers, allow_redirects=False)
            for _ in range(5):
                self._check_challenge(response)
                if response.status not in (301, 302, 303):
                    break
                location = response.headers.get("Location", "")
                target = urljoin(str(response.url), location)
                if not location or not is_platform_url(target):
                    raise UnexpectedResponse("redirect target is not allowed")
                response = await client.get(target, allow_redirects=False)
        except aiohttp.ClientError as err:
            raise Unreachable("platform is unreachable") from err
        self._check_challenge(response)
        if response.status != 200:
            raise UnexpectedResponse(f"unexpected response: status {response.status}")
        return response

    async def _post_form(self, client, page_url, form, extra):
        target = urljoin(page_url, form["action"])
        if not is_platform_url(target):
            raise UnexpectedResponse("form action is not allowed")
        payload = dict(form["hidden"])
        payload.update(extra)
        return await self._send_step(
            client, "POST", target, data=payload, headers={"Referer": page_url})

    def _params(self, day):
        millis = int(datetime.now(timezone.utc).timestamp() * 1000)
        return {"ticks": ticks_of(day), "idu": self._idu, "_": str(millis)}

    async def _get_json(self, path, params, *, retry_login=True):
        if self._auth is None or self._idu is None:
            await self.async_login()
        url = f"{self.base_url}{path}"
        try:
            response = await self._session.get(
                url, params=params, allow_redirects=False,
                headers={"X-Requested-With": "XMLHttpRequest",
                         "Cookie": f".WBAuth={self._auth}"},
                timeout=aiohttp.ClientTimeout(total=20))
            body_bytes = await response.read()
        except aiohttp.ClientError as err:
            raise Unreachable("platform is unreachable") from err
        self._check_challenge(response)
        media = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if response.status == 200 and media == "text/html" and b"401.2" in body_bytes:
            if retry_login:
                self._auth = None
                self._idu = None
                await self.async_login()
                return await self._get_json(path, params, retry_login=False)
            raise SessionExpired("session expired")
        if response.status != 200 or media not in ("text/json", "application/json"):
            raise UnexpectedResponse(
                f"unexpected response: status {response.status}, media type {media or 'none'}")
        try:
            return json.loads(body_bytes.decode("utf-8-sig"))
        except (ValueError, UnicodeDecodeError) as err:
            raise UnexpectedResponse("unreadable body") from err

    async def async_load_day(self, day):
        body = await self._get_json(f"{HANDLERS_PATH}LoadClass.ashx", self._params(day))
        return parse_day(day, body)

    async def async_services(self):
        if self._auth is None or self._idu is None:
            await self.async_login()
        body = await self._get_json(SERVICES_PATH, {"id": self._idu})
        return parse_services(body)

    async def async_send(self, action, gym_class, *, confirm=False):
        """Send one write. Returns dict with correct/needs_confirm flags."""
        if action not in HANDLER_OF:
            raise ValueError(f"unknown action {action}")
        if confirm and action != "cancel":
            raise ValueError("confirm applies to cancel only")
        params = {"id": gym_class.id, **self._params(gym_class.day), "connectionId": ""}
        if action == "cancel":
            params["l"] = "1"
            if confirm:
                params["confirm"] = "1"
        body = await self._get_json(
            f"{HANDLERS_PATH}{HANDLER_OF[action]}.ashx", params)
        if isinstance(body, dict) and "NeedConfirm" in body:
            need = body["NeedConfirm"]
            if not isinstance(need, bool):
                raise UnexpectedResponse("response has an unexpected shape")
            if need:
                if action == "cancel" and not confirm and "Res" not in body:
                    return {"correct": False, "needs_confirm": True,
                            "needs_approval": False}
                raise UnexpectedResponse("response has an unexpected shape")
        if action in ("waitlist_join", "waitlist_leave"):
            if not isinstance(body, dict) or not isinstance(body.get("Data"), list) \
                    or str(body.get("ToDay")) != params["ticks"]:
                raise UnexpectedResponse("response has an unexpected shape")
            return {"correct": True, "needs_confirm": False, "needs_approval": False}
        reply = body.get("Res") if isinstance(body, dict) else None
        if not isinstance(reply, dict) or not isinstance(reply.get("EsCorrecto"), bool):
            raise UnexpectedResponse("response has an unexpected shape")
        needs = reply.get("NeedAdminConfirm")
        return {"correct": reply["EsCorrecto"], "needs_confirm": False,
                "needs_approval": needs is True}
