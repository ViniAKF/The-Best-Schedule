"""Small integrations that need no API keys: calendar files (.ics) and WhatsApp links."""
import re
from urllib.parse import quote

SALON_NAME = "The Best Schedule"


def _ics_text(value):
    return value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def calendar_file(appointment):
    """An iCalendar event that Google Calendar, Outlook and phones can import."""
    a = appointment
    fmt = "%Y%m%dT%H%M%S"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//The Best Schedule//Booking//EN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{a.code}@thebestschedule",
        f"DTSTAMP:{a.created_at:%Y%m%dT%H%M%SZ}",
        f"DTSTART:{a.starts_at.strftime(fmt)}",
        f"DTEND:{a.ends_at.strftime(fmt)}",
        f"SUMMARY:{_ics_text(f'{a.service.name} with {a.professional.name}')}",
        f"DESCRIPTION:{_ics_text(f'Booking code {a.code} at {SALON_NAME}')}",
        f"LOCATION:{_ics_text(SALON_NAME)}",
        "STATUS:CANCELLED" if a.status == "cancelled" else "STATUS:CONFIRMED",
        "BEGIN:VALARM",
        "TRIGGER:-PT2H",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{_ics_text(a.service.name)}",
        "END:VALARM",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(lines) + "\r\n"


def whatsapp_link(phone=None, text=""):
    """wa.me link. Brazilian numbers without country code get +55. No phone = share link."""
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) in (10, 11):
        digits = "55" + digits
    base = f"https://wa.me/{digits}" if digits else "https://wa.me/"
    return f"{base}?text={quote(text)}" if text else base


def booking_message(appointment):
    a = appointment
    return (
        f"{SALON_NAME}: {a.service.name} with {a.professional.name} on "
        f"{a.starts_at:%a, %b %d} at {a.starts_at:%H:%M}. Booking code {a.code}."
    )
