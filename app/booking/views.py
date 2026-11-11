"""Customer booking flow.

1. /book                       pick a service (search bar or tickets by area)
2. /book/<service>             choose "by professional" or "by time"
3a. /book/<service>/professional[/<pro>]  pick professional, then a day and a free time
3b. /book/<service>/time        pick a day and a time, then one of the free professionals
4. /book/confirm               review and confirm (customers only)
"""
from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import scheduling
from app.access import role_required
from app.booking import booking_bp
from app.extensions import db
from app.models import Appointment, Area, Professional, Service, User
from app.search import search_services

DAYS_SHOWN = 14


def _service_or_404(service_id):
    service = db.session.get(Service, service_id)
    if service is None or not service.active:
        abort(404)
    return service


def _professional_for(service, professional_id):
    professional = db.session.get(Professional, professional_id)
    if professional is None or not professional.is_bookable or not professional.offers(service):
        abort(404)
    return professional


def _chosen_day(days):
    day = scheduling.parse_day(request.args.get("day"))
    if day in days:
        return day
    return days[0] if days else None


@booking_bp.get("/")
def catalog():
    query = request.args.get("q", "").strip()
    area_id = request.args.get("area", type=int)
    services = Service.active_sorted()
    if area_id:
        services = [s for s in services if s.area_id == area_id]

    results, suggestions, did_you_mean = search_services(query, services)
    # Nothing similar either: show everything we offer so the customer can still pick
    browse_all = bool(query and not results and not suggestions)
    groups = {}
    for service in services if browse_all else results:
        groups.setdefault(service.area, []).append(service)

    return render_template(
        "booking/catalog.html",
        query=query,
        area_id=area_id,
        areas=Area.all_sorted(),
        groups=groups,
        suggestions=suggestions,
        did_you_mean=did_you_mean,
        browse_all=browse_all,
    )


@booking_bp.get("/<int:service_id>")
def choose_mode(service_id):
    service = _service_or_404(service_id)
    return render_template("booking/choose_mode.html", service=service)


@booking_bp.get("/<int:service_id>/professional")
def choose_professional(service_id):
    service = _service_or_404(service_id)
    professionals = [
        (p, scheduling.days_with_slots(service, p, limit=1)) for p in service.bookable_professionals
    ]
    return render_template(
        "booking/choose_professional.html", service=service, professionals=professionals
    )


@booking_bp.get("/<int:service_id>/professional/<int:professional_id>")
def professional_slots(service_id, professional_id):
    service = _service_or_404(service_id)
    professional = _professional_for(service, professional_id)
    days = scheduling.days_with_slots(service, professional, limit=DAYS_SHOWN)
    day = _chosen_day(days)
    slots = scheduling.free_slots(professional, service, day) if day else []
    return render_template(
        "booking/professional_slots.html",
        service=service,
        professional=professional,
        days=days,
        day=day,
        slots=slots,
    )


@booking_bp.get("/<int:service_id>/time")
def choose_time(service_id):
    service = _service_or_404(service_id)
    days = scheduling.days_with_slots(service, limit=DAYS_SHOWN)
    day = _chosen_day(days)
    slots = scheduling.slots_by_time(service, day) if day else {}
    chosen = scheduling.parse_slot(request.args.get("slot"))
    free_professionals = slots.get(chosen, []) if chosen else []
    return render_template(
        "booking/choose_time.html",
        service=service,
        days=days,
        day=day,
        slots=slots,
        chosen=chosen if free_professionals else None,
        free_professionals=free_professionals,
    )


def _booking_from_request(values):
    service = _service_or_404(values.get("service", type=int) or 0)
    professional = _professional_for(service, values.get("professional", type=int) or 0)
    starts_at = scheduling.parse_slot(values.get("slot"))
    if starts_at is None:
        abort(400)
    return service, professional, starts_at


@booking_bp.route("/confirm", methods=["GET", "POST"])
@role_required(User.ROLE_CUSTOMER)
def confirm():
    values = request.form if request.method == "POST" else request.args
    service, professional, starts_at = _booking_from_request(values)
    back = url_for("booking.choose_mode", service_id=service.id)

    if request.method == "GET":
        try:
            scheduling.check_slot(current_user, professional, service, starts_at)
        except scheduling.BookingError as error:
            flash(str(error), "error")
            return redirect(back)
        return render_template(
            "booking/confirm.html", service=service, professional=professional, starts_at=starts_at
        )

    try:
        appointment = scheduling.book(current_user, professional, service, starts_at)
    except scheduling.BookingError as error:
        flash(str(error), "error")
        return redirect(back)
    return redirect(url_for("booking.confirmed", code=appointment.code))


@booking_bp.get("/confirmed/<code>")
@role_required(User.ROLE_CUSTOMER)
def confirmed(code):
    appointment = db.session.execute(
        db.select(Appointment).filter_by(code=code, customer_id=current_user.id)
    ).scalar_one_or_none()
    if appointment is None:
        abort(404)
    return render_template("booking/confirmed.html", appointment=appointment)
