from datetime import datetime, time, timedelta
from itertools import groupby

from flask import Response, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import scheduling
from app.access import role_required
from app.dashboard import dashboard_bp
from app.extensions import db
from app.integrations import calendar_file
from app.models._time import utcnow
from app.models import Appointment, Service, TimeBlock, User, WorkingHours


def _split_by_time(appointments):
    now = scheduling.now()
    upcoming = [a for a in appointments if a.ends_at >= now and a.status != Appointment.STATUS_CANCELLED]
    past = [a for a in appointments if a not in upcoming]
    return upcoming, list(reversed(past))


def _by_day(appointments):
    return [(day, list(items)) for day, items in groupby(appointments, key=lambda a: a.starts_at.date())]


def _back_to_dashboard():
    target = request.form.get("back", "")
    return redirect(target if target.startswith("/") and not target.startswith("//") else url_for("dashboard.home"))


@dashboard_bp.get("/")
@login_required
def home():
    """Sends each user to the area that matches their role."""
    if current_user.is_admin:
        return redirect(url_for("admin.overview"))
    if current_user.is_professional:
        return redirect(url_for("dashboard.staff"))
    return redirect(url_for("dashboard.customer"))


@dashboard_bp.get("/customer")
@role_required(User.ROLE_CUSTOMER)
def customer():
    upcoming, past = _split_by_time(current_user.appointments)
    return render_template("dashboard/customer.html", upcoming=_by_day(upcoming), past=_by_day(past))


@dashboard_bp.get("/staff")
@role_required(User.ROLE_PROFESSIONAL)
def staff():
    profile = current_user.professional
    now = scheduling.now()
    today_start = datetime.combine(now.date(), time.min)
    # Today (including what already happened, so it can be marked as done) and the future
    visible = [
        a for a in profile.appointments
        if a.ends_at >= today_start and a.status != Appointment.STATUS_CANCELLED
    ]
    return render_template("dashboard/staff.html", profile=profile, schedule=_by_day(visible))


# --- Booking details and actions shared by customers, staff and admin --------------------

def _appointment_or_404(appointment_id):
    appointment = db.session.get(Appointment, appointment_id)
    if appointment is None:
        abort(404)
    return appointment


def _can_view(appointment, user):
    return (
        user.is_admin
        or appointment.customer_id == user.id
        or (user.is_professional and user.professional and appointment.professional_id == user.professional.id)
    )


def _visible_appointment(appointment_id):
    appointment = _appointment_or_404(appointment_id)
    if not _can_view(appointment, current_user):
        abort(404)
    return appointment


@dashboard_bp.get("/appointments/<int:appointment_id>")
@login_required
def appointment_detail(appointment_id):
    appointment = _visible_appointment(appointment_id)
    return render_template("dashboard/appointment.html", a=appointment)


@dashboard_bp.get("/appointments/<int:appointment_id>/calendar.ics")
@login_required
def appointment_calendar(appointment_id):
    appointment = _visible_appointment(appointment_id)
    return Response(
        calendar_file(appointment),
        mimetype="text/calendar",
        headers={"Content-Disposition": f"attachment; filename=booking-{appointment.code}.ics"},
    )


def _run_action(action, appointment_id, success_message):
    appointment = _appointment_or_404(appointment_id)
    try:
        action(appointment)
        flash(success_message(appointment), "success")
    except scheduling.BookingError as error:
        flash(str(error), "error")
    return _back_to_dashboard()


@dashboard_bp.post("/appointments/<int:appointment_id>/cancel")
@login_required
def cancel_appointment(appointment_id):
    reason = request.form.get("reason", "").strip()
    return _run_action(
        lambda a: scheduling.cancel(a, current_user, reason),
        appointment_id,
        lambda a: f"Booking {a.code} was cancelled. The time is free again.",
    )


@dashboard_bp.post("/appointments/<int:appointment_id>/complete")
@login_required
def complete_appointment(appointment_id):
    return _run_action(
        lambda a: scheduling.complete(a, current_user),
        appointment_id,
        lambda a: f"{a.service.name} with {a.customer.name} marked as done.",
    )


@dashboard_bp.post("/appointments/<int:appointment_id>/no-show")
@login_required
def no_show_appointment(appointment_id):
    return _run_action(
        lambda a: scheduling.mark_no_show(a, current_user),
        appointment_id,
        lambda a: f"{a.customer.name} was marked as absent.",
    )


# --- Notifications inbox ----------------------------------------------------------------

@dashboard_bp.get("/notifications")
@login_required
def inbox():
    items = list(current_user.notifications)
    unread_ids = {n.id for n in items if n.read_at is None}
    for n in items:
        if n.read_at is None:
            n.read_at = utcnow()
    db.session.commit()
    return render_template("dashboard/inbox.html", items=items, unread_ids=unread_ids)


# --- Staff availability -----------------------------------------------------------------

def _parse_time(value):
    try:
        return time.fromisoformat(value) if value else None
    except ValueError:
        return None


@dashboard_bp.get("/staff/availability")
@role_required(User.ROLE_PROFESSIONAL)
def availability():
    profile = current_user.professional
    by_day = {day: [] for day in range(7)}
    for period in profile.working_hours:
        by_day[period.weekday].append(period)

    services_by_area = {}
    for service in Service.active_sorted():
        services_by_area.setdefault(service.area, []).append(service)

    upcoming_blocks = [b for b in profile.time_blocks if b.ends_at >= scheduling.now()]
    return render_template(
        "staff/availability.html",
        profile=profile,
        weekdays=WorkingHours.WEEKDAYS,
        by_day=by_day,
        services_by_area=services_by_area,
        blocks=upcoming_blocks,
        today=scheduling.now().date(),
    )


@dashboard_bp.post("/staff/services")
@role_required(User.ROLE_PROFESSIONAL)
def save_services():
    ids = {int(v) for v in request.form.getlist("service_ids") if v.isdigit()}
    chosen = [s for s in Service.active_sorted() if s.id in ids]
    if not chosen:
        flash("Choose at least one service you perform.", "error")
        return redirect(url_for("dashboard.availability"))
    current_user.professional.services = chosen
    db.session.commit()
    flash("Your services were saved.", "success")
    return redirect(url_for("dashboard.availability"))


@dashboard_bp.post("/staff/hours")
@role_required(User.ROLE_PROFESSIONAL)
def save_hours():
    """Each weekday has up to two periods (e.g. morning and afternoon)."""
    periods, errors = [], []
    for day, name in enumerate(WorkingHours.WEEKDAYS):
        if not request.form.get(f"works_{day}"):
            continue
        day_periods = []
        for n in (1, 2):
            start = _parse_time(request.form.get(f"start{n}_{day}"))
            end = _parse_time(request.form.get(f"end{n}_{day}"))
            if start is None and end is None:
                continue
            if start is None or end is None or start >= end:
                errors.append(f"{name}: each period needs a start time before its end time.")
                continue
            day_periods.append((start, end))
        day_periods.sort()
        if len(day_periods) == 2 and day_periods[0][1] > day_periods[1][0]:
            errors.append(f"{name}: the two periods overlap.")
        if not day_periods:
            errors.append(f"{name}: add the hours or untick the day.")
        periods += [WorkingHours(weekday=day, start=s, end=e) for s, e in day_periods]

    if errors:
        for message in errors:
            flash(message, "error")
        return redirect(url_for("dashboard.availability"))

    current_user.professional.working_hours = periods
    db.session.commit()
    flash("Your working hours were saved. Existing bookings were kept.", "success")
    return redirect(url_for("dashboard.availability"))


@dashboard_bp.post("/staff/blocks")
@role_required(User.ROLE_PROFESSIONAL)
def add_block():
    day = scheduling.parse_day(request.form.get("day"))
    whole_day = bool(request.form.get("whole_day"))
    start = time.min if whole_day else _parse_time(request.form.get("start"))
    end = None if whole_day else _parse_time(request.form.get("end"))

    if day is None or start is None or (not whole_day and (end is None or start >= end)):
        flash("Choose a day and a start time before the end time.", "error")
        return redirect(url_for("dashboard.availability"))
    if day < scheduling.now().date():
        flash("You cannot block a day in the past.", "error")
        return redirect(url_for("dashboard.availability"))

    starts_at = datetime.combine(day, start)
    ends_at = datetime.combine(day + timedelta(days=1), time.min) if whole_day else datetime.combine(day, end)
    profile = current_user.professional
    profile.time_blocks.append(
        TimeBlock(starts_at=starts_at, ends_at=ends_at, reason=request.form.get("reason", "").strip()[:120])
    )
    db.session.commit()

    clashes = [
        a for a in profile.appointments
        if a.is_active and a.starts_at < ends_at and a.ends_at > starts_at
    ]
    if clashes:
        flash(
            f"Time blocked, but you already have {len(clashes)} booking(s) in that period. "
            "Cancel them on My schedule if you will not attend.",
            "error",
        )
    else:
        flash("Time blocked. Customers will not see it as free.", "success")
    return redirect(url_for("dashboard.availability"))


@dashboard_bp.post("/staff/blocks/<int:block_id>/delete")
@role_required(User.ROLE_PROFESSIONAL)
def delete_block(block_id):
    block = db.session.get(TimeBlock, block_id)
    if block is None or block.professional_id != current_user.professional.id:
        abort(404)
    db.session.delete(block)
    db.session.commit()
    flash("Block removed.", "info")
    return redirect(url_for("dashboard.availability"))
