"""Offline tests: parsers, auto-booking decisions and agenda dates.

No network and no Home Assistant: the pure modules are loaded directly,
bypassing the package __init__ (which imports Home Assistant).
"""

import asyncio
import importlib.util
import json
import pathlib
import shutil
import subprocess
import sys
import types
import unittest
from datetime import date, datetime, time, timedelta, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG = ROOT / "custom_components" / "wodbuster"


def load(name):
    full = f"wodbuster.{name}"
    if full in sys.modules:
        return sys.modules[full]
    if "wodbuster" not in sys.modules:
        package = types.ModuleType("wodbuster")
        package.__path__ = [str(PKG)]
        sys.modules["wodbuster"] = package
    spec = importlib.util.spec_from_file_location(full, PKG / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[full] = module
    spec.loader.exec_module(module)
    return module


const = load("const")
errors = load("errors")
models = load("models")
api = load("api")
auto = load("auto_book")
move = load("move")

MONDAY = date(2026, 12, 28)  # a Monday


def class_body(day, *, state="Inscribible", capacity=18, attendees=2,
               activity="TORSO", at="14:15:00", class_id=7, waiting=False):
    return {
        "ToDay": int(api.ticks_of(day)),
        "Data": [{
            "Hora": at,
            "Valores": [{
                "TipoEstado": state,
                "BorrableAviso": waiting,
                "Valor": {
                    "Id": class_id,
                    "Nombre": activity,
                    "Plazas": capacity,
                    "HoraComienzo": at,
                    "AtletasEntrenando": [
                        {"Id": 100 + i, "DisplayName": f"Person {i}",
                         "UrlFoto": f"https://example.invalid/{i}.jpg"}
                        for i in range(attendees)
                    ],
                    "AtletasEnListaDeEspera": 3,
                },
            }],
        }],
    }


def agenda(day, **kwargs):
    return api.parse_day(day, class_body(day, **kwargs))


class ParseDayTest(unittest.TestCase):
    def test_attendees_names_and_photos_kept(self):
        day = agenda(MONDAY)
        gym_class = day.classes[0]
        self.assertEqual(gym_class.activity, "TORSO")
        self.assertEqual(gym_class.capacity, 18)
        self.assertEqual(gym_class.booked_count, 2)
        self.assertEqual(gym_class.free_spots, 16)
        self.assertEqual(gym_class.attendees[0].name, "Person 0")
        self.assertTrue(gym_class.attendees[0].photo.endswith("/0.jpg"))
        self.assertEqual(gym_class.waitlist_count, 3)

    def test_hide_attendees_option(self):
        gym_class = agenda(MONDAY).classes[0]
        self.assertIn("attendees", gym_class.as_dict(show_attendees=True))
        self.assertNotIn("attendees", gym_class.as_dict(show_attendees=False))

    def test_wrong_day_rejected(self):
        with self.assertRaises(errors.UnexpectedResponse):
            api.parse_day(MONDAY + timedelta(days=1), class_body(MONDAY))

    def test_unpublished_day_opens_in(self):
        body = {"ToDay": int(api.ticks_of(MONDAY)), "Data": [],
                "SegundosHastaPublicacion": 3600, "TipoNoClases": ""}
        day = api.parse_day(MONDAY, body)
        self.assertEqual(day.classes, ())
        self.assertEqual(day.opens_in_seconds, 3600)
        self.assertFalse(day.published)

    def test_waiting_flag_only_when_state_empty(self):
        gym_class = agenda(MONDAY, state="", waiting=True).classes[0]
        self.assertTrue(gym_class.waiting)


class ParseServicesTest(unittest.TestCase):
    def test_credits_and_bookings(self):
        epoch = date(1970, 1, 1)
        ticks = lambda d: (d - epoch).days * 86400  # noqa: E731
        body = {
            "Desde": ticks(MONDAY), "Hasta": ticks(MONDAY + timedelta(days=30)),
            "Bonos": 5, "BonosFechaFin": ticks(date(2027, 1, 31)),
            "Reservas": [{"Fecha": ticks(MONDAY), "Clases": [
                {"Id": 7, "Hora": "14:15:00", "Perdida": False, "Borrada": False},
                {"Id": 8, "Hora": "18:30:00", "Perdida": False, "Borrada": True},
            ]}],
            "Espera": [{"Fecha": ticks(MONDAY + timedelta(days=1)), "Clases": [
                {"Id": 9, "Hora": "14:15:00"}]}],
        }
        info = api.parse_services(body)
        self.assertEqual(info.credits, 5)
        self.assertEqual(info.credits_expires, date(2027, 1, 31))
        self.assertEqual([b.id for b in info.bookings], ["7", "9"])
        self.assertTrue(info.bookings[1].waiting)


class BoxTest(unittest.TestCase):
    def test_parse_box(self):
        self.assertEqual(api.parse_box("https://AdseAcademy.wodbuster.com/"),
                         "adseacademy.wodbuster.com")
        for bad in ("wodbuster.com", "evil.example.com", "", "a b.wodbuster.com"):
            with self.assertRaises(errors.ConfigError):
                api.parse_box(bad)

    def test_platform_url(self):
        self.assertTrue(api.is_platform_url("https://adseacademy.wodbuster.com/x"))
        self.assertFalse(api.is_platform_url("http://adseacademy.wodbuster.com/x"))
        self.assertFalse(api.is_platform_url("https://evil.example.com/x"))

    def test_slug_candidates_from_gym_name(self):
        self.assertEqual(
            api.slug_candidates("Adse Academy"),
            ["adseacademy.wodbuster.com", "adse-academy.wodbuster.com",
             "adse.wodbuster.com"])
        self.assertEqual(
            api.slug_candidates("La Tribu Box")[0], "latribubox.wodbuster.com")
        self.assertEqual(api.slug_candidates("  "), [])
        self.assertEqual(
            api.slug_candidates("Gimnasio Ñuñoa")[0],
            "gimnasionunoa.wodbuster.com")

    def test_title_matches_gym_name(self):
        self.assertTrue(api.title_matches_name("Adse Academy", "Adse Academy"))
        self.assertTrue(api.title_matches_name("ADSE ACADEMY - Inicio", "Adse Academy"))
        self.assertFalse(api.title_matches_name("Otro Box", "Adse Academy"))
        self.assertFalse(api.title_matches_name("", "Adse Academy"))

    def test_extract_idu_context_wins_over_other_tokens(self):
        idu = "0123456789abcdef" * 2
        html = f"<script>var idu = '{idu}'; var x = '{'f' * 32}';</script>"
        self.assertEqual(api.extract_idu(html), idu)

    def test_extract_idu_unique_and_repeated(self):
        idu = "a" * 32
        self.assertEqual(api.extract_idu(f"<body>{idu}</body>"), idu)
        self.assertEqual(
            api.extract_idu(f"<body>{idu} {idu} {'b' * 32}</body>"), idu)
        with self.assertRaises(errors.UnexpectedResponse):
            api.extract_idu(f"<body>{idu} {'b' * 32}</body>")
        with self.assertRaises(errors.UnexpectedResponse):
            api.extract_idu("<body>none</body>")

    def test_parse_box_choices(self):
        html = (
            '<a href="https://adseacademy.wodbuster.com/athlete/reservas.aspx">'
            "Adse Academy</a>"
            '<a href="/account/login.aspx">Salir</a>'
            '<a href="https://otrobox.wodbuster.com/">Otro Box</a>'
            '<a href="https://evil.example.com/">Evil</a>')
        choices = api.parse_box_choices(
            html, "https://wodbuster.com/account/roadtobox.aspx")
        self.assertEqual(choices, [
            ("adseacademy.wodbuster.com", "Adse Academy"),
            ("otrobox.wodbuster.com", "Otro Box"),
        ])

    def test_login_rejected_classification(self):
        rejected = api._parse_page(
            '<form method="post"><input type="password" name="p"></form>'
            "<p>Te quedan 3 intentos</p>")
        self.assertTrue(api.login_rejected(
            rejected, "https://wodbuster.com/account/login.aspx"))
        phrase = api._parse_page("<p>La contraseña incorrecta</p>")
        self.assertTrue(api.login_rejected(
            phrase, "https://wodbuster.com/account/roadtobox.aspx"))
        remember = api._parse_page(
            '<form method="post"><input type="radio" name="d" value="CtlSeguro">'
            "</form><p>Confiar en este dispositivo</p>")
        self.assertFalse(api.login_rejected(
            remember, "https://wodbuster.com/account/confiar.aspx"))

    def test_login_rejected_needs_positive_evidence(self):
        # A stray password field is not a rejection.
        stray = api._parse_page(
            '<form method="post"><input type="password" name="p"></form>')
        self.assertFalse(api.login_rejected(
            stray, "https://wodbuster.com/account/login.aspx"))
        self.assertFalse(api.login_rejected(
            stray, "https://wodbuster.com/account/confiar.aspx"))
        # The exact login form again from login.aspx is a rejection.
        form = api._parse_page(
            '<form method="post">'
            f'<input type="text" name="{api.EMAIL_FIELD}">'
            f'<input type="password" name="{api.PASSWORD_FIELD}">'
            "</form>")
        self.assertTrue(api.login_rejected(
            form, "https://wodbuster.com/account/login.aspx"))
        self.assertFalse(api.login_rejected(
            form, "https://wodbuster.com/account/roadtobox.aspx"))

    def test_email_normalised_like_the_app(self):
        self.assertEqual(
            api.normalise_email("  IvanJBailon@Gmail.com "),
            "ivanjbailon@gmail.com")

    def test_form_defaults_sent_like_a_browser(self):
        parsed = api._parse_page(
            '<form method="post" action="/account/login.aspx">'
            '<input type="hidden" name="__VIEWSTATE" value="v">'
            '<input type="checkbox" name="remember" value="1" checked>'
            '<input type="checkbox" name="news" value="1">'
            '<input type="radio" name="lang" value="es" checked>'
            '<input type="radio" name="lang" value="en">'
            '<select name="box"><option value="a">A</option>'
            '<option value="b" selected>B</option></select>'
            '<input type="text" name="prefill" value="x">'
            "</form>")
        body = api.build_form_body(parsed.forms[0], {"extra": "y"})
        for pair in ("__VIEWSTATE=v", "remember=1", "lang=es",
                     "box=b", "prefill=x", "extra=y"):
            self.assertIn(pair, body)
        self.assertNotIn("news=", body)

    def test_form_body_is_urlencoded(self):
        form = {"hidden": {"__VIEWSTATE": "a+b/c=", "__EVENTVALIDATION": "x y"}}
        body = api.build_form_body(form, {api.EMAIL_FIELD: "a@b.es"})
        self.assertIn("__VIEWSTATE=a%2Bb%2Fc%3D", body)
        self.assertIn("__EVENTVALIDATION=x+y", body)
        self.assertNotIn("multipart", body)


class AgendaDatesTest(unittest.TestCase):
    def test_week_monday_to_sunday(self):
        dates = auto.week_dates(date(2026, 12, 30))
        self.assertEqual(dates[0], MONDAY)
        self.assertEqual(dates[-1], date(2027, 1, 3))

    def test_sunday_afternoon_polls_next_week(self):
        sunday_morning = datetime(2027, 1, 3, 10, 0, tzinfo=timezone.utc)
        sunday_afternoon = datetime(2027, 1, 3, 17, 0, tzinfo=timezone.utc)
        self.assertEqual(len(auto.agenda_dates(sunday_morning)), 7)
        dates = auto.agenda_dates(sunday_afternoon)
        self.assertEqual(len(dates), 14)
        self.assertEqual(dates[-1], date(2027, 1, 10))
        self.assertEqual(auto.poll_minutes(sunday_afternoon, 30), 5)
        self.assertEqual(auto.poll_minutes(sunday_morning, 30), 30)


class AutoBookTest(unittest.TestCase):
    def setUp(self):
        self.rule = auto.AutoRule(enabled=True, at=time(14, 15),
                                  weekdays=(0, 1, 2, 3, 4), waitlist=True)
        self.now = datetime(2026, 12, 27, 17, 0, tzinfo=timezone.utc)  # Sunday

    def agendas(self, **kwargs):
        return {MONDAY + timedelta(days=i): agenda(
            MONDAY + timedelta(days=i), class_id=10 + i, **kwargs)
            for i in range(7)}

    def test_books_weekdays_only(self):
        actions = auto.decide(self.agendas(), self.rule, set(), self.now)
        self.assertEqual([a.action for a in actions], ["book"] * 5)
        self.assertEqual([a.gym_class.day.weekday() for a in actions],
                         [0, 1, 2, 3, 4])

    def test_activity_changes_by_day_time_rule_still_books(self):
        agendas = {}
        for i, activity in enumerate(
                ["TORSO", "PIERNA", "EMPUJES", "TRACCIONES", "FULLBODY"]):
            day = MONDAY + timedelta(days=i)
            agendas[day] = agenda(day, activity=activity, class_id=20 + i)
        actions = auto.decide(agendas, self.rule, set(), self.now)
        self.assertEqual(len(actions), 5)

    def test_full_class_joins_waitlist(self):
        actions = auto.decide(
            self.agendas(state="Avisable", attendees=18),
            self.rule, set(), self.now)
        self.assertEqual([a.action for a in actions], ["waitlist_join"] * 5)

    def test_manual_cancellation_never_rebooked(self):
        cancelled = {auto.cancelled_key(
            agenda(MONDAY, class_id=999).classes[0])}
        actions = auto.decide(self.agendas(), self.rule, cancelled, self.now)
        self.assertEqual(len(actions), 4)
        self.assertNotIn(MONDAY, [a.gym_class.day for a in actions])

    def test_already_booked_and_past_skipped(self):
        self.assertEqual(auto.decide(
            self.agendas(state="Borrable"), self.rule, set(), self.now), [])
        later = datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)
        self.assertEqual(auto.decide(self.agendas(), self.rule, set(), later), [])

    def test_disabled_rule_does_nothing(self):
        rule = auto.AutoRule(enabled=False)
        self.assertEqual(auto.decide(self.agendas(), rule, set(), self.now), [])

    def test_not_booked_warning_targets(self):
        monday_morning = datetime(2026, 12, 28, 9, 0, tzinfo=timezone.utc)
        targets = auto.not_booked_targets(
            self.agendas(state="Avisable", attendees=18),
            self.rule, set(), monday_morning)
        self.assertEqual([c.day for c in targets],
                         [MONDAY, MONDAY + timedelta(days=1)])
        cancelled = {auto.cancelled_key(
            agenda(MONDAY, class_id=999).classes[0])}
        targets = auto.not_booked_targets(
            self.agendas(state="Avisable", attendees=18),
            self.rule, cancelled, monday_morning)
        self.assertEqual([c.day for c in targets], [MONDAY + timedelta(days=1)])

    def test_rule_from_options(self):
        rule = auto.AutoRule.from_options({
            "auto_enabled": True, "auto_time": "14:15:00",
            "auto_weekdays": ["mon", "wed"], "auto_waitlist": False})
        self.assertTrue(rule.enabled)
        self.assertEqual(rule.at, time(14, 15))
        self.assertEqual(rule.weekdays, (0, 2))
        self.assertFalse(rule.waitlist)


class FreshInstanceTest(unittest.TestCase):
    """Regression: coordinator first refresh on a fresh Api instance.

    Params used to be built before login, putting idu=None in the
    query; aiohttp raised "Invalid variable type ... got None" and
    the entry stayed in setup retry with no entities (beta.3).
    """

    def _fresh_api(self):
        client = api.WodBusterApi(None, "user@example.com", "secret",
                                 "mybox.wodbuster.com")
        self.assertIsNone(client._auth)
        self.assertIsNone(client._idu)
        captured = {}

        async def fake_login():
            client._auth = "cookie"
            client._idu = "a" * 32
            return client.box

        async def fake_get_json(path, params, **kwargs):
            captured["path"] = path
            captured["params"] = params
            return class_body(MONDAY)

        client.async_login = fake_login
        client._get_json = fake_get_json
        return client, captured

    def test_load_day_logs_in_before_building_params(self):
        client, captured = self._fresh_api()
        day = asyncio.run(client.async_load_day(MONDAY))
        self.assertEqual(day.classes[0].activity, "TORSO")
        self.assertEqual(captured["params"]["idu"], "a" * 32)
        self.assertNotIn(None, captured["params"].values())

    def test_send_logs_in_before_building_params(self):
        client, captured = self._fresh_api()

        async def fake_get_json(path, params, **kwargs):
            captured["params"] = params
            return {"Res": {"EsCorrecto": True}}

        client._get_json = fake_get_json
        gym_class = agenda(MONDAY).classes[0]
        reply = asyncio.run(client.async_send("book", gym_class))
        self.assertTrue(reply["correct"])
        self.assertEqual(captured["params"]["idu"], "a" * 32)
        self.assertNotIn(None, captured["params"].values())


class SavedSessionTest(unittest.TestCase):
    """Restarting HA must reuse the session, not sign in again.

    A fresh password login makes WodBuster email the member
    "Nuevo inicio de sesión en tu cuenta" on every HA restart.
    """

    def _api(self):
        return api.WodBusterApi(None, "user@example.com", "secret",
                                "mybox.wodbuster.com")

    def test_restored_session_skips_login(self):
        client = self._api()
        saved = {"auth": "cookie-value", "idu": "a" * 32,
                 "box": "mybox.wodbuster.com"}
        self.assertTrue(client.restore_session(saved))

        async def fail_login():
            raise AssertionError("login must not run with a saved session")

        client.async_login = fail_login
        asyncio.run(client._ensure_session())
        self.assertEqual(client.export_session(), saved)
        self.assertNotIn("secret", str(client.export_session()))

    def test_malformed_saved_session_is_ignored(self):
        for saved in (None, {}, {"auth": "", "idu": "a" * 32},
                      {"auth": "x", "idu": "not-hex"},
                      {"auth": "x", "idu": "a" * 32,
                       "box": "other.wodbuster.com"}):
            client = self._api()
            self.assertFalse(client.restore_session(saved), saved)
            self.assertIsNone(client.export_session())

    def test_login_saves_session_via_callback(self):
        client = self._api()
        saved = []

        async def record(session):
            saved.append(session)

        client.restore_session(None, record)
        client._auth = "fresh-cookie"
        client._idu = "b" * 32
        asyncio.run(client._notify_session_changed())
        self.assertEqual(saved, [{"auth": "fresh-cookie", "idu": "b" * 32,
                                  "box": "mybox.wodbuster.com"}])


class PastClassTest(unittest.TestCase):
    def _class(self, day, at=time(14, 15), state="Inscribible"):
        return models.GymClass(id="7", day=day, start=at, activity="TORSO",
                               capacity=18, state=state)

    def test_past_day_and_earlier_today_are_past(self):
        now = datetime(2026, 12, 29, 15, 0)
        self.assertTrue(self._class(date(2026, 12, 28)).is_past(now))
        self.assertTrue(self._class(date(2026, 12, 29)).is_past(now))
        self.assertTrue(self._class(date(2026, 12, 29), time(15, 0)).is_past(now))

    def test_future_class_is_not_past(self):
        now = datetime(2026, 12, 29, 15, 0)
        self.assertFalse(self._class(date(2026, 12, 29), time(17, 30)).is_past(now))
        self.assertFalse(self._class(date(2026, 12, 30)).is_past(now))

    def test_finished_state_is_past(self):
        now = datetime(2026, 12, 29, 9, 0)
        finished = self._class(date(2026, 12, 29), state="Finalizada")
        self.assertTrue(finished.is_past(now))

    def test_card_past_slots_have_no_plus_or_action(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(encoding="utf-8")
        self.assertIn("slot empty", card)
        self.assertIn("class.past", card)
        self.assertIn("if (this._isPast(gymClass)) return;", card)

    def test_service_rejects_past_classes(self):
        init = (PKG / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("gym_class.is_past(now)", init)
        self.assertIn("ya ha empezado o terminado", init)


class CardDefaultDayTest(unittest.TestCase):
    def _default(self, days, today):
        card = (PKG / "www" / "wodbuster-card.js").read_text(encoding="utf-8")
        start = card.index("function wbDefaultDate")
        end = card.index("\n}\n", start) + 3
        script = card[start:end] + f"""
const days = {json.dumps(days)}.map(([date, published, n]) =>
  ({{ date, published, classes: Array(n).fill({{}}) }}));
console.log(wbDefaultDate(days, {json.dumps(today)}));
"""
        node = shutil.which("node")
        if not node:
            self.skipTest("node not available")
        out = subprocess.run([node, "-e", script], capture_output=True,
                             text=True, check=True)
        return out.stdout.strip()

    def test_opens_on_today_not_monday(self):
        week = [("2026-12-28", True, 17), ("2026-12-29", True, 18),
                ("2026-12-30", True, 18), ("2027-01-03", True, 0)]
        self.assertEqual(self._default(week, "2026-12-30"), "2026-12-30")

    def test_sunday_stays_opening_day_with_next_week_visible(self):
        days = [("2027-01-03", True, 0), ("2027-01-04", True, 18),
                ("2027-01-05", True, 18)]
        self.assertEqual(self._default(days, "2027-01-03"), "2027-01-03")

    def test_next_week_only_opens_first_day_with_classes(self):
        days = [("2027-01-04", True, 0), ("2027-01-05", True, 18),
                ("2027-01-06", True, 18)]
        self.assertEqual(self._default(days, "2027-01-03"), "2027-01-05")

    def test_hand_picked_day_survives_refresh(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(encoding="utf-8")
        self.assertIn("this._userSelectedDate = el.dataset.date;", card)
        self.assertIn(
            "this._selectedDate = this._userSelectedDate || wbDefaultDate(days, todayIso);",
            card)


class PlanFieldsTest(unittest.TestCase):
    def _body(self, **extra):
        epoch = date(1970, 1, 1)
        ticks = lambda d: (d - epoch).days * 86400  # noqa: E731
        body = {"Desde": ticks(MONDAY), "Hasta": ticks(MONDAY + timedelta(days=30)),
                "Bonos": 0, "BonosFechaFin": ticks(date(2027, 1, 31)),
                "DiasCortesia": 3, "Domiciliado": True,
                "Reservas": [], "Espera": []}
        body.update(extra)
        return body

    def test_known_body_has_no_plan_name_or_payment(self):
        info = api.parse_services(self._body())
        self.assertIsNone(info.plan_name)
        self.assertIsNone(info.next_payment)
        self.assertEqual(info.courtesy_days, 3)
        self.assertTrue(info.direct_debit)
        self.assertEqual(info.credits, 0)

    def test_plan_fields_read_when_present(self):
        epoch = date(1970, 1, 1)
        ticks = (date(2027, 2, 1) - epoch).days * 86400
        info = api.parse_services(self._body(
            NombreTarifa="Ilimitado", FechaProximoPago=ticks))
        self.assertEqual(info.plan_name, "Ilimitado")
        self.assertEqual(info.next_payment, date(2027, 2, 1))


class FakeApi:
    def __init__(self, replies):
        self.replies = replies
        self.calls = []

    async def async_send(self, action, gym_class, *, confirm=False):
        self.calls.append((action, gym_class.id, confirm))
        reply = self.replies[(action, gym_class.id)]
        if isinstance(reply, Exception):
            raise reply
        return reply


def _cls(class_id, at, state="Inscribible", capacity=18, attendees=2):
    hour, minute = (int(x) for x in at.split(":"))
    return models.GymClass(
        id=str(class_id), day=MONDAY, start=time(hour, minute),
        activity="TORSO", capacity=capacity,
        attendees=tuple(models.Attendee(str(i), f"P{i}")
                        for i in range(attendees)),
        state=state)


class MoveBookingTest(unittest.TestCase):
    def _run(self, api_fake, target, others):
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=tuple([target, *others]))}
        return asyncio.run(move.book_replacing_same_day(
            api_fake, agendas, target, confirm_cancel=True))

    def test_cancels_old_before_booking_new(self):
        # WodBuster rejects a second same-day booking (real
        # failure 2026-12-29), so the order is cancel-then-book.
        target = _cls(9, "17:30")
        old = _cls(7, "14:15", state="Borrable")
        fake = FakeApi({("book", "9"): {"correct": True},
                        ("cancel", "7"): {"correct": True}})
        result = self._run(fake, target, [old])
        self.assertEqual([c[0] for c in fake.calls], ["cancel", "book"])
        self.assertEqual(result["moved_from"][0]["time"], "14:15")
        self.assertEqual(result["booked"]["time"], "17:30")

    def test_full_target_keeps_existing_booking(self):
        target = _cls(9, "17:30", state="Avisable", attendees=18)
        old = _cls(7, "14:15", state="Borrable")
        fake = FakeApi({})
        with self.assertRaises(move.MoveBlocked):
            self._run(fake, target, [old])
        self.assertEqual(fake.calls, [])

    def test_rejected_new_booking_restores_old(self):
        target = _cls(9, "17:30")
        old = _cls(7, "14:15", state="Borrable")
        fake = FakeApi({("cancel", "7"): {"correct": True},
                        ("book", "9"): {"correct": False},
                        ("book", "7"): {"correct": True}})
        with self.assertRaises(move.MoveBlocked) as ctx:
            self._run(fake, target, [old])
        # Cancel old, book new fails, old re-booked at once.
        self.assertEqual([c[0] for c in fake.calls],
                         ["cancel", "book", "book"])
        self.assertEqual(fake.calls[2][1], "7")
        self.assertIn("was restored", str(ctx.exception))

    def test_failed_cancel_keeps_old_and_books_nothing(self):
        target = _cls(9, "17:30")
        old = _cls(7, "14:15", state="Borrable")
        fake = FakeApi({("cancel", "7"): {"correct": False,
                                          "needs_confirm": True}})
        with self.assertRaises(move.MoveBlocked):
            self._run(fake, target, [old])
        self.assertEqual([c[0] for c in fake.calls], ["cancel"])

    def test_rejection_reason_reaches_the_card(self):
        target = _cls(9, "17:30")
        old = _cls(7, "14:15", state="Borrable")
        fake = FakeApi({("cancel", "7"): {"correct": True},
                        ("book", "7"): {"correct": True},
                        ("book", "9"): {
            "correct": False, "reason": "Ya tienes una reserva ese día"}})
        with self.assertRaises(move.MoveBlocked) as ctx:
            self._run(fake, target, [old])
        self.assertIn("Ya tienes una reserva ese día", str(ctx.exception))

    def test_move_without_confirm_touches_nothing(self):
        target = _cls(9, "17:30")
        old = _cls(7, "14:15", state="Borrable")
        fake = FakeApi({})
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=(target, old))}
        with self.assertRaises(move.MoveBlocked) as ctx:
            asyncio.run(move.book_replacing_same_day(
                fake, agendas, target, confirm_cancel=False))
        self.assertIn("confirmation_required", str(ctx.exception))
        self.assertEqual(fake.calls, [])

    def test_already_booked_target_is_a_no_op(self):
        target = _cls(9, "17:30", state="Borrable")
        fake = FakeApi({})
        result = self._run(fake, target, [])
        self.assertTrue(result["already_booked"])
        self.assertEqual(fake.calls, [])

    def test_unverified_booking_restores_old(self):
        # Book reply says correct, but the reloaded agenda does not
        # show the new booking: re-book the previous one.
        target = _cls(9, "17:30")
        old = _cls(7, "14:15", state="Borrable")
        fake = FakeApi({("book", "9"): {"correct": True},
                        ("book", "7"): {"correct": True},
                        ("cancel", "7"): {"correct": True}})
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=(target, old))}

        gone_old = _cls(7, "14:15", state="Inscribible")
        reloads = []

        async def reload_day(day):
            reloads.append(day)
            if len(reloads) == 1:
                return models.DayAgenda(day=day, classes=(target, old))
            return models.DayAgenda(
                day=day, classes=(target, gone_old))

        with self.assertRaises(move.MoveBlocked):
            asyncio.run(move.book_replacing_same_day(
                fake, agendas, target, confirm_cancel=True,
                reload_day=reload_day))
        self.assertEqual([c[0] for c in fake.calls],
                         ["cancel", "book", "book"])

    def test_verified_booking_then_cancel_with_fresh_state(self):
        target = _cls(9, "17:30")
        old = _cls(7, "14:15", state="Borrable")
        booked_target = _cls(9, "17:30", state="Borrable")
        fake = FakeApi({("book", "9"): {"correct": True},
                        ("cancel", "7"): {"correct": True}})
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=(target, old))}
        reloads = []

        async def reload_day(day):
            reloads.append(day)
            if len(reloads) == 1:
                # Fresh check: free spots, old booking still there.
                return models.DayAgenda(day=day, classes=(target, old))
            return models.DayAgenda(day=day, classes=(booked_target, old))

        result = asyncio.run(move.book_replacing_same_day(
            fake, agendas, target, confirm_cancel=True,
            reload_day=reload_day))
        self.assertEqual(result["moved_from"][0]["time"], "14:15")
        self.assertEqual([c[0] for c in fake.calls], ["cancel", "book"])

    def test_cancel_retry_after_reload_shows_it_gone(self):
        # First cancel reply is a rejection, but the reload shows
        # the old booking already gone: that is a completed move,
        # not a partial failure, and no second cancel is sent.
        target = _cls(9, "17:30")
        old = _cls(7, "14:15", state="Borrable")
        booked_target = _cls(9, "17:30", state="Borrable")
        gone_old = _cls(7, "14:15", state="Inscribible")
        fake = FakeApi({("book", "9"): {"correct": True},
                        ("cancel", "7"): {"correct": False}})
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=(target, old))}
        reloads = []

        async def reload_day(day):
            reloads.append(day)
            if len(reloads) == 1:
                return models.DayAgenda(day=day, classes=(target, old))
            if len(reloads) == 2:
                return models.DayAgenda(
                    day=day, classes=(target, gone_old))
            return models.DayAgenda(
                day=day, classes=(booked_target, gone_old))

        result = asyncio.run(move.book_replacing_same_day(
            fake, agendas, target, confirm_cancel=True,
            reload_day=reload_day))
        self.assertEqual(result["moved_from"][0]["time"], "14:15")
        self.assertEqual(
            [c[0] for c in fake.calls], ["cancel", "book"])


class CardHourTabsTest(unittest.TestCase):
    def _default_time(self, classes, is_today, now, auto_time):
        card = (PKG / "www" / "wodbuster-card.js").read_text(encoding="utf-8")
        start = card.index("function wbDefaultTime")
        end = card.index("\n}\n", start) + 3
        script = card[start:end] + f"""
console.log(wbDefaultTime({json.dumps(classes)}, {json.dumps(is_today)},
  {json.dumps(now)}, {json.dumps(auto_time)}));
"""
        node = shutil.which("node")
        if not node:
            self.skipTest("node not available")
        out = subprocess.run([node, "-e", script], capture_output=True,
                             text=True, check=True)
        return out.stdout.strip()

    CLASSES = [
        {"time": "07:00", "state": "Inscribible", "booked_by_me": False},
        {"time": "14:15", "state": "Inscribible", "booked_by_me": False},
        {"time": "17:30", "state": "Borrable", "booked_by_me": True},
    ]

    def test_booked_hour_wins(self):
        self.assertEqual(
            self._default_time(self.CLASSES, True, "09:00", "14:15"),
            "17:30")

    def test_today_next_class_when_not_booked(self):
        classes = [dict(c, booked_by_me=False) for c in self.CLASSES]
        self.assertEqual(
            self._default_time(classes, True, "09:00", "14:15"), "14:15")
        self.assertEqual(
            self._default_time(classes, True, "15:00", "14:15"), "17:30")

    def test_future_day_uses_auto_hour(self):
        classes = [dict(c, booked_by_me=False) for c in self.CLASSES]
        self.assertEqual(
            self._default_time(classes, False, "09:00", "14:15"), "14:15")

    def test_card_shows_one_hour_plan_and_gym_header(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(encoding="utf-8")
        self.assertIn('class="days hours"', card)
        self.assertIn("c.time === selectedTime", card)
        self.assertIn("this._userSelectedTime[this._selectedDate]", card)
        self.assertIn("wodbuster_plan", card)
        self.assertIn("gymName", card)
        self.assertIn('this._config.title !== "WodBuster"', card)
        self.assertIn("moveConfirm", card)
        self.assertIn("waitlistKeep", card)

    def test_hour_tabs_do_not_reset_the_picked_day(self):
        # Hour buttons also carry the .day class; the day handler
        # must skip them or tapping an hour after picking another
        # day would jump back to today.
        card = (PKG / "www" / "wodbuster-card.js").read_text(encoding="utf-8")
        self.assertIn('querySelectorAll(".day:not(.hour)")', card)

    def test_tabs_wrap_instead_of_scrolling_sideways(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(encoding="utf-8")
        self.assertIn("flex-wrap: wrap", card)
        self.assertNotIn("overflow-x", card)

    def test_attendee_photo_opens_lightbox_with_name(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(encoding="utf-8")
        # Tapping an attendee (not a free slot) opens the viewer.
        self.assertIn('data-action="attendee"', card)
        self.assertIn("data-attendee-index", card)
        self.assertIn('action === "attendee"', card)
        self.assertIn("this._lightbox = { people, index }", card)
        # Enlarged photo with the name under it, dialog semantics.
        self.assertIn('class="lightbox"', card)
        self.assertIn('role="dialog"', card)
        self.assertIn("lightbox-name", card)
        # Closes on backdrop/X and with Escape; free slots still book.
        self.assertIn('data-action="lightbox-close"', card)
        self.assertIn('ev.key === "Escape"', card)
        self.assertIn('data-action="slot"', card)
        # Close/view labels in both card languages.
        self.assertIn('close: "Close"', card)
        self.assertIn('close: "Cerrar"', card)

    def test_lightbox_arrows_cycle_attendees(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(encoding="utf-8")
        self.assertIn('data-action="lightbox-prev"', card)
        self.assertIn('data-action="lightbox-next"', card)
        self.assertIn('ev.key === "ArrowLeft"', card)
        self.assertIn('ev.key === "ArrowRight"', card)
        # Wraps at both ends; counter under the name.
        self.assertIn("% box.people.length", card)
        self.assertIn("lightbox-count", card)
        # Arrow taps must not bubble into the backdrop close.
        self.assertIn("ev.stopPropagation()", card)
        self.assertIn('prevPhoto: "Previous photo"', card)
        self.assertIn('prevPhoto: "Foto anterior"', card)
        self.assertIn('nextPhoto: "Next photo"', card)
        self.assertIn('nextPhoto: "Foto siguiente"', card)

    def test_places_left_of_class_time(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(encoding="utf-8")
        self.assertIn('class="places"', card)
        self.assertIn('places: "{booked}/{capacity} spots"', card)
        self.assertIn('places: "{booked}/{capacity} plazas"', card)
        # Places sit left of the time in the class head, which also
        # renders for past/finished classes.
        head = card[card.index('class="head"'):card.index('class="grid"')]
        self.assertLess(head.index('class="places"'), head.index('class="time"'))


class RepoFilesTest(unittest.TestCase):
    def test_manifest_and_hacs(self):
        manifest = json.loads((PKG / "manifest.json").read_text())
        hacs = json.loads((ROOT / "hacs.json").read_text())
        self.assertEqual(manifest["domain"], "wodbuster")
        self.assertTrue(manifest["config_flow"])
        self.assertTrue(hacs["zip_release"])
        self.assertEqual(hacs["filename"], "wodbuster.zip")

    def test_card_registered_and_editor(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(encoding="utf-8")
        self.assertIn('customElements.define("wodbuster-card"', card)
        self.assertIn('customElements.define("wodbuster-card-editor"', card)
        self.assertIn("Avísame", card)
        self.assertIn("wodbuster_auto_switch", card)
        self.assertIn("auto-toggle", card)
        self.assertIn("switch", const.PLATFORMS)


if __name__ == "__main__":
    unittest.main()


class ChangeableStateTest(unittest.TestCase):
    """Real state seen 2026-12-29: booked at 11:15, the 14:15 class
    with free spots came back "Cambiable" and the card offered no
    button. It is a move target, not a dead end."""

    def test_model_flags_changeable(self):
        target = _cls(9, "14:15", state="Cambiable", attendees=5)
        self.assertTrue(target.is_changeable)
        self.assertTrue(target.can_book_manually)
        self.assertFalse(target.is_booked)
        self.assertIn("Cambiable", const.KNOWN_STATES)

    def test_move_into_changeable_cancels_first_then_books(self):
        target = _cls(9, "14:15", state="Cambiable", attendees=5)
        old = _cls(7, "11:15", state="Borrable")
        fake = FakeApi({("book", "9"): {"correct": True},
                        ("cancel", "7"): {"correct": True}})
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=(target, old))}
        result = asyncio.run(move.book_replacing_same_day(
            fake, agendas, target, confirm_cancel=True))
        self.assertEqual([c[0] for c in fake.calls], ["cancel", "book"])
        self.assertEqual(result["moved_from"][0]["time"], "11:15")
        self.assertEqual(result["booked"]["time"], "14:15")

    def test_changeable_without_previous_booking_books_plain(self):
        target = _cls(9, "14:15", state="Cambiable", attendees=5)
        fake = FakeApi({("book", "9"): {"correct": True}})
        agendas = {MONDAY: models.DayAgenda(day=MONDAY, classes=(target,))}
        result = asyncio.run(move.book_replacing_same_day(
            fake, agendas, target, confirm_cancel=False))
        self.assertEqual([c[0] for c in fake.calls], ["book"])
        self.assertEqual(result["moved_from"], [])

    def test_card_offers_move_for_changeable(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(encoding="utf-8")
        self.assertIn('moveTo: "Cambiar a esta hora"', card)
        self.assertIn('moveTo: "Move to this time"', card)
        self.assertIn(
            'c.state === "Inscribible" || c.state === "Cambiable"', card)
        self.assertIn("other ? t.moveTo : t.book", card)
        # Unknown states explain themselves instead of silence.
        self.assertIn("t.unknownState.replace", card)

    def test_auto_never_moves_manual_booking_via_changeable(self):
        rule = auto.AutoRule(enabled=True, at=time(14, 15),
                             weekdays=(0, 1, 2, 3, 4), waitlist=True)
        now = datetime(2026, 12, 27, 17, 0, tzinfo=timezone.utc)
        agendas = {}
        for i in range(7):
            day = MONDAY + timedelta(days=i)
            target = models.GymClass(
                id=str(10 + i), day=day, start=time(14, 15),
                activity="FULLBODY", capacity=18,
                attendees=tuple(models.Attendee(str(j), f"P{j}")
                                for j in range(5)),
                state="Cambiable")
            manual = models.GymClass(
                id=str(50 + i), day=day, start=time(11, 15),
                activity="PIERNA", capacity=20, state="Borrable")
            agendas[day] = models.DayAgenda(
                day=day, classes=(manual, target))
        self.assertEqual(auto.decide(agendas, rule, set(), now), [])
        # And no "not booked" warning for a Cambiable target either.
        monday_morning = datetime(2026, 12, 28, 9, 0, tzinfo=timezone.utc)
        self.assertEqual(
            auto.not_booked_targets(agendas, rule, set(), monday_morning),
            [])

    def test_auto_skips_day_already_booked_at_another_hour(self):
        rule = auto.AutoRule(enabled=True, at=time(14, 15),
                             weekdays=(0,), waitlist=True)
        now = datetime(2026, 12, 27, 17, 0, tzinfo=timezone.utc)
        target = models.GymClass(
            id="10", day=MONDAY, start=time(14, 15), activity="FULLBODY",
            capacity=18, state="Inscribible")
        manual = models.GymClass(
            id="50", day=MONDAY, start=time(11, 15), activity="PIERNA",
            capacity=20, state="Borrable")
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=(manual, target))}
        self.assertEqual(auto.decide(agendas, rule, set(), now), [])

    def test_card_all_other_classes_are_move_when_booked_that_day(self):
        # Iván, 2026-12-29: "Si ya estoy apuntado a una, el resto
        # son todo cambiables a esta hora" — Inscribible or
        # Cambiable alike, the button is "Cambiar a esta hora"
        # whenever another booking exists that day, and plain
        # "Apuntarme" only with no booking that day.
        card = (PKG / "www" / "wodbuster-card.js").read_text(encoding="utf-8")
        self.assertIn(
            'else if (c.state === "Inscribible" || c.state === "Cambiable")',
            card)
        self.assertIn("const other = this._sameDayBooking(c);", card)
        self.assertIn("other ? t.moveTo : t.book", card)


class RotatingIdTest(unittest.TestCase):
    """Real failure 2026-12-29: the class Id is an opaque token
    that rotates on every agenda load. The card sent the token it
    had, the service refreshed first and then could not find the
    class, showing the raw token. Stable identity (date + time +
    activity) must locate it after any refresh."""

    def _class(self, class_id, at, activity, state="Inscribible"):
        hour, minute = (int(x) for x in at.split(":"))
        return models.GymClass(
            id=str(class_id), day=MONDAY, start=time(hour, minute),
            activity=activity, capacity=18, state=state)

    def test_find_class_falls_back_to_time_and_activity(self):
        fresh = self._class("r1_newtoken", "14:15", "FULLBODY",
                            state="Cambiable")
        other = self._class("r1_other", "14:15", "PIERNA")
        found = models.find_class(
            (fresh, other), "r1_oldtoken", "14:15", "FULLBODY")
        self.assertIs(found, fresh)
        # Ambiguous time without activity never guesses.
        self.assertIsNone(models.find_class(
            (fresh, other), "r1_oldtoken", "14:15"))
        # A single class at that time still matches.
        self.assertIs(models.find_class(
            (fresh,), "r1_oldtoken", "14:15"), fresh)
        # Unknown class stays unknown.
        self.assertIsNone(models.find_class(
            (fresh,), "r1_oldtoken", "16:30", "FULLBODY"))

    def test_move_cambiable_with_rotated_ids_on_reload(self):
        target = self._class("r1_old_target", "14:15", "FULLBODY",
                             state="Cambiable")
        old = self._class("r1_old_booking", "11:15", "PIERNA",
                          state="Borrable")
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=(old, target))}
        # Every reload carries brand new tokens.
        fresh_target = self._class("r1_new_target", "14:15",
                                   "FULLBODY", state="Cambiable")
        landed = self._class("r1_newer_target", "14:15", "FULLBODY",
                             state="Borrable")
        still_old = self._class("r1_new_booking", "11:15", "PIERNA",
                                state="Borrable")
        reloads = []

        async def reload_day(day):
            reloads.append(day)
            if len(reloads) == 1:
                return models.DayAgenda(
                    day=day, classes=(still_old, fresh_target))
            return models.DayAgenda(day=day, classes=(still_old, landed))

        fake = FakeApi({("book", "r1_new_target"): {"correct": True},
                        ("cancel", "r1_new_booking"): {"correct": True}})
        result = asyncio.run(move.book_replacing_same_day(
            fake, agendas, target, confirm_cancel=True,
            reload_day=reload_day))
        self.assertEqual([c[0] for c in fake.calls], ["cancel", "book"])
        # Both writes used fresh tokens from the reload.
        self.assertEqual(fake.calls[0][1], "r1_new_booking")
        self.assertEqual(fake.calls[1][1], "r1_new_target")
        self.assertEqual(result["moved_from"][0]["time"], "11:15")
        self.assertNotIn("class_id", result["booked"])

    def test_manual_cancellation_survives_id_rotation(self):
        rule = auto.AutoRule(enabled=True, at=time(14, 15),
                             weekdays=(0,), waitlist=True)
        now = datetime(2026, 12, 27, 17, 0, tzinfo=timezone.utc)
        cancelled_class = self._class("r1_before", "14:15", "TORSO",
                                      state="Borrable")
        fresh = self._class("r1_after", "14:15", "TORSO")
        agendas = {MONDAY: models.DayAgenda(day=MONDAY, classes=(fresh,))}
        cancelled = {auto.cancelled_key(cancelled_class)}
        self.assertEqual(auto.decide(agendas, rule, cancelled, now), [])

    def test_card_sends_stable_identity_and_errors_hide_token(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(
            encoding="utf-8")
        self.assertIn("time: gymClass.time", card)
        self.assertIn("activity: gymClass.activity", card)
        init = (PKG / "__init__.py").read_text(encoding="utf-8")
        self.assertNotIn("not found on {day", init)
        self.assertIn("No se encontró la clase de las", init)
        self.assertIn("was not ", init)


class ServiceResponseTest(unittest.TestCase):
    """Beta.7: services always answer with a dict, in HA's language.

    Real failure 2026-12-29: the move to 14:15 landed, but the card
    showed HA's "expected a dictionary, but got NoneType" because
    the service wrappers awaited the action and returned None.
    """

    def test_every_wrapper_returns_the_action_dict(self):
        init = (PKG / "__init__.py").read_text(encoding="utf-8")
        for action in ("book", "cancel", "waitlist_join",
                       "waitlist_leave"):
            self.assertIn(f'return await _action(call, "{action}")',
                          init)
        self.assertNotIn("await _action(call,", init.replace(
            "return await _action(call,", ""))
        # refresh answers a dict too, and every service declares
        # optional response support.
        self.assertIn('return {"refreshed": True,', init)
        self.assertGreaterEqual(
            init.count("supports_response=SupportsResponse.OPTIONAL"),
            3)
        # No action path falls through to None.
        services = init[init.index("def _register_services"):]
        self.assertNotIn("return None", services)

    def test_move_success_and_already_booked_are_dicts(self):
        target = _cls(9, "14:15")
        old = _cls(7, "11:15", state="Borrable")
        fake = FakeApi({("book", "9"): {"correct": True},
                        ("cancel", "7"): {"correct": True}})
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=(target, old))}
        result = asyncio.run(move.book_replacing_same_day(
            fake, agendas, target, confirm_cancel=True, spanish=True))
        self.assertIsInstance(result, dict)
        self.assertEqual(result["booked"]["time"], "14:15")
        self.assertEqual(result["moved_from"][0]["time"], "11:15")
        self.assertFalse(result["already_booked"])

        booked = _cls(9, "14:15", state="Borrable")
        result = asyncio.run(move.book_replacing_same_day(
            FakeApi({}),
            {MONDAY: models.DayAgenda(day=MONDAY, classes=(booked,))},
            booked, confirm_cancel=True, spanish=True))
        self.assertIsInstance(result, dict)
        self.assertTrue(result["already_booked"])
        self.assertEqual(result["moved_from"], [])

    def test_rejected_move_message_spanish_keeps_booking(self):
        target = _cls(9, "14:15")
        old = _cls(7, "11:15", state="Borrable")
        fake = FakeApi({("cancel", "7"): {"correct": True},
                        ("book", "9"): {"correct": False,
                                         "reason": "Motivo concreto"},
                        ("book", "7"): {"correct": True}})
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=(target, old))}
        with self.assertRaises(move.MoveBlocked) as ctx:
            asyncio.run(move.book_replacing_same_day(
                fake, agendas, target, confirm_cancel=True,
                spanish=True))
        message = str(ctx.exception)
        self.assertIn("ha rechazado la nueva reserva", message)
        self.assertIn("Motivo concreto", message)
        self.assertIn("se ha recuperado tu reserva de las 11:15",
                      message)
        self.assertNotIn("rejected the new booking", message)
        self.assertEqual([c[0] for c in fake.calls],
                         ["cancel", "book", "book"])

    def test_rejected_move_message_english(self):
        target = _cls(9, "14:15")
        old = _cls(7, "11:15", state="Borrable")
        fake = FakeApi({("cancel", "7"): {"correct": True},
                        ("book", "9"): {"correct": False,
                                         "reason": "Motivo concreto"},
                        ("book", "7"): {"correct": True}})
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=(target, old))}
        with self.assertRaises(move.MoveBlocked) as ctx:
            asyncio.run(move.book_replacing_same_day(
                fake, agendas, target, confirm_cancel=True,
                spanish=False))
        self.assertIn("rejected the new booking", str(ctx.exception))
        self.assertIn("Motivo concreto", str(ctx.exception))
        self.assertIn("your booking at 11:15 was restored",
                      str(ctx.exception))

    def test_partial_move_message_spanish_reports_both(self):
        target = _cls(9, "14:15")
        old = _cls(7, "11:15", state="Borrable")
        fake = FakeApi({("cancel", "7"): {"correct": True},
                        ("book", "9"): {"correct": False},
                        ("book", "7"): {"correct": False}})
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=(target, old))}
        with self.assertRaises(move.MovePartial) as ctx:
            asyncio.run(move.book_replacing_same_day(
                fake, agendas, target, confirm_cancel=True,
                spanish=True))
        self.assertIn("ATENCIÓN", str(ctx.exception))
        self.assertIn("apúntate a mano ya", str(ctx.exception))
        self.assertIsInstance(ctx.exception.result, dict)

    def test_card_already_booked_and_no_raw_python_errors(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(
            encoding="utf-8")
        self.assertIn("Ya estás apuntado a las {time}.", card)
        self.assertIn("You are already booked at {time}.", card)
        self.assertIn("result.already_booked", card)
        # Raw HA/Python error text is replaced by the localized
        # generic message, never shown as-is.
        self.assertIn("NoneType|expected a dictionary", card)
        init = (PKG / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("Ya estás apuntado a las", init)
        self.assertIn("Estado verificado: estás apuntado a las",
                      init)
        self.assertNotIn("WodBuster rejected the request\"\n", init)


class MoveSafetyNetTest(unittest.TestCase):
    """Beta.8: cancel-then-book with a restore safety net.

    Real failure 2026-12-29 (beta.7): changing to 14:15 with 13
    free spots was rejected because booking the new class while
    the 11:15 booking existed is not allowed. Calendario_Mover
    parameters could not be verified (WebView APK, no public
    booking JS, no public project), so the move cancels first,
    books immediately, and re-books the previous class on failure.
    """

    def test_fresh_full_target_touches_nothing(self):
        target = _cls(9, "14:15", state="Cambiable", attendees=5)
        old = _cls(7, "11:15", state="Borrable")
        full_target = _cls(9, "14:15", state="Avisable", attendees=18)
        fake = FakeApi({})
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=(target, old))}

        async def reload_day(day):
            return models.DayAgenda(
                day=day, classes=(full_target, old))

        with self.assertRaises(move.MoveBlocked) as ctx:
            asyncio.run(move.book_replacing_same_day(
                fake, agendas, target, confirm_cancel=True,
                reload_day=reload_day, spanish=True))
        self.assertIn("está llena", str(ctx.exception))
        self.assertEqual(fake.calls, [])

    def test_unrefreshable_agenda_touches_nothing(self):
        target = _cls(9, "14:15", state="Cambiable", attendees=5)
        old = _cls(7, "11:15", state="Borrable")
        fake = FakeApi({})
        agendas = {MONDAY: models.DayAgenda(
            day=MONDAY, classes=(target, old))}

        async def reload_day(day):
            raise RuntimeError("boom")

        with self.assertRaises(move.MoveBlocked):
            asyncio.run(move.book_replacing_same_day(
                fake, agendas, target, confirm_cancel=True,
                reload_day=reload_day, spanish=True))
        self.assertEqual(fake.calls, [])

    def test_card_confirm_explains_order_and_restore(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(
            encoding="utf-8")
        self.assertIn("primero se borra esa reserva", card)
        self.assertIn("se recupera la de las {from}", card)
        self.assertIn("cancelled first", card)
        self.assertIn("booking is restored", card)


class PerDayAutoTest(unittest.TestCase):
    def test_migration_keeps_fixed_schedule(self):
        # Iván's stored options: Mon-Fri 14:15, no new keys yet.
        options = {"auto_enabled": True, "auto_time": "14:15",
                   "auto_weekdays": ["mon", "tue", "wed", "thu", "fri"]}
        self.assertEqual(auto.migrated_day_times(options), {
            "mon": "14:15", "tue": "14:15", "wed": "14:15",
            "thu": "14:15", "fri": "14:15", "sat": "", "sun": ""})
        rule = auto.AutoRule.from_options(options)
        self.assertEqual(rule.mode, "fixed")
        self.assertEqual(auto.auto_summary(rule, "es"), "L-V 14:15")
        self.assertEqual(auto.auto_summary(rule, "en"), "Mon-Fri 14:15")

    def test_per_day_books_each_day_at_its_time(self):
        rule = auto.AutoRule.from_options({
            "auto_enabled": True, "auto_mode": "per_day",
            "auto_day_times": {"mon": "14:15", "wed": "18:30",
                               "fri": "14:15"}})
        self.assertEqual(auto.auto_summary(rule, "es"),
                         "L 14:15 · X 18:30 · V 14:15")
        now = datetime(2026, 12, 27, 17, 0, tzinfo=timezone.utc)
        agendas = {}
        for i in range(7):
            day = MONDAY + timedelta(days=i)
            at = "18:30:00" if i == 2 else "14:15:00"
            agendas[day] = agenda(day, at=at, class_id=30 + i)
        actions = auto.decide(agendas, rule, set(), now)
        self.assertEqual([a.gym_class.day.weekday() for a in actions],
                         [0, 2, 4])
        self.assertEqual([a.gym_class.start for a in actions],
                         [time(14, 15), time(18, 30), time(14, 15)])

    def test_per_day_off_day_and_manual_cancel(self):
        rule = auto.AutoRule.from_options({
            "auto_enabled": True, "auto_mode": "per_day",
            "auto_day_times": {"mon": "14:15", "tue": ""}})
        now = datetime(2026, 12, 27, 17, 0, tzinfo=timezone.utc)
        agendas = {MONDAY + timedelta(days=i): agenda(
            MONDAY + timedelta(days=i), class_id=40 + i) for i in range(7)}
        cancelled = {auto.cancelled_key(agenda(MONDAY).classes[0])}
        self.assertEqual(auto.decide(agendas, rule, cancelled, now), [])
        self.assertEqual(len(auto.decide(agendas, rule, set(), now)), 1)

    def test_per_day_waitlist_and_warning(self):
        rule = auto.AutoRule.from_options({
            "auto_enabled": True, "auto_mode": "per_day",
            "auto_day_times": {"mon": "14:15"}})
        now = datetime(2026, 12, 27, 17, 0, tzinfo=timezone.utc)
        agendas = {MONDAY: agenda(MONDAY, state="Avisable", attendees=18)}
        self.assertEqual([a.action for a in
                          auto.decide(agendas, rule, set(), now)],
                         ["waitlist_join"])
        monday = datetime(2026, 12, 28, 9, 0, tzinfo=timezone.utc)
        self.assertEqual(len(auto.not_booked_targets(
            agendas, rule, set(), monday)), 1)

    def test_card_shows_summary_and_sunday_mode(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(
            encoding="utf-8")
        self.assertIn("wbAutoSummary", card)
        self.assertIn("Revisión domingo {time}", card)
        self.assertIn("Sunday check {time}", card)
        self.assertIn("auto_summary_es", card)


class SundayOpeningTest(unittest.TestCase):
    def rule(self, **extra):
        return auto.AutoRule.from_options(
            {"auto_enabled": True, **extra})

    def test_automatic_sunday_is_default(self):
        rule = self.rule()
        self.assertEqual(rule.sunday_mode, "auto")
        sunday = datetime(2027, 1, 3, 17, 0, tzinfo=timezone.utc)
        self.assertEqual(len(auto.agenda_dates(sunday, rule)), 14)
        self.assertEqual(auto.poll_minutes(sunday, 30, rule), 5)

    def test_fixed_sunday_waits_for_configured_time(self):
        rule = self.rule(sunday_mode="fixed", sunday_time="19:30")
        before = datetime(2027, 1, 3, 17, 0, tzinfo=timezone.utc)
        at_time = datetime(2027, 1, 3, 19, 30, tzinfo=timezone.utc)
        self.assertEqual(len(auto.agenda_dates(before, rule)), 7)
        self.assertEqual(len(auto.agenda_dates(at_time, rule)), 14)
        # Wake up at 19:30, then retry every 5 minutes for two hours.
        self.assertEqual(auto.poll_minutes(
            datetime(2027, 1, 3, 19, 20, tzinfo=timezone.utc), 30, rule), 10)
        self.assertEqual(auto.poll_minutes(at_time, 30, rule), 5)
        self.assertEqual(auto.poll_minutes(
            datetime(2027, 1, 3, 21, 31, tzinfo=timezone.utc), 30, rule), 30)

    def test_fixed_sunday_failure_warns_after_retries(self):
        rule = self.rule(sunday_mode="fixed", sunday_time="18:00")
        monday = date(2027, 1, 4)
        agendas = {monday: agenda(monday, state="Finalizada")}
        during = datetime(2027, 1, 3, 19, 0, tzinfo=timezone.utc)
        after = datetime(2027, 1, 3, 20, 5, tzinfo=timezone.utc)
        self.assertFalse(auto.sunday_fixed_failed(
            agendas, rule, set(), during))
        self.assertTrue(auto.sunday_fixed_failed(
            agendas, rule, set(), after))
        booked = {monday: agenda(monday, state="Borrable")}
        self.assertFalse(auto.sunday_fixed_failed(
            booked, rule, set(), after))


class CardAutoConfigTest(unittest.TestCase):
    """Beta 0.3.0-beta.2: pre-booking edited from the card."""

    CURRENT = {"auto_enabled": False, "auto_time": "14:15",
               "auto_weekdays": ["mon", "tue", "wed", "thu", "fri"],
               "auto_mode": "fixed", "sunday_mode": "auto",
               "sunday_time": "18:00", "show_attendees": True}

    def test_validate_per_day_keeps_both_sections(self):
        patch = auto.validate_auto_config({
            "auto_mode": "per_day", "auto_time": "14:15",
            "auto_weekdays": ["fri", "mon", "wed", "tue", "thu"],
            "auto_day_times": {"mon": "14:15", "wed": "18:30",
                               "fri": "14:15"},
            "sunday_mode": "fixed", "sunday_time": "19:30",
        }, self.CURRENT)
        self.assertEqual(patch["auto_weekdays"],
                         ["mon", "tue", "wed", "thu", "fri"])
        self.assertEqual(patch["auto_day_times"], {
            "mon": "14:15", "tue": "", "wed": "18:30", "thu": "",
            "fri": "14:15", "sat": "", "sun": ""})
        options = {**self.CURRENT, **patch}
        # Untouched options survive; summary reflects the save.
        self.assertTrue(options["show_attendees"])
        self.assertFalse(options["auto_enabled"])
        rule = auto.AutoRule.from_options(options)
        self.assertEqual(auto.auto_summary(rule, "es"),
                         "L 14:15 · X 18:30 · V 14:15")
        self.assertEqual(rule.sunday_time, time(19, 30))

    def test_validate_fixed_and_migration_intact(self):
        patch = auto.validate_auto_config({
            "auto_mode": "fixed", "auto_time": "7:00",
            "auto_weekdays": ["mon", "wed"],
            "sunday_mode": "auto",
        }, self.CURRENT)
        self.assertEqual(patch["auto_time"], "07:00")
        # No day times sent: migrated from the stored schedule.
        self.assertEqual(patch["auto_day_times"]["fri"], "14:15")
        self.assertEqual(patch["auto_day_times"]["sat"], "")
        rule = auto.AutoRule.from_options({**self.CURRENT, **patch})
        self.assertEqual(auto.auto_summary(rule, "es"), "L·X 07:00")

    def test_validate_rejects_bad_values(self):
        bad = [
            ({"auto_mode": "weekly", "sunday_mode": "auto"},
             "invalid_mode"),
            ({"auto_mode": "fixed", "auto_time": "25:99",
              "sunday_mode": "auto"}, "invalid_time"),
            ({"auto_mode": "fixed", "auto_weekdays": ["mon", "x"],
              "sunday_mode": "auto"}, "invalid_weekdays"),
            ({"auto_mode": "fixed", "auto_weekdays": [],
              "sunday_mode": "auto"}, "no_days"),
            ({"auto_mode": "per_day", "auto_day_times": {"mon": ""},
              "sunday_mode": "auto"}, "no_days"),
            ({"auto_mode": "per_day",
              "auto_day_times": {"mon": "mediodía"},
              "sunday_mode": "auto"}, "invalid_time"),
            ({"auto_mode": "fixed", "sunday_mode": "never"},
             "invalid_sunday_mode"),
            ({"auto_mode": "fixed", "sunday_mode": "fixed",
              "sunday_time": "tarde"}, "invalid_sunday_time"),
        ]
        for data, key in bad:
            with self.assertRaises(ValueError) as ctx:
                auto.validate_auto_config(data, self.CURRENT)
            self.assertEqual(str(ctx.exception), key)

    def test_service_saves_to_options_and_answers_dict(self):
        init = (PKG / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('"set_auto_booking"', init)
        self.assertIn("validate_auto_config(call.data, entry.options)",
                      init)
        self.assertIn("options={**entry.options, **patch}", init)
        self.assertIn('"saved": True', init)
        self.assertIn("Prerreserva guardada", init)
        self.assertIn("Pre-booking saved", init)
        # Applied live: listeners notified, no entry reload when
        # the coordinator is loaded.
        self.assertIn("coordinator.async_update_listeners()", init)
        services = (PKG / "services.yaml").read_text(encoding="utf-8")
        self.assertIn("set_auto_booking:", services)
        for name in ("strings.json", "translations/en.json",
                     "translations/es.json"):
            data = json.loads((PKG / name).read_text(encoding="utf-8"))
            self.assertIn("set_auto_booking", data["services"])

    def test_card_panel_sends_and_reflects(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(
            encoding="utf-8")
        self.assertIn('data-action="auto-configure"', card)
        self.assertIn("_autoPanelHtml", card)
        self.assertIn('"set_auto_booking"', card)
        for field in ("auto_mode", "auto_time", "auto_weekdays",
                      "auto_day_times", "sunday_mode", "sunday_time"):
            self.assertIn(field, card)
        # Dropdowns use real agenda hours; draft survives renders.
        self.assertIn("_agendaTimes", card)
        self.assertIn("this._autoEdit = {", card)
        self.assertIn("data-auto-day", card)
        self.assertIn("data-auto-weekday", card)
        # Both languages, save and cancel.
        for text in ("Configurar", "Misma hora", "Por días",
                     "Revisión del domingo", "Guardar", "Cancelar",
                     "Configure", "Same time", "Per day",
                     "Sunday check", "Save", "Cancel"):
            self.assertIn(text, card)
        # The old "edit in the options" hint is gone.
        self.assertNotIn("Se edita en las opciones", card)
        self.assertNotIn("Edit it in the integration options", card)


class Beta030Beta3Test(unittest.TestCase):
    """Combo closing on open + explicit mark per day."""

    def test_unmarked_day_keeps_hour_but_never_books(self):
        patch = auto.validate_auto_config({
            "auto_mode": "per_day",
            "auto_day_times": {"mon": "14:15", "tue": "18:30",
                               "wed": "14:15"},
            "auto_day_enabled": ["mon", "wed"],
            "sunday_mode": "auto",
        }, CardAutoConfigTest.CURRENT)
        # Tuesday keeps its hour stored for when it is marked again.
        self.assertEqual(patch["auto_day_times"]["tue"], "18:30")
        self.assertEqual(patch["auto_day_enabled"], ["mon", "wed"])
        options = {**CardAutoConfigTest.CURRENT, **patch,
                   "auto_enabled": True}
        rule = auto.AutoRule.from_options(options)
        self.assertEqual(auto.auto_summary(rule, "es"),
                         "L 14:15 · X 14:15")
        self.assertIsNone(rule.time_for(1))
        now = datetime(2026, 12, 27, 17, 0, tzinfo=timezone.utc)
        agendas = {MONDAY + timedelta(days=i): agenda(
            MONDAY + timedelta(days=i),
            at="18:30:00" if i == 1 else "14:15:00",
            class_id=60 + i) for i in range(7)}
        actions = auto.decide(agendas, rule, set(), now)
        self.assertEqual([a.gym_class.day.weekday() for a in actions],
                         [0, 2])

    def test_migration_marks_days_with_time(self):
        options = {"auto_time": "14:15",
                   "auto_weekdays": ["mon", "tue", "wed", "thu", "fri"]}
        self.assertEqual(auto.migrated_day_enabled(options),
                         ["mon", "tue", "wed", "thu", "fri"])
        stored = {"auto_day_times": {"mon": "14:15", "sat": ""}}
        self.assertEqual(auto.migrated_day_enabled(stored), ["mon"])
        # No marks sent: derived from the days with a time.
        patch = auto.validate_auto_config({
            "auto_mode": "per_day",
            "auto_day_times": {"mon": "14:15", "tue": ""},
            "sunday_mode": "auto",
        }, CardAutoConfigTest.CURRENT)
        self.assertEqual(patch["auto_day_enabled"], ["mon"])
        with self.assertRaises(ValueError):
            auto.validate_auto_config({
                "auto_mode": "per_day",
                "auto_day_times": {"mon": "14:15"},
                "auto_day_enabled": [],
                "sunday_mode": "auto",
            }, CardAutoConfigTest.CURRENT)

    def test_card_panel_survives_hass_updates_and_marks_days(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(
            encoding="utf-8")
        # Root cause: hass updates re-rendered the whole card and
        # closed the native dropdown. While editing, no re-render.
        self.assertIn("if (this._autoEdit) return;", card)
        # Explicit mark per day, hour disabled but visible.
        self.assertIn('type="checkbox" data-auto-day-enabled', card)
        self.assertIn('marked ? "" : "disabled"', card)
        self.assertIn("auto_day_enabled: draft.dayEnabled", card)
        self.assertIn("auto_day_enabled", card)
        for text in ("Marca los días que quieres prerreservar",
                     "Mark the days to pre-book",
                     "Prerreservar", "Pre-book"):
            self.assertIn(text, card)
        switch = (PKG / "switch.py").read_text(encoding="utf-8")
        self.assertIn('"auto_day_enabled": migrated_day_enabled(options)',
                      switch)


class AccountSelectorTest(unittest.TestCase):
    """Several users: card picks one account, never mixes agendas."""

    STATES = {
        "sensor.a_lunes": {"attributes": {
            "wodbuster_day": True, "account_id": "entry-a",
            "account_label": "Adse Academy · i***@example.com (7540)",
            "gym_name": "Adse Academy", "date": "2026-12-28"}},
        "switch.a_auto": {"attributes": {
            "wodbuster_auto_switch": True, "account_id": "entry-a"}},
        "sensor.b_lunes": {"attributes": {
            "wodbuster_day": True, "account_id": "entry-b",
            "account_label": "Adse Academy · i***@example.com (24c3)",
            "gym_name": "Adse Academy", "date": "2026-12-28"}},
        "sensor.b_plan": {"attributes": {
            "wodbuster_plan": True, "account_id": "entry-b"}},
        "sensor.other": {"attributes": {"wodbuster_day": False}},
    }

    def _resolve(self, states, config):
        card = (PKG / "www" / "wodbuster-card.js").read_text(
            encoding="utf-8")
        start = card.index("function wbAccounts")
        end = card.index("function wbLang")
        script = card[start:end] + f"""
const accounts = wbAccounts({json.dumps(states)});
const resolved = wbResolveAccount(accounts, {json.dumps(config)});
console.log(JSON.stringify({{accounts: accounts.map(
  (a) => [a.id, a.label, a.entityIds]),
  status: resolved.status,
  id: resolved.account ? resolved.account.id : null}}));
"""
        node = shutil.which("node")
        if not node:
            self.skipTest("node not available")
        out = subprocess.run([node, "-e", script], capture_output=True,
                             text=True, check=True)
        return json.loads(out.stdout)

    def test_two_accounts_grouped_by_entry(self):
        result = self._resolve(self.STATES, {"account": "entry-b"})
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["id"], "entry-b")
        self.assertEqual(len(result["accounts"]), 2)
        labels = [a[1] for a in result["accounts"]]
        self.assertEqual(len(set(labels)), 2)  # same gym, told apart

    def test_several_accounts_without_pick_is_ambiguous(self):
        result = self._resolve(self.STATES, {})
        self.assertEqual(result["status"], "ambiguous")
        self.assertIsNone(result["id"])

    def test_single_account_needs_no_pick(self):
        states = {k: v for k, v in self.STATES.items()
                  if "entry-b" not in json.dumps(v)}
        result = self._resolve(states, {})
        self.assertEqual((result["status"], result["id"]),
                         ("ok", "entry-a"))

    def test_legacy_entities_filter_still_picks_its_account(self):
        result = self._resolve(
            self.STATES, {"entities": ["sensor.b_lunes"]})
        self.assertEqual((result["status"], result["id"]),
                         ("ok", "entry-b"))
        both = self._resolve(
            self.STATES,
            {"entities": ["sensor.a_lunes", "sensor.b_lunes"]})
        self.assertEqual(both["status"], "ambiguous")

    def test_picked_account_not_loaded_is_missing_not_swapped(self):
        result = self._resolve(self.STATES, {"account": "entry-gone"})
        self.assertEqual(result["status"], "missing")

    def test_legacy_entities_without_account_id_are_one_account(self):
        states = {"sensor.lunes": {"attributes": {
            "wodbuster_day": True, "gym_name": "Adse Academy"}}}
        result = self._resolve(states, {})
        self.assertEqual(result["status"], "ok")

    def test_masked_label_hides_email_and_distinguishes_users(self):
        one = const.masked_account_label(
            "ivan@example.com", "Adse Academy")
        two = const.masked_account_label(
            "ines@example.com", "Adse Academy")
        self.assertNotIn("ivan@", one)
        self.assertNotIn("ines@", two)
        self.assertNotEqual(one, two)
        self.assertTrue(one.startswith("Adse Academy · i***@example.com"))

    def test_card_filters_and_services_use_picked_entry(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(
            encoding="utf-8")
        # Agenda, toggle and plan all filter by the resolved entry.
        self.assertEqual(
            card.count('(attrs.account_id || "") !== accountId'), 1)
        self.assertEqual(
            card.count('(state.attributes.account_id || "")'
                       ' === resolved.account.id'), 1)
        self.assertEqual(
            card.count('(attrs.account_id || "")'
                       ' === resolved.account.id'), 1)
        # Booking and pre-booking services carry the entry.
        self.assertEqual(card.count("entry_id: resolved.account.id"), 2)
        # Ambiguous cards ask for a pick instead of mixing.
        self.assertIn('resolved.status === "ambiguous"', card)
        self.assertIn("chooseAccount", card)

    def test_editor_is_fully_graphical(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(
            encoding="utf-8")
        editor = card[card.index("class WodBusterCardEditor"):]
        for field in ('id="account"', 'id="title"', 'id="attendees"',
                      'id="auto"', "editorAccount", "editorTitle",
                      "editorShowAttendees", "editorShowAuto",
                      "editorAccountHint", "editorTitleHint",
                      "editorShowAttendeesHint", "editorShowAutoHint"):
            self.assertIn(field, editor)
        # Picking an account replaces a legacy entities filter;
        # unknown stored keys survive an edit.
        self.assertIn("entities: undefined", editor)
        self.assertIn("{ ...this._config, ...patch }", editor)
        for text in ("Cuenta y gimnasio", "Account and gym",
                     "Ver fotos y nombres de los apuntados",
                     "Show attendee photos and names"):
            self.assertIn(text, card)


class FrenckReviewTest(unittest.TestCase):
    """Regressions for the catalog review of 2026-12-30."""

    def test_session_per_entry_dummy_cookie_jar(self):
        # Two accounts of one gym must not share cookies through
        # the shared HA session.
        for name in ("__init__.py", "config_flow.py"):
            src = (PKG / name).read_text(encoding="utf-8")
            self.assertNotIn("async_get_clientsession", src, name)
            self.assertIn("async_create_clientsession", src, name)
            self.assertIn("cookie_jar=aiohttp.DummyCookieJar()", src, name)

    def test_rejected_password_stops_polling_and_reauths(self):
        coord = (PKG / "coordinator.py").read_text(encoding="utf-8")
        self.assertIn("except LoginRejected", coord)
        self.assertIn("raise ConfigEntryAuthFailed", coord)
        flow = (PKG / "config_flow.py").read_text(encoding="utf-8")
        self.assertIn("async def async_step_reauth(", flow)
        self.assertIn("async def async_step_reauth_confirm(", flow)
        self.assertIn("async_update_reload_and_abort", flow)
        for rel in ("strings.json", "translations/en.json",
                    "translations/es.json"):
            data = json.loads((PKG / rel).read_text(encoding="utf-8"))
            self.assertIn("reauth_confirm", data["config"]["step"], rel)
            self.assertIn("reauth_successful", data["config"]["abort"], rel)

    def test_card_escapes_attribute_values_in_html(self):
        card = (PKG / "www" / "wodbuster-card.js").read_text(
            encoding="utf-8")
        for raw in ('data-date="${c.date}"', 'data-class-id="${c.id}"',
                    'data-date="${d.date}"', 'data-time="${time}"',
                    'value="${time}"', 'value="${draft.sundayTime}"',
                    "status = `${c.free}"):
            self.assertNotIn(raw, card, raw)
        for escaped in ("this._esc(c.date)", "this._esc(c.id)",
                        "this._esc(d.date)", "this._esc(time)",
                        "this._esc(draft.sundayTime)", "this._esc(c.free)",
                        "this._esc(t.places.replace"):
            self.assertIn(escaped, card, escaped)

    def test_book_form_has_stable_identity_and_true_move_order(self):
        services = (PKG / "services.yaml").read_text(encoding="utf-8")
        book = services.split("\ncancel:")[0]
        self.assertIn("\n    time:", book)
        self.assertIn("\n    activity:", book)
        self.assertIn("cancelled first", book)
        self.assertNotIn("new booking is made first", services)

    def test_session_renewal_keeps_class_id(self):
        # _get_json retry after re-login refreshes only the member
        # token; the booking "id" is the class id.
        src = (PKG / "api.py").read_text(encoding="utf-8")
        self.assertIn('k == "idu"', src)
        self.assertNotIn('k in ("idu", "id")', src)

    def test_timeouts_caught_as_unreachable(self):
        src = (PKG / "api.py").read_text(encoding="utf-8")
        # The three sites the review pointed at: box detection,
        # login steps and the JSON handlers.
        self.assertEqual(
            src.count("except (aiohttp.ClientError, TimeoutError)"), 3)
        self.assertNotIn("except aiohttp.ClientError as err:", src)

    def test_readme_version_matches_manifest(self):
        manifest = json.loads(
            (PKG / "manifest.json").read_text(encoding="utf-8"))
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"Version {manifest['version']}", readme)


class _FakeResponse:
    def __init__(self, status=200, body=b"{}", media="application/json"):
        self.status = status
        self._body = body
        self.headers = {"Content-Type": media}
        self.cookies = {}

    async def read(self):
        return self._body

    async def text(self, errors="replace"):
        return self._body.decode("utf-8", errors)


class _FakeSession:
    """Records params; first answer can expire the session."""

    def __init__(self, expire_first=False, timeout=False):
        self.calls = []
        self.expire_first = expire_first
        self.timeout = timeout

    async def get(self, url, params=None, **kwargs):
        self.calls.append(dict(params or {}))
        if self.timeout:
            raise TimeoutError
        if self.expire_first and len(self.calls) == 1:
            return _FakeResponse(
                body=b"<html>401.2</html>", media="text/html")
        return _FakeResponse(body=b'{"ok": true}')


class SessionRenewalBehaviourTest(unittest.TestCase):
    def setUp(self):
        # aiohttp ships with HA, not with the offline test env.
        if api.aiohttp is None:
            stub = types.SimpleNamespace(
                ClientError=type("ClientError", (Exception,), {}),
                ClientTimeout=lambda total=None: total)
            api.aiohttp = stub
            self.addCleanup(setattr, api, "aiohttp", None)

    def _api(self, session):
        client = api.WodBusterApi(
            session, "member@example.com", "secret",
            "mybox.wodbuster.com")
        client._auth = "old-auth"
        client._idu = "old-idu"
        return client

    def test_class_id_survives_session_renewal(self):
        session = _FakeSession(expire_first=True)
        client = self._api(session)

        async def relogin():
            client._auth = "new-auth"
            client._idu = "new-idu"
            return client.box

        client.async_login = relogin
        result = asyncio.run(client._get_json(
            "/athlete/handlers/Calendario_Inscribir.ashx",
            {"id": "class-token", "idu": "old-idu", "ticks": "1"}))
        self.assertEqual(result, {"ok": True})
        self.assertEqual(len(session.calls), 2)
        # Class id untouched, member token refreshed.
        self.assertEqual(session.calls[1]["id"], "class-token")
        self.assertEqual(session.calls[1]["idu"], "new-idu")

    def test_timeout_becomes_unreachable_not_raw(self):
        client = self._api(_FakeSession(timeout=True))
        with self.assertRaises(errors.Unreachable):
            asyncio.run(client._get_json(
                "/athlete/handlers/LoadClass.ashx", {"idu": "old-idu"}))


class FrenckRound2Test(unittest.TestCase):
    """Regressions for the second catalog review, 2026-12-30."""

    def setUp(self):
        if api.aiohttp is None:
            stub = types.SimpleNamespace(
                ClientError=type("ClientError", (Exception,), {}),
                ClientTimeout=lambda total=None: total)
            api.aiohttp = stub
            self.addCleanup(setattr, api, "aiohttp", None)

    def _api(self, session):
        client = api.WodBusterApi(
            session, "member@example.com", "secret",
            "mybox.wodbuster.com")
        client._auth = "old-auth"
        client._idu = "old-idu"
        return client

    def test_listener_skips_refresh_after_password_change(self):
        # Reauth stores the new password and reloads; the update
        # listener must not refresh with the rejected password
        # the loaded client still holds.
        src = (PKG / "__init__.py").read_text(encoding="utf-8")
        guard = src.index(
            "entry.data.get(CONF_PASSWORD) != coordinator.api._password")
        refresh = src.index("coordinator.async_request_refresh()", guard)
        self.assertLess(guard, refresh)

    def test_login_verification_never_recurses(self):
        # The load at the end of async_login runs with
        # retry_login=False: a 401.2 there ends in
        # SessionExpired, without posting the password again.
        src = (PKG / "api.py").read_text(encoding="utf-8")
        self.assertIn(
            "async_load_day(date.today(), retry_login=False)", src)
        session = _FakeSession(expire_first=True)
        client = self._api(session)
        logins = []

        async def relogin():
            logins.append(1)
            return client.box

        client.async_login = relogin
        with self.assertRaises(errors.SessionExpired):
            asyncio.run(client.async_load_day(
                MONDAY, retry_login=False))
        self.assertEqual(logins, [])
        self.assertEqual(len(session.calls), 1)

    def test_services_retry_uses_new_member_token(self):
        # On SERVICES_PATH "id" is the member token, so the
        # retry after re-login must carry the new one; the
        # booking class id case is covered above.
        session = _FakeSession(expire_first=True)
        client = self._api(session)

        async def relogin():
            client._auth = "new-auth"
            client._idu = "new-idu"
            return client.box

        client.async_login = relogin
        result = asyncio.run(client._get_json(
            api.SERVICES_PATH, {"id": "old-idu"}))
        self.assertEqual(result, {"ok": True})
        self.assertEqual(session.calls[1]["id"], "new-idu")

    def test_no_zoneinfo_in_async_code(self):
        for path in PKG.glob("*.py"):
            src = path.read_text(encoding="utf-8")
            self.assertNotIn("ZoneInfo", src, path.name)
        init = (PKG / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("now = dt_util.now()", init)


waitlist = load("waitlist")


def _wl_class(day=MONDAY, at=time(14, 15), activity="TORSO",
              state="Inscribible", capacity=18, booked=17,
              waiting=False, class_id="7"):
    return models.GymClass(
        id=class_id, day=day, start=at, activity=activity,
        capacity=capacity,
        attendees=tuple(models.Attendee(str(i), f"P{i}")
                        for i in range(booked)),
        state=state, waiting=waiting)


def _wl_services(*bookings):
    return models.ServicesInfo(bookings=tuple(bookings))


class WaitlistGrabTest(unittest.TestCase):
    NOW = datetime(2026, 12, 28, 9, 0, tzinfo=timezone.utc)

    def test_free_spot_with_waiting_books(self):
        # Spot freed: state flipped to bookable, agenda flag gone,
        # services Espera still names date+time.
        gym_class = _wl_class()
        agendas = {MONDAY: models.DayAgenda(MONDAY, (gym_class,))}
        services = _wl_services(
            models.Booking("7", MONDAY, time(14, 15), waiting=True))
        got = waitlist.decide_waitlist(agendas, services, self.NOW)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0].action, "book")
        self.assertIs(got[0].gym_class, gym_class)

    def test_waiting_flag_alone_also_books(self):
        gym_class = _wl_class(state="", waiting=True)
        agendas = {MONDAY: models.DayAgenda(MONDAY, (gym_class,))}
        got = waitlist.decide_waitlist(
            agendas, _wl_services(), self.NOW)
        self.assertEqual([c.action for c in got], ["book"])

    def test_no_free_spot_nothing(self):
        gym_class = _wl_class(state="Avisable", booked=18)
        agendas = {MONDAY: models.DayAgenda(MONDAY, (gym_class,))}
        services = _wl_services(
            models.Booking("7", MONDAY, time(14, 15), waiting=True))
        self.assertEqual(
            waitlist.decide_waitlist(agendas, services, self.NOW),
            [])

    def test_not_waiting_nothing(self):
        agendas = {MONDAY: models.DayAgenda(MONDAY, (_wl_class(),))}
        self.assertEqual(
            waitlist.decide_waitlist(
                agendas, _wl_services(), self.NOW), [])

    def test_rejection_no_loop_until_retry_window(self):
        gym_class = _wl_class()
        agendas = {MONDAY: models.DayAgenda(MONDAY, (gym_class,))}
        services = _wl_services(
            models.Booking("7", MONDAY, time(14, 15), waiting=True))
        attempts = {gym_class.stable_key: self.NOW}
        self.assertEqual(waitlist.decide_waitlist(
            agendas, services, self.NOW + timedelta(minutes=5),
            attempts=attempts), [])
        later = waitlist.decide_waitlist(
            agendas, services, self.NOW + timedelta(minutes=16),
            attempts=attempts)
        self.assertEqual([c.action for c in later], ["book"])

    def test_other_booking_same_day_warns_never_moves(self):
        waiting_class = _wl_class(state="Cambiable")
        other = _wl_class(at=time(11, 15), activity="PIERNA",
                          state="Borrable", class_id="9")
        agendas = {MONDAY: models.DayAgenda(
            MONDAY, (other, waiting_class))}
        services = _wl_services(
            models.Booking("7", MONDAY, time(14, 15), waiting=True))
        got = waitlist.decide_waitlist(agendas, services, self.NOW)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0].action, "notify_only")
        self.assertEqual(got[0].others, (other,))

    def test_disabled_option_and_past_class(self):
        gym_class = _wl_class()
        agendas = {MONDAY: models.DayAgenda(MONDAY, (gym_class,))}
        services = _wl_services(
            models.Booking("7", MONDAY, time(14, 15), waiting=True))
        self.assertEqual(waitlist.decide_waitlist(
            agendas, services, self.NOW, enabled=False), [])
        past = datetime(2026, 12, 28, 15, 0, tzinfo=timezone.utc)
        self.assertEqual(
            waitlist.decide_waitlist(agendas, services, past), [])

    def test_coordinator_books_warns_and_fires_event(self):
        src = (PKG / "coordinator.py").read_text(encoding="utf-8")
        self.assertIn("wodbuster_waitlist_booked", src)
        self.assertIn("wodbuster_waitlist_spot_free", src)
        self.assertIn("persistent_notification.async_create", src)
        self.assertIn("decide_waitlist", src)
        card = (PKG / "www" / "wodbuster-card.js").read_text(
            encoding="utf-8")
        self.assertIn("se apuntará sola si se libera una plaza",
                      card)
        self.assertIn("will book itself if a spot frees", card)
        flow = (PKG / "config_flow.py").read_text(encoding="utf-8")
        self.assertIn('"waitlist_auto_book"', flow)
        for name in ("translations/es.json", "translations/en.json",
                     "strings.json"):
            data = json.loads((PKG / name).read_text(
                encoding="utf-8"))
            self.assertIn(
                "waitlist_auto_book",
                data["options"]["step"]["init"]["data"], name)
