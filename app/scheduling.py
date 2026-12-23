"""Booking rules: free time slots, conflicts, booking and every status change.

Every rule lives here so the web pages and the tests use exactly the same logic.
"""
from datetime import date, datetime, timedelta

from flask import current_app

from app import notifications
from app.extensions import db
from app.models import Appointment, StatusChange, TimeBlock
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


def _earliest_start(staff=False):
    """Customers need MIN_NOTICE_MINUTES; the salon itself can book a walk-in for right now."""
    if staff:
        return now()
    return now() + timedelta(minutes=_setting("MIN_NOTICE_MINUTES"))


def _within_window(starts_at, staff=False):
    return _earliest_start(staff) <= starts_at and starts_at.date() <= bookable_days()[-1]


def free_slots(professional, service, day, staff=False):
    """Start times on `day` when `professional` can do `service`.

    `staff=True` is used when the admin books on behalf of a customer (no minimum notice).
    """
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
            if _within_window(start, staff) and not any(_overlaps(start, end, b, e) for b, e in busy):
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


def check_slot(customer, professional, service, starts_at, by=None):
    """Raise BookingError if this booking is not allowed.

    `by` is who is making the booking; when it is an admin, the minimum notice does not apply.
    """
    staff = by is not None and by.is_admin
    if customer is None or not customer.is_customer:
        raise BookingError("Only customer accounts can book.")
    if by is not None and not staff and by.id != customer.id:
        raise BookingError("You can only book for yourself.")
    if not service.active:
        raise BookingError("This service is not available anymore.")
    if not professional.is_bookable:
        raise BookingError("This professional is not taking bookings.")
    if not professional.offers(service):
        raise BookingError(f"{professional.name} does not offer {service.name}.")
    if starts_at < _earliest_start(staff):
        raise BookingError("This time has already passed or is too close. Please choose a later time.")
    if starts_at.date() > bookable_days()[-1]:
        raise BookingError("This date is too far ahead.")
    if starts_at not in free_slots(professional, service, starts_at.date(), staff=staff):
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
        who = "You already have" if not staff else f"{customer.name} already has"
        raise BookingError(f"{who} another booking at this time.")


def _record(appointment, new_status, user, note=""):
    """Change the status and keep a line in the appointment's history."""
    appointment.history.append(
        StatusChange(
            from_status=appointment.status if appointment.id else None,
            to_status=new_status,
            changed_by=user,
            note=note[:255],
        )
    )
    appointment.status = new_status


def book(customer, professional, service, starts_at, by=None, notes=""):
    """Create a confirmed appointment after checking every rule, and notify both sides."""
    by = by or customer
    check_slot(customer, professional, service, starts_at, by=by)
    appointment = Appointment(
        customer=customer,
        professional=professional,
        service=service,
        starts_at=starts_at,
        ends_at=starts_at + timedelta(minutes=service.duration_min),
        price=service.price,
        notes=notes[:255],
        created_by=by,
    )
    note = "Booked online" if by.id == customer.id else f"Booked at the salon by {by.name}"
    _record(appointment, Appointment.STATUS_CONFIRMED, by, note)
    db.session.add(appointment)
    db.session.flush()
    notifications.booking_confirmed(appointment)
    db.session.commit()
    return appointment


def _is_staff_for(appointment, user):
    """Admin, or the professional who does this appointment."""
    return user.is_admin or (
        user.is_professional and user.professional is not None
        and appointment.professional_id == user.professional.id
    )


def can_cancel(appointment, user):
    if not appointment.is_active or user is None or not user.is_authenticated:
        return False
    if _is_staff_for(appointment, user):
        return True
    if appointment.customer_id != user.id:
        return False
    return appointment.starts_at - now() >= timedelta(hours=_setting("CANCEL_NOTICE_HOURS"))


def cancel(appointment, user, reason=""):
    if not can_cancel(appointment, user):
        if user is not None and appointment.customer_id == user.id and appointment.is_active:
            hours = _setting("CANCEL_NOTICE_HOURS")
            raise BookingError(f"Bookings can only be cancelled up to {hours} hours before. Please call the salon.")
        raise BookingError("You cannot cancel this booking.")
    _record(appointment, Appointment.STATUS_CANCELLED, user, reason or f"Cancelled by {user.name}")
    appointment.cancelled_at = utcnow()
    notifications.booking_cancelled(appointment, user)
    db.session.commit()


def can_complete(appointment, user):
    """Done and no-show can be set once the appointment has started, by the staff."""
    if appointment.status != Appointment.STATUS_CONFIRMED or user is None or not user.is_authenticated:
        return False
    if appointment.starts_at > now():
        return False
    return _is_staff_for(appointment, user)


can_mark_no_show = can_complete


def complete(appointment, user):
    if not can_complete(appointment, user):
        raise BookingError("This booking cannot be marked as done.")
    _record(appointment, Appointment.STATUS_COMPLETED, user, f"Marked as done by {user.name}")
    db.session.commit()


def mark_no_show(appointment, user):
    if not can_mark_no_show(appointment, user):
        raise BookingError("This booking cannot be marked as a no-show.")
    _record(appointment, Appointment.STATUS_NO_SHOW, user, f"Customer did not come (marked by {user.name})")
    notifications.no_show(appointment)
    db.session.commit()


def send_reminders():
    """Remind customers of tomorrow's bookings. Safe to run many times: each booking is reminded once."""
    tomorrow = now().date() + timedelta(days=1)
    start = datetime.combine(tomorrow, datetime.min.time())
    due = db.session.execute(
        db.select(Appointment).where(
            Appointment.status == Appointment.STATUS_CONFIRMED,
            Appointment.reminder_sent_at.is_(None),
            Appointment.starts_at >= start,
            Appointment.starts_at < start + timedelta(days=1),
        )
    ).scalars().all()
    for appointment in due:
        notifications.reminder(appointment)
        appointment.reminder_sent_at = utcnow()
    db.session.commit()
    return len(due)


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


