"""Constants for the WodBuster integration."""

import hashlib

DOMAIN = "wodbuster"
CARD_URL = "/wodbuster/wodbuster-card.js"
PLATFORMS = ["sensor", "binary_sensor", "calendar", "switch"]

CONF_BOX = "box"
CONF_EMAIL = "email"
CONF_PASSWORD = "password"  # noqa: S105 - config key name, not a secret

OPT_AUTO_ENABLED = "auto_enabled"
OPT_AUTO_TIME = "auto_time"
OPT_AUTO_WEEKDAYS = "auto_weekdays"
OPT_AUTO_WAITLIST = "auto_waitlist"
OPT_WAITLIST_AUTO_BOOK = "waitlist_auto_book"
OPT_SHOW_ATTENDEES = "show_attendees"
OPT_NOTIFY_NOT_BOOKED = "notify_not_booked"
OPT_POLL_MINUTES = "poll_minutes"
OPT_AUTO_MODE = "auto_mode"  # "fixed" (same time) or "per_day"
OPT_AUTO_DAY_TIMES = "auto_day_times"  # {"mon": "14:15", "tue": "", ...}
OPT_SUNDAY_MODE = "sunday_mode"  # "auto" or "fixed"
OPT_SUNDAY_TIME = "sunday_time"
AUTO_MODE_FIXED = "fixed"
AUTO_MODE_PER_DAY = "per_day"
SUNDAY_MODE_AUTO = "auto"
SUNDAY_MODE_FIXED = "fixed"
DEFAULT_SUNDAY_TIME = "18:00"

DEFAULT_AUTO_TIME = "14:15"
DEFAULT_AUTO_WEEKDAYS = ["mon", "tue", "wed", "thu", "fri"]
WEEKDAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DEFAULT_POLL_MINUTES = 30
SUNDAY_POLL_MINUTES = 5

STATE_BOOKABLE = "Inscribible"
STATE_BOOKED = "Borrable"
STATE_FULL = "Avisable"
STATE_FINISHED = "Finalizada"
# Seen in real use (2026-12-29): the member is already booked at
# another hour that day, so this class can be moved into, not booked
# plain. wodbuster-cli does not document it.
STATE_CHANGEABLE = "Cambiable"
KNOWN_STATES = frozenset({
    "", STATE_BOOKABLE, STATE_BOOKED, STATE_FULL, STATE_FINISHED,
    STATE_CHANGEABLE,
})


def masked_account_label(email, gym_name=None, box=None):
    """Label that tells accounts apart without showing the email.

    "Adse Academy · i***@example.com (a1b2)": gym, first letter of
    the mailbox, its domain and a short stable hash, so two users
    of the same gym with similar mailboxes still differ. The full
    address never reaches entity attributes or the card editor.
    """
    email = str(email or "").strip().casefold()
    local, _, domain = email.partition("@")
    gym = gym_name or box or "WodBuster"
    if not local or not domain:
        return gym
    digest = hashlib.sha256(email.encode()).hexdigest()[:4]
    return f"{gym} · {local[0]}***@{domain} ({digest})"
