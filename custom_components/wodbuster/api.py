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
import logging
import re
import unicodedata
from datetime import date, datetime, time, timedelta, timezone
from html.parser import HTMLParser
from urllib.parse import urlencode, urljoin, urlsplit

try:  # Home Assistant provides aiohttp; tests import the pure parsers only.
    import aiohttp
except ImportError:  # pragma: no cover
    aiohttp = None

from .errors import (
    Blocked,
    BoxNotFound,
    ConfigError,
    LoginRejected,
    MultipleBoxes,
    SessionExpired,
    UnexpectedResponse,
    Unreachable,
)

_LOGGER = logging.getLogger(__name__)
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
# A plain Python/aiohttp User-Agent can trip bot rules on the platform;
# present as a regular browser, like the app's WebView does.
BROWSER_HEADERS = {
    # Desktop UA: a mobile UA can be served the app-oriented variant
    # of the login (device-trust interstitials) instead of the plain
    # web form the CLI posts to.
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.7",
}
REJECTED_PHRASES = (
    "contraseña incorrecta", "contrasena incorrecta",
    "usuario o contraseña", "correo o contraseña",
    "datos de acceso incorrectos", "credenciales incorrectas",
    "incorrect password", "invalid credentials",
    "wrong password", "login incorrecto",
)
IDU_CONTEXT_PATTERN = re.compile(
    r"idu[\"']?\s*[:=]\s*[\"']?([0-9a-fA-F]{32})(?![0-9a-fA-F])", re.ASCII)
TITLE_PATTERN = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
LINK_PATTERN = re.compile(
    r"<a\b[^>]*href\s*=\s*[\"']([^\"']+)[\"'][^>]*>(.*?)</a>",
    re.IGNORECASE | re.DOTALL)
TAG_PATTERN = re.compile(r"<[^>]+>")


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


def _normalise_name(text):
    """Lowercase, strip accents and keep letters/digits/spaces only."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    plain = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", plain.lower()).split())


def slug_candidates(name):
    """Candidate box hosts for a gym name as shown in the app.

    "Adse Academy" -> adseacademy, adse-academy, adse. Every candidate
    is verified against the box page title before use, so a loose
    candidate cannot silently land on the wrong gym.
    """
    words = _normalise_name(name).split()
    if not words:
        return []
    candidates = ["".join(words), "-".join(words)]
    if len(words) > 1:
        candidates.append(words[0])
    hosts = []
    for slug in candidates:
        host = f"{slug}.wodbuster.com"
        if host not in hosts and BOX_HOST_PATTERN.fullmatch(host) \
                and host not in RESERVED_HOSTS:
            hosts.append(host)
    return hosts


def title_matches_name(title, name):
    """True when a box page title plausibly is the gym the user typed."""
    title_norm = _normalise_name(TAG_PATTERN.sub(" ", title or ""))
    name_norm = _normalise_name(name)
    if not title_norm or not name_norm:
        return False
    compact_title = title_norm.replace(" ", "")
    compact_name = name_norm.replace(" ", "")
    if compact_name in compact_title or compact_title in compact_name:
        return True
    title_words = set(title_norm.split())
    name_words = [w for w in name_norm.split() if len(w) > 2]
    return bool(name_words) and all(w in title_words for w in name_words)


def page_title(html):
    match = TITLE_PATTERN.search(html or "")
    return " ".join(TAG_PATTERN.sub(" ", match.group(1)).split()) if match else ""


def extract_idu(html):
    """Extract the member idu token from the reservas page.

    Prefer a token that appears in an idu context; fall back to a
    unique 32-hex token, then to the most repeated one. Other 32-hex
    strings (scripts, analytics) must not break the login.
    """
    contextual = IDU_CONTEXT_PATTERN.findall(html or "")
    if contextual:
        return max(set(contextual), key=contextual.count)
    tokens = IDU_TOKEN_PATTERN.findall(html or "")
    if not tokens:
        raise UnexpectedResponse("cannot determine idu")
    counts = {token: tokens.count(token) for token in set(tokens)}
    best = max(counts.values())
    winners = [token for token, count in counts.items() if count == best]
    if len(winners) == 1 and (len(counts) == 1 or best > 1):
        return winners[0]
    _LOGGER.warning(
        "WodBuster reservas page has %d distinct idu candidates", len(counts))
    raise UnexpectedResponse("cannot determine unique idu")


def parse_box_choices(html, page_url):
    """Box links on a choose-your-box page: [(host, label), ...]."""
    choices = []
    seen = set()
    for href, label_html in LINK_PATTERN.findall(html or ""):
        target = urljoin(page_url, href)
        if not is_platform_url(target):
            continue
        host = urlsplit(target).hostname or ""
        try:
            host = parse_box(host)
        except ConfigError:
            continue
        if host in seen:
            continue
        seen.add(host)
        label = " ".join(TAG_PATTERN.sub(" ", label_html).split())
        choices.append((host, label or host))
    return choices


def build_form_body(form, extra):
    """URL-encoded ASP.NET postback body (never multipart).

    Includes the form's own default field values (checked boxes and
    radios, selected options, prefilled inputs) like a browser does;
    posting only hidden fields plus credentials drops any default the
    server expects back.
    """
    payload = dict(form["hidden"])
    payload.update(form.get("defaults", {}))
    payload.update(extra)
    return urlencode(payload)


def normalise_email(email):
    """Email as the platform stores it: trimmed and lowercased.

    The app lowercases the address; posting it with the capitals the
    user typed can be rejected as a different account.
    """
    return (email or "").strip().casefold()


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
    # Plan name / next payment: the documented Master_MisServicios body
    # (Desde, Hasta, Bonos, BonosFechaFin, DiasCortesia, Domiciliado,
    # Reservas, Espera) carries neither. Read them only if a gym's
    # reply actually includes a recognisable field; never invent one.
    plan_name = None
    for key in ("NombreTarifa", "Tarifa", "NombrePlan", "Plan",
                "NombreServicio", "Servicio"):
        value = body.get(key)
        if isinstance(value, str) and value.strip():
            plan_name = value.strip()
            break
    next_payment = None
    for key in ("FechaProximoPago", "ProximoPago", "FechaPago",
                "FechaRenovacion", "Renovacion"):
        next_payment = _day_of(body.get(key))
        if next_payment is not None:
            break
    courtesy = body.get("DiasCortesia")
    direct = body.get("Domiciliado")
    return ServicesInfo(
        start=_day_of(body.get("Desde")), end=_day_of(body.get("Hasta")),
        credits=credits, credits_expires=_day_of(body.get("BonosFechaFin")),
        bookings=tuple(bookings), plan_name=plan_name,
        next_payment=next_payment,
        courtesy_days=courtesy if type(courtesy) is int and courtesy >= 0 else None,
        direct_debit=direct if isinstance(direct, bool) else None,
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
                          "hidden": {}, "fields": {}, "options": {},
                          "defaults": {}}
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
            value = attr.get("value", "")
            self._form["options"].setdefault(self._select, set()).add(value)
            if "selected" in attr or self._select not in self._form["defaults"]:
                self._form["defaults"][self._select] = value
            return
        if name in ("input", "button"):
            field = attr.get("name", "")
            if not field:
                return
            ftype = attr.get("type", "submit" if name == "button" else "text").strip().lower()
            value = attr.get("value", "")
            if ftype == "hidden":
                self._form["hidden"][field] = value
            elif ftype in ("checkbox", "radio"):
                if "checked" in attr:
                    self._form["defaults"][field] = value or "on"
            elif ftype not in ("submit", "button", "image", "file", "password") \
                    and "value" in attr:
                self._form["defaults"][field] = value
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


def _has_password_field(forms):
    return any(t == "password" for f in forms for t, _ in f["fields"].values())


def login_rejected(parsed, final_url):
    """True only with positive evidence the credentials were rejected.

    A rejection phrase or an attempts-left counter, or the exact
    login form served again from login.aspx. Any other password
    field (a header mini-form, a device-trust or box-choice page)
    is not evidence: those fall through to cannot_connect with the
    step logged, instead of telling the user their password is wrong.
    """
    text = parsed.visible_text.lower()
    if any(phrase in text for phrase in REJECTED_PHRASES) \
            or ATTEMPTS_PATTERN.search(text) is not None:
        return True
    if not urlsplit(final_url).path.lower().endswith("/login.aspx"):
        return False
    return any(
        EMAIL_FIELD in form["fields"]
        and form["fields"].get(PASSWORD_FIELD, ("", ""))[0] == "password"
        for form in parsed.forms)


class WodBusterApi:
    """Member session client. One login, cached cookie + idu, re-login once.

    The session cookie + idu can be persisted by the caller (the
    coordinator's private Store) and restored on the next start, so
    restarting Home Assistant reuses the remembered-device session
    instead of a fresh password login, which WodBuster reports to
    the member by email as a new sign-in. A full login only happens
    when there is no saved session or WodBuster rejects it.
    """

    def __init__(self, session, email, password, box=None):
        self._session = session  # aiohttp ClientSession owned by HA
        self._email = normalise_email(email)
        self._password = password
        self.box = parse_box(box) if box else None
        self._auth = None
        self._idu = None
        self._session_changed = None  # async callback(exported session or None)

    def restore_session(self, saved, session_changed=None):
        """Reuse a persisted session; return True when it was usable.

        ``saved`` is what export_session returned on a previous run.
        Anything malformed is ignored, never logged: the next request
        then does one full login and saves the fresh session.
        """
        self._session_changed = session_changed
        if not isinstance(saved, dict):
            return False
        auth = saved.get("auth")
        idu = saved.get("idu")
        box = saved.get("box")
        if not isinstance(auth, str) or not auth or len(auth) > 4096:
            return False
        if not isinstance(idu, str) or not re.fullmatch(r"[0-9a-fA-F]{32}", idu):
            return False
        try:
            saved_box = parse_box(box) if box else None
        except ConfigError:
            return False
        if self.box and saved_box and saved_box != self.box:
            return False
        self.box = self.box or saved_box
        self._auth = auth
        self._idu = idu
        _LOGGER.debug("WodBuster: reusing saved session for %s", self.box)
        return True

    def export_session(self):
        """Session to persist, or None. Never includes the password."""
        if not self._auth or not self._idu:
            return None
        return {"auth": self._auth, "idu": self._idu, "box": self.box}

    async def _notify_session_changed(self):
        if self._session_changed is None:
            return
        try:
            await self._session_changed(self.export_session())
        except Exception as err:  # persistence must not break polling
            _LOGGER.warning(
                "WodBuster: could not save session (%s); "
                "next restart will sign in again", type(err).__name__)

    @property
    def base_url(self):
        return f"https://{self.box}" if self.box else None

    async def async_resolve_gym(self, raw):
        """Resolve the gym field: host, gym name as in the app, or empty.

        Sets and returns the box host, or None when empty (detect after
        login). A name is slugified and each candidate host is checked:
        it must answer and its page title must match the typed name.
        WodBuster publishes no public directory of boxes, so there is
        no full list to offer; name, address and auto-detection cover
        every gym.
        """
        value = (raw or "").strip()
        if not value:
            return None
        try:
            self.box = parse_box(value)
            return self.box
        except ConfigError:
            pass
        for host in slug_candidates(value):
            title = await self._probe_box(host)
            if title is not None and title_matches_name(title, value):
                _LOGGER.debug("WodBuster gym name resolved to %s", host)
                self.box = host
                return host
            _LOGGER.debug(
                "WodBuster gym candidate %s did not match (title: %r)",
                host, title)
        raise BoxNotFound("no box matches that gym name")

    async def _probe_box(self, host):
        """Return the public page title of a box host, or None."""
        try:
            response = await self._session.get(
                f"https://{host}/", allow_redirects=False,
                headers=BROWSER_HEADERS,
                timeout=aiohttp.ClientTimeout(total=15))
            body = await response.text(errors="replace")
        except Exception as err:  # network, DNS, timeout: not this box
            _LOGGER.debug("WodBuster box probe %s failed: %s", host, type(err).__name__)
            return None
        if response.status != 200:
            _LOGGER.debug(
                "WodBuster box probe %s answered HTTP %s", host, response.status)
            return None
        return page_title(body)

    async def async_gym_name(self):
        """Gym label from the box public page title, or None.

        The box root page title is the gym name as members see it
        (for example "Adse Academy"); the card header shows it
        instead of a generic WodBuster title.
        """
        if not self.box:
            return None
        title = await self._probe_box(self.box)
        return title.strip() if title and title.strip() else None

    async def async_login(self):
        """Log in, detect the box when needed and verify the session."""
        if not self._email.strip() or not self._password:
            raise ConfigError("email or password is missing")
        try:
            # Send cookie values verbatim like httpx/the browser:
            # aiohttp otherwise quotes values with special characters,
            # which can lose the ASP.NET session between GET and POST.
            jar = aiohttp.CookieJar(unsafe=False, quote_cookie=False)
        except TypeError:  # very old aiohttp
            jar = aiohttp.CookieJar(unsafe=False)
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(
                cookie_jar=jar, timeout=timeout,
                headers=BROWSER_HEADERS) as client:
            auth = await self._authenticate(client)
            if self.box is None:
                detected, auth = await self._detect_box(client, auth)
                if detected is None:
                    raise BoxNotFound("could not detect the box automatically")
                self.box = detected
            _LOGGER.debug("WodBuster login: fetching reservas from %s", self.box)
            reservas = await self._send_step(
                client, "GET", f"{self.base_url}{RESERVAS_PATH}",
                headers={"Cookie": f".WBAuth={auth}"})
            html = await reservas.text(errors="replace")
            if _has_password_field(_parse_page(html).forms):
                _LOGGER.warning(
                    "WodBuster reservas on %s returned the login page; "
                    "session cookie was not accepted there", self.box)
                raise UnexpectedResponse("session not accepted by the box")
            self._idu = extract_idu(html)
            auth = self._cookie(jar) or auth
        self._auth = auth
        # Verify against a real handler before declaring success.
        # No login retry on the verification load: if the fresh
        # session is rejected, fail instead of posting the
        # password again in a recursive login.
        await self.async_load_day(date.today(), retry_login=False)
        _LOGGER.debug("WodBuster login verified for %s", self.box)
        await self._notify_session_changed()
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
            _LOGGER.warning(
                "WodBuster login page has no recognised login form "
                "(forms found: %d)", len(parsed.forms))
            raise UnexpectedResponse("unexpected login page")
        _LOGGER.debug(
            "WodBuster login: posting credentials form (%d hidden fields)",
            len(form["hidden"]))
        after = await self._post_form(client, str(page.url), form, {
            EMAIL_FIELD: self._email,
            PASSWORD_FIELD: self._password,
            SUBMIT_FIELD: form["fields"][SUBMIT_FIELD][1],
        })
        auth = self._cookie(client.cookie_jar)
        if auth:
            _LOGGER.debug("WodBuster login: session cookie issued")
            return auth
        body = await after.text(errors="replace")
        parsed = _parse_page(body)
        # The remember-device page is a post-login intermediate, never
        # a rejection, even if it carries a password field elsewhere.
        remember = None
        for candidate in parsed.forms:
            if candidate["method"] == "post" \
                    and REMEMBER_CHOICE in candidate["options"].get(REMEMBER_FIELD, set()):
                remember = candidate
                break
        if remember is None and login_rejected(parsed, str(after.url)):
            match = ATTEMPTS_PATTERN.search(parsed.visible_text)
            _LOGGER.warning(
                "WodBuster login rejected the email/password at %s%s "
                "(HTTP %s, title: %r, attempts left: %s)",
                urlsplit(str(after.url)).hostname,
                urlsplit(str(after.url)).path, after.status,
                page_title(body)[:80],
                match.group(1) if match else "unknown")
            raise LoginRejected(attempts_left=int(match.group(1)) if match else None)
        if remember is None:
            _LOGGER.warning(
                "WodBuster login: unexpected page after login at %s%s "
                "(HTTP %s, title: %r, password field: %s, "
                "cookie names: %s)",
                urlsplit(str(after.url)).hostname,
                urlsplit(str(after.url)).path, after.status,
                page_title(body)[:80],
                _has_password_field(parsed.forms),
                sorted({c.key for c in client.cookie_jar}))
            raise UnexpectedResponse("unexpected page after login")
        _LOGGER.debug("WodBuster login: answering remember-device form")
        await self._post_form(client, str(after.url), remember, {
            REMEMBER_FIELD: REMEMBER_CHOICE,
            "__EVENTTARGET": REMEMBER_TARGET,
        })
        auth = self._cookie(client.cookie_jar)
        if not auth:
            _LOGGER.warning(
                "WodBuster login: no session cookie after remember-device "
                "(cookie names: %s)",
                sorted({c.key for c in client.cookie_jar}))
            raise UnexpectedResponse("login did not issue a session cookie")
        return auth

    async def _detect_box(self, client, auth):
        try:
            response = await client.get(
                ROADTOBOX_URL, allow_redirects=False,
                headers={"Cookie": f".WBAuth={auth}"})
        except (aiohttp.ClientError, TimeoutError) as err:
            raise Unreachable("platform is unreachable") from err
        self._check_challenge(response)
        auth = self._cookie(client.cookie_jar) or auth
        _LOGGER.debug(
            "WodBuster box detection: roadtobox answered HTTP %s",
            response.status)
        if response.status in (301, 302, 303):
            location = response.headers.get("Location", "")
            target = urljoin(str(response.url), location)
            if not location or not is_platform_url(target):
                raise UnexpectedResponse("redirect target is not allowed")
            host = urlsplit(target).hostname
            try:
                return parse_box(host), auth
            except ConfigError:
                # Redirected within the platform, likely a choose-box
                # page for accounts in several gyms: read it.
                page = await self._send_step(
                    client, "GET", target,
                    headers={"Cookie": f".WBAuth={auth}"})
                return self._box_from_page(
                    await page.text(errors="replace"), str(page.url)), auth
        if response.status == 200:
            html = await response.text(errors="replace")
            parsed = _parse_page(html)
            if _has_password_field(parsed.forms):
                raise UnexpectedResponse("unexpected login page while detecting box")
            return self._box_from_page(html, str(response.url)), auth
        raise UnexpectedResponse(f"unexpected response: status {response.status}")

    @staticmethod
    def _box_from_page(html, page_url):
        choices = parse_box_choices(html, page_url)
        if len(choices) == 1:
            return choices[0][0]
        if len(choices) > 1:
            _LOGGER.debug(
                "WodBuster account has %d boxes; asking the user to pick",
                len(choices))
            raise MultipleBoxes(choices=choices)
        return None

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
        step = f"{method} {urlsplit(url).hostname}{urlsplit(url).path}"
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
                _LOGGER.debug(
                    "WodBuster %s -> HTTP %s to %s%s", step, response.status,
                    urlsplit(target).hostname, urlsplit(target).path)
                # Keep the explicit session cookie across redirects: the
                # jar may not send a host-only cookie to a box subdomain.
                response = await client.get(
                    target, allow_redirects=False, headers=headers)
        except (aiohttp.ClientError, TimeoutError) as err:
            _LOGGER.warning(
                "WodBuster %s failed: %s", step, type(err).__name__)
            raise Unreachable("platform is unreachable") from err
        self._check_challenge(response)
        _LOGGER.debug("WodBuster %s -> HTTP %s", step, response.status)
        if response.status != 200:
            _LOGGER.warning(
                "WodBuster %s answered HTTP %s", step, response.status)
            raise UnexpectedResponse(f"unexpected response: status {response.status}")
        return response

    async def _post_form(self, client, page_url, form, extra):
        target = urljoin(page_url, form["action"])
        if not is_platform_url(target):
            raise UnexpectedResponse("form action is not allowed")
        # Explicit URL-encoded body: ASP.NET postbacks do not accept
        # multipart, and aiohttp's dict handling is version-dependent.
        return await self._send_step(
            client, "POST", target, data=build_form_body(form, extra),
            headers={"Referer": page_url,
                     "Content-Type": "application/x-www-form-urlencoded"})

    def _params(self, day):
        millis = int(datetime.now(timezone.utc).timestamp() * 1000)
        return {"ticks": ticks_of(day), "idu": self._idu, "_": str(millis)}

    async def _ensure_session(self):
        """Log in before building any request that needs auth/idu.

        A fresh instance (the coordinator's first refresh) has neither
        yet: building params first put idu=None into the query and
        aiohttp raised "Invalid variable type ... got None", which
        left the entry in setup retry with no entities. The config
        flow never hit it because async_login sets both before its
        verification load.
        """
        if self._auth is None or self._idu is None:
            _LOGGER.debug("WodBuster: no cached session, logging in first")
            await self.async_login()

    async def _get_json(self, path, params, *, retry_login=True):
        await self._ensure_session()
        # Defence in depth: never hand aiohttp a None query value.
        params = {k: str(v) for k, v in (params or {}).items() if v is not None}
        url = f"{self.base_url}{path}"
        try:
            response = await self._session.get(
                url, params=params, allow_redirects=False,
                headers={**BROWSER_HEADERS,
                         "X-Requested-With": "XMLHttpRequest",
                         "Cookie": f".WBAuth={self._auth}"},
                timeout=aiohttp.ClientTimeout(total=20))
            body_bytes = await response.read()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise Unreachable("platform is unreachable") from err
        self._check_challenge(response)
        rotated = response.cookies.get(".WBAuth") if hasattr(response, "cookies") else None
        if rotated is not None and rotated.value and rotated.value != self._auth:
            self._auth = rotated.value
            await self._notify_session_changed()
        media = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if response.status == 200 and media == "text/html" and b"401.2" in body_bytes:
            if retry_login:
                _LOGGER.debug(
                    "WodBuster: saved session rejected, signing in again")
                self._auth = None
                self._idu = None
                await self._notify_session_changed()
                await self.async_login()
                # Params were built with the old member token;
                # refresh it. "idu" always, and "id" only on the
                # services call where it is the member token: in
                # a booking call "id" is the class id and must
                # stay as the caller sent it.
                params = {
                    k: (self._idu if k == "idu" or (
                        k == "id" and path == SERVICES_PATH) else v)
                    for k, v in params.items()}
                return await self._get_json(path, params, retry_login=False)
            raise SessionExpired("session expired")
        if response.status != 200 or media not in ("text/json", "application/json"):
            raise UnexpectedResponse(
                f"unexpected response: status {response.status}, media type {media or 'none'}")
        try:
            return json.loads(body_bytes.decode("utf-8-sig"))
        except (ValueError, UnicodeDecodeError) as err:
            raise UnexpectedResponse("unreadable body") from err

    async def async_load_day(self, day, *, retry_login=True):
        await self._ensure_session()
        body = await self._get_json(
            f"{HANDLERS_PATH}LoadClass.ashx", self._params(day),
            retry_login=retry_login)
        return parse_day(day, body)

    async def async_services(self):
        await self._ensure_session()
        body = await self._get_json(SERVICES_PATH, {"id": self._idu})
        return parse_services(body)

    async def async_send(self, action, gym_class, *, confirm=False):
        """Send one write. Returns dict with correct/needs_confirm flags."""
        if action not in HANDLER_OF:
            raise ValueError(f"unknown action {action}")
        if confirm and action != "cancel":
            raise ValueError("confirm applies to cancel only")
        await self._ensure_session()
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
        # WodBuster sometimes explains a rejection in a text field;
        # surface it so the card can show the concrete cause instead
        # of a generic failure. Field names vary, so look for the
        # usual ones in Res and at top level.
        reason = None
        for source in (reply, body):
            for key in ("Mensaje", "mensaje", "Error", "error",
                        "Descripcion", "descripcion", "Texto", "texto",
                        "Message", "message", "Motivo", "motivo"):
                value = source.get(key)
                if isinstance(value, str) and value.strip():
                    reason = value.strip()[:300]
                    break
            if reason:
                break
        _LOGGER.debug(
            "WodBuster %s class %s on %s at %s: correct=%s "
            "needs_approval=%s reason=%s reply_fields=%s",
            action, gym_class.id, gym_class.day.isoformat(),
            gym_class.start.strftime("%H:%M"), reply["EsCorrecto"],
            needs is True, reason or "-", sorted(reply))
        return {"correct": reply["EsCorrecto"], "needs_confirm": False,
                "needs_approval": needs is True, "reason": reason}
