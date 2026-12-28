"""Diagnostics without credentials or attendee data."""

from .const import DOMAIN


async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    agendas = (coordinator.data or {}).get("agendas", {}) if coordinator else {}
    return {
        "box": coordinator.api.box if coordinator else None,
        "options": dict(entry.options),
        "days": {
            day.isoformat(): {
                "classes": len(agenda.classes),
                "published": agenda.published,
                "booked_by_me": sum(1 for c in agenda.classes if c.is_booked),
            }
            for day, agenda in sorted(agendas.items())
        },
        "manual_cancellations": len(coordinator.manual_cancellations)
        if coordinator else 0,
    }
