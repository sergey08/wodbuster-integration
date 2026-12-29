#!/usr/bin/env python3
"""Render README screenshots of the card with fictional data.

Uses headless Chrome/Chromium (CHROME env var, or google-chrome /
chromium on PATH). No real members: invented names and generated
initial avatars only. Output: docs/images/card-en.png, card-es.png.
"""

import os
import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
CARD = ROOT / "custom_components/wodbuster/www/wodbuster-card.js"
OUT = ROOT / "docs/images"

HARNESS = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  :root {
    --primary-text-color: #e1e1e1; --secondary-text-color: #9b9b9b;
    --primary-color: #03a9f4; --accent-color: #ff9800;
    --divider-color: #3a3a3a; --card-background-color: #1c1c1c;
    --secondary-background-color: #2a2a2a; --text-primary-color: #fff;
  }
  body { margin: 0; background: #111; font-family: Roboto, Arial, sans-serif;
         padding: 16px; }
  ha-card { display: block; background: var(--card-background-color);
            border-radius: 12px; }
</style></head><body>
<wodbuster-card id="card"></wodbuster-card>
<script>
  // Fixed "today": Wednesday 2027-01-06, 10:00, so the card opens
  // on today and the booked 14:15 class is still ahead.
  const RealDate = Date;
  const fixed = new RealDate("2027-01-06T10:00:00").getTime();
  class FakeDate extends RealDate {
    constructor(...args) { super(...(args.length ? args : [fixed])); }
    static now() { return fixed; }
  }
  window.Date = FakeDate;

  const NAMES = ["Ana Ruiz", "Luis Mora", "Eva Sanz", "Marco Gil",
    "Lucía Paz", "Hugo León", "Sara Vidal", "Iván Ortiz", "Noa Ferrer",
    "Pablo Rey", "Marta Sol", "Diego Marín", "Alba Cano", "Rubén Díaz"];
  const COLORS = ["#5b8def", "#e07a5f", "#81b29a", "#f2cc8f", "#9b5de5",
    "#00bbf9", "#f15bb5", "#43aa8b", "#f3722c", "#577590", "#90be6d",
    "#f94144", "#277da1", "#b56576"];
  function avatar(name, color) {
    const c = document.createElement("canvas");
    c.width = c.height = 96;
    const x = c.getContext("2d");
    x.fillStyle = color; x.fillRect(0, 0, 96, 96);
    x.fillStyle = "rgba(255,255,255,.92)";
    x.font = "bold 38px Arial"; x.textAlign = "center";
    x.textBaseline = "middle";
    x.fillText(name.split(" ").map((w) => w[0]).join(""), 48, 50);
    return c.toDataURL("image/png");
  }
  const people = NAMES.map((name, i) => ({
    name, photo: avatar(name, COLORS[i % COLORS.length]),
  }));

  function gymClass(date, id, time, activity, capacity, booked, mine) {
    return {
      id, date, time, activity, capacity, booked,
      free: capacity - booked, full: booked >= capacity,
      state: booked >= capacity ? "Avisable" : "Inscribible",
      booked_by_me: !!mine, waiting: false,
      attendees: people.slice(0, booked),
    };
  }
  const WEEK = ["2027-01-04", "2027-01-05", "2027-01-06", "2027-01-07",
                "2027-01-08", "2027-01-09", "2027-01-10"];
  const states = {};
  WEEK.forEach((date, i) => {
    const weekend = i >= 5;
    states["sensor.wodbuster_day_" + i] = {
      state: weekend ? "2" : "5",
      attributes: {
        wodbuster_day: true, date, weekday: i, published: true,
        gym_name: "Northside Strength", box: "northside.wodbuster.com",
        classes: weekend ? [
          gymClass(date, i * 10 + 1, "10:00", "OPEN", 15, 6),
          gymClass(date, i * 10 + 2, "11:30", "MOBILITY", 12, 4),
        ] : [
          gymClass(date, i * 10 + 1, "07:00", "FULLBODY", 18, 11),
          gymClass(date, i * 10 + 2, "09:15", "TORSO", 18, 14),
          gymClass(date, i * 10 + 3, "14:15", "TORSO", 18, 12, date === "2027-01-06"),
          gymClass(date, i * 10 + 4, "17:30", "LEGS", 18, 18),
          gymClass(date, i * 10 + 5, "19:30", "CROSS", 20, 9),
        ],
      },
    };
  });
  states["switch.wodbuster_auto"] = {
    state: "off",
    attributes: { wodbuster_auto_switch: true, auto_time: "14:15:00",
                  auto_weekdays: ["mon", "tue", "wed", "thu", "fri"],
                  auto_mode: "fixed", sunday_mode: "auto",
                  sunday_time: "18:00",
                  auto_day_times: { mon: "14:15", tue: "14:15",
                    wed: "18:30", thu: "14:15", fri: "14:15",
                    sat: "", sun: "" },
                  auto_summary_es: "L-V 14:15",
                  auto_summary_en: "Mon-Fri 14:15" },
  };
  states["sensor.wodbuster_credits"] = {
    state: "6",
    attributes: { wodbuster_plan: true, gym_name: "Northside Strength",
                  credits: 6, expires: "2027-02-28", direct_debit: true },
  };
</script>
<script>__CARD_JS__</script>
<script>
  const lang = new URLSearchParams(location.search).get("lang") || "en";
  const card = document.getElementById("card");
  card.setConfig({ type: "custom:wodbuster-card",
                   show_attendees: true, show_auto_toggle: true });
  card.hass = { states, language: lang, locale: { language: lang },
                callService: async () => ({}) };
  if (new URLSearchParams(location.search).get("panel")) {
    card.shadowRoot.querySelector('[data-action="auto-configure"]').click();
    card.shadowRoot.querySelector('[data-auto-mode="per_day"]').click();
  }
</script>
</body></html>
"""


def chrome():
    for candidate in (os.environ.get("CHROME"), "google-chrome",
                      "chromium", "chromium-browser",
                      "/opt/meta-chromium/chrome"):
        if candidate and (shutil.which(candidate)
                          or pathlib.Path(candidate).exists()):
            return candidate
    raise SystemExit("No Chrome/Chromium found; set CHROME=/path/to/chrome")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    html = HARNESS.replace("__CARD_JS__", CARD.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        page = pathlib.Path(tmp) / "harness.html"
        page.write_text(html, encoding="utf-8")
        shots = [("en", "", "520,880"), ("es", "", "520,880"),
                 ("es", "&panel=1", "520,1180")]
        for lang, extra, size in shots:
            name = f"card-config-{lang}.png" if extra else f"card-{lang}.png"
            out = OUT / name
            subprocess.run(
                [chrome(), "--headless=new", "--disable-gpu",
                 "--no-sandbox", "--hide-scrollbars",
                 "--force-device-scale-factor=2",
                 f"--window-size={size}",
                 f"--screenshot={out}",
                 f"file://{page}?lang={lang}{extra}"],
                check=True, capture_output=True, text=True)
            print(out, out.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
