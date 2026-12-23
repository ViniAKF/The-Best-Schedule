"""Numbers for the admin reports page. Pure Python over a list of appointments, easy to test."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from decimal import Decimal

from app.models import Appointment, WorkingHours

A = Appointment


def _minutes(start, end):
    return int((end - start).total_seconds() // 60)


def _working_minutes(professional, start, end):
    """How many minutes the professional was scheduled to work between two dates (inclusive)."""
    per_weekday = defaultdict(int)
    for period in professional.working_hours:
        per_weekday[period.weekday] += _minutes(
            datetime.combine(start, period.start), datetime.combine(start, period.end)
        )
    total, day = 0, start
    while day <= end:
        total += per_weekday[day.weekday()]
        day += timedelta(days=1)
    return total


def _rate(part, whole):
    return round(100 * part / whole) if whole else 0


def build_report(appointments, start, end, team):
    status = Counter(a.status for a in appointments)
    taken = [a for a in appointments if a.status != A.STATUS_CANCELLED]
    done = [a for a in appointments if a.status == A.STATUS_COMPLETED]
    finished = status[A.STATUS_COMPLETED] + status[A.STATUS_NO_SHOW]

    services = defaultdict(lambda: {"count": 0, "revenue": Decimal(0)})
    for a in taken:
        services[a.service]["count"] += 1
    for a in done:
        services[a.service]["revenue"] += a.price
    top_services = sorted(services.items(), key=lambda item: (-item[1]["count"], item[0].name))[:8]

    team_rows = []
    for professional in sorted(team, key=lambda p: p.name):
        mine = [a for a in taken if a.professional_id == professional.id]
        booked = sum(_minutes(a.starts_at, a.ends_at) for a in mine)
        available = _working_minutes(professional, start, end)
        team_rows.append({
            "professional": professional,
            "bookings": len(mine),
            "completed": sum(1 for a in mine if a.status == A.STATUS_COMPLETED),
            "no_show": sum(1 for a in mine if a.status == A.STATUS_NO_SHOW),
            "revenue": sum((a.price for a in mine if a.status == A.STATUS_COMPLETED), Decimal(0)),
            "occupancy": _rate(booked, available),
        })

    weekdays = Counter(a.starts_at.weekday() for a in taken)
    by_weekday = [(WorkingHours.WEEKDAYS[d][:3], weekdays[d]) for d in range(7)]

    return {
        "total": len(appointments),
        "status": {s: status[s] for s in A.STATUSES},
        "revenue_done": sum((a.price for a in done), Decimal(0)),
        "revenue_expected": sum((a.price for a in appointments if a.status == A.STATUS_CONFIRMED), Decimal(0)),
        "cancel_rate": _rate(status[A.STATUS_CANCELLED], len(appointments)),
        "no_show_rate": _rate(status[A.STATUS_NO_SHOW], finished),
        "online": sum(1 for a in appointments if not a.booked_by_staff),
        "at_salon": sum(1 for a in appointments if a.booked_by_staff),
        "top_services": top_services,
        "team": team_rows,
        "by_weekday": by_weekday,
        "max_weekday": max((n for _, n in by_weekday), default=0),
        "max_service": max((v["count"] for _, v in top_services), default=0),
    }
