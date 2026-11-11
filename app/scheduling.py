"""Booking rules: free time slots, conflicts, booking, cancelling and completing.

Every rule lives here so the web pages and the tests use exactly the same logic.
"""
from datetime import date, datetime, timedelta

from flask import current_app

from app.extensions import db
from app.models import Appointment, TimeBlock
from app.models._time import utcnow


class BookingError(Exception):
    """A booking rule was broken. The message is safe to show to the user."""


def now():
    """Current local time. Tests replace this to freeze the clock."""
    return datetime.now().replace(second=0, microsecond=0)


def _setting(name):
    return current_app.config[name]


def bookable_days():
    """Dates a customer can pick, from today up to BOOKING_DAYS_AHEAD."""
    today = now().date()
    return [today + timedelta(days=i) for i in range(_setting("BOOKING_DAYS_AHEAD") + 1)]


def _overlaps(start_a, end_a, start_b, end_b):
    return start_a < end_b and start_b < end_a


def _busy_intervals(professional, day_start, day_end):
    """Appointments and time blocks that take the professional's time in [day_start, day_end)."""
    appointments = db.session.execute(
        db.select(Appointment.starts_at, Appointment.ends_at).where(
            Appointment.professional_id == professional.id,
            Appointment.status.in_(Appointment.BUSY_STATUSES),
            Appointment.starts_at < day_end,
            Appointment.ends_at > day_start,
        )
    ).all()
    blocks = db.session.execute(
        db.select(TimeBlock.starts_at, TimeBlock.ends_at).where(
            TimeBlock.professional_id == professional.id,
            TimeBlock.starts_at < day_end,
            TimeBlock.ends_at > day_start,
        )
    ).all()
    return [tuple(row) for row in appointments + blocks]


def _earliest_start():
    return now() + timedelta(minutes=_setting("MIN_NOTICE_MINUTES"))


def _within_window(starts_at):
    return _earliest_start() <= starts_at and starts_at.date() <= bookable_days()[-1]


def free_slots(professional, service, day):
    """Start times on `day` when `professional` can do `service`."""
    if not professional.is_bookable or not professional.offers(service) or not service.active:
        return []

    duration = timedelta(minutes=service.duration_min)
    step = timedelta(minutes=_setting("SLOT_MINUTES"))
    day_start = datetime.combine(day, datetime.min.time())
    busy = _busy_intervals(professional, day_start, day_start + timedelta(days=1))

    slots = []
    for period in professional.working_hours:
        if period.weekday != day.weekday():
            continue
        start = datetime.combine(day, period.start)
        period_end = datetime.combine(day, period.end)
        while start + duration <= period_end:
            end = start + duration
            if _within_window(start) and not any(_overlaps(start, end, b, e) for b, e in busy):
                slots.append(start)
            start += step
    return sorted(set(slots))


def slots_by_time(service, day):
    """For the "choose a time first" flow: {start time: [free professionals]}."""
    result = {}
    for professional in service.bookable_professionals:
        for start in free_slots(professional, service, day):
            result.setdefault(start, []).append(professional)
    return dict(sorted(result.items()))


def days_with_slots(service, professional=None, limit=None):
    """Bookable days that still have at least one free slot."""
    professionals = [professional] if professional else service.bookable_professionals
    days = []
    for day in bookable_days():
        if any(free_slots(p, service, day) for p in professionals):
            days.append(day)
            if limit and len(days) >= limit:
                break
    return days


def check_slot(customer, professional, service, starts_at):
    """Raise BookingError if this booking is not allowed."""
    if customer is None or not customer.is_customer:
        raise BookingError("Only customer accounts can book.")
    if not service.active:
        raise BookingError("This service is not available anymore.")
    if not professional.is_bookable:
        raise BookingError("This professional is not taking bookings.")
    if not professional.offers(service):
        raise BookingError(f"{professional.name} does not offer {service.name}.")
    if starts_at < _earliest_start():
        raise BookingError("This time has already passed or is too close. Please choose a later time.")
    if starts_at.date() > bookable_days()[-1]:
        raise BookingError("This date is too far ahead.")
    if starts_at not in free_slots(professional, service, starts_at.date()):
        raise BookingError("Sorry, this time is no longer free. Please choose another one.")

    ends_at = starts_at + timedelta(minutes=service.duration_min)
    clash = db.session.execute(
        db.select(Appointment.id).where(
            Appointment.customer_id == customer.id,
            Appointment.status.in_((Appointment.STATUS_PENDING, Appointment.STATUS_CONFIRMED)),
            Appointment.starts_at < ends_at,
            Appointment.ends_at > starts_at,
        )
    ).first()
    if clash:
        raise BookingError("You already have another booking at this time.")


def book(customer, professional, service, starts_at):
    """Create a confirmed appointment after checking every rule."""
    check_slot(customer, professional, service, starts_at)
    appointment = Appointment(
        customer=customer,
        professional=professional,
        service=service,
        starts_at=starts_at,
        ends_at=starts_at + timedelta(minutes=service.duration_min),
        price=service.price,
        status=Appointment.STATUS_CONFIRMED,
    )
    db.session.add(appointment)
    db.session.commit()
    return appointment


def can_cancel(appointment, user):
    if not appointment.is_active or user is None:
        return False
    if user.is_admin:
        return True
    if user.is_professional:
        return user.professional is not None and appointment.professional_id == user.professional.id
    if appointment.customer_id != user.id:
        return False
    return appointment.starts_at - now() >= timedelta(hours=_setting("CANCEL_NOTICE_HOURS"))


def cancel(appointment, user):
    if not can_cancel(appointment, user):
        if user is not None and appointment.customer_id == user.id and appointment.is_active:
            hours = _setting("CANCEL_NOTICE_HOURS")
            raise BookingError(f"Bookings can only be cancelled up to {hours} hours before. Please call the salon.")
        raise BookingError("You cannot cancel this booking.")
    appointment.status = Appointment.STATUS_CANCELLED
    appointment.cancelled_at = utcnow()
    db.session.commit()


def can_complete(appointment, user):
    if appointment.status != Appointment.STATUS_CONFIRMED or user is None:
        return False
    if appointment.starts_at > now():
        return False
    return user.is_admin or (
        user.is_professional and user.professional and appointment.professional_id == user.professional.id
    )


def complete(appointment, user):
    if not can_complete(appointment, user):
        raise BookingError("This booking cannot be marked as done.")
    appointment.status = Appointment.STATUS_COMPLETED
    db.session.commit()


def parse_slot(value):
    """Read a slot sent by a form ("2026-11-12T10:30") or return None."""
    try:
        return datetime.strptime(value or "", "%Y-%m-%dT%H:%M")
    except ValueError:
        return None


def parse_day(value):
    try:
        return date.fromisoformat(value or "")
    except ValueError:
        return None


