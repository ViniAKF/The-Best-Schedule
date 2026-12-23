import csv
import io
import secrets
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from flask import Response, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import notifications, scheduling
from app.access import role_required
from app.admin import admin_bp
from app.extensions import db
from app.models import Appointment, Area, Professional, Service, User
from app.reports import build_report


@admin_bp.get("/")
@role_required(User.ROLE_ADMIN)
def overview():
    customers = db.session.scalar(
        db.select(db.func.count(User.id)).where(User.role == User.ROLE_CUSTOMER)
    )
    upcoming = db.session.scalar(
        db.select(db.func.count(Appointment.id)).where(
            Appointment.starts_at >= scheduling.now(),
            Appointment.status == Appointment.STATUS_CONFIRMED,
        )
    )
    services_count = db.session.scalar(
        db.select(db.func.count(Service.id)).where(Service.active.is_(True))
    )
    return render_template(
        "admin/overview.html",
        pending=Professional.pending(),
        team=Professional.bookable(),
        customers=customers,
        upcoming=upcoming,
        services_count=services_count,
    )


def _get_professional(professional_id):
    professional = db.session.get(Professional, professional_id)
    if professional is None:
        abort(404)
    return professional


@admin_bp.post("/staff/<int:professional_id>/approve")
@role_required(User.ROLE_ADMIN)
def approve_staff(professional_id):
    professional = _get_professional(professional_id)
    professional.approved = True
    notifications.staff_approved(professional)
    db.session.commit()
    flash(f"{professional.name} is now visible to customers.", "success")
    return redirect(url_for("admin.overview"))


@admin_bp.post("/staff/<int:professional_id>/reject")
@role_required(User.ROLE_ADMIN)
def reject_staff(professional_id):
    """Removes a staff sign-up that the salon does not recognize."""
    professional = _get_professional(professional_id)
    if professional.approved:
        abort(400)
    name, user = professional.name, professional.user
    db.session.delete(professional)
    db.session.delete(user)
    db.session.commit()
    flash(f"The sign-up from {name} was rejected.", "info")
    return redirect(url_for("admin.overview"))


# --- Services catalog -------------------------------------------------------------------

def _validate_service(form, service=None):
    errors, data = {}, {}
    data["name"] = form.get("name", "").strip()
    if len(data["name"]) < 2:
        errors["name"] = "Enter the service name."
    else:
        existing = db.session.execute(
            db.select(Service).filter(db.func.lower(Service.name) == data["name"].lower())
        ).scalar_one_or_none()
        if existing and existing is not service:
            errors["name"] = "There is already a service with this name."

    area_id = form.get("area_id", "")
    data["area"] = db.session.get(Area, int(area_id)) if area_id.isdigit() else None
    if data["area"] is None:
        errors["area_id"] = "Choose an area."

    try:
        data["duration_min"] = int(form.get("duration_min", ""))
        if not 10 <= data["duration_min"] <= 480 or data["duration_min"] % 5:
            raise ValueError
    except ValueError:
        errors["duration_min"] = "Duration in minutes, between 10 and 480, in steps of 5."

    try:
        data["price"] = Decimal(form.get("price", "").replace(",", "."))
        if data["price"] < 0:
            raise InvalidOperation
    except InvalidOperation:
        errors["price"] = "Enter a price like 50 or 49.90."

    data["description"] = form.get("description", "").strip()[:255]
    data["keywords"] = form.get("keywords", "").strip()[:255]
    data["active"] = bool(form.get("active"))
    return data, errors


@admin_bp.get("/services")
@role_required(User.ROLE_ADMIN)
def services():
    return render_template("admin/services.html", areas=Area.all_sorted())


@admin_bp.route("/services/new", methods=["GET", "POST"])
@admin_bp.route("/services/<int:service_id>/edit", methods=["GET", "POST"])
@role_required(User.ROLE_ADMIN)
def edit_service(service_id=None):
    service = db.session.get(Service, service_id) if service_id else None
    if service_id and service is None:
        abort(404)

    if request.method == "GET":
        form = {"active": True}
        if service:
            form = {
                "name": service.name, "area_id": str(service.area_id), "duration_min": service.duration_min,
                "price": f"{service.price:.2f}", "description": service.description,
                "keywords": service.keywords, "active": service.active,
            }
        return render_template("admin/service_form.html", service=service, form=form, errors={}, areas=Area.all_sorted())

    data, errors = _validate_service(request.form, service)
    if errors:
        return render_template(
            "admin/service_form.html", service=service, form=request.form, errors=errors, areas=Area.all_sorted()
        ), 400

    if service is None:
        service = Service()
        db.session.add(service)
    for field, value in data.items():
        setattr(service, field, value)
    db.session.commit()
    flash(f"Service \"{service.name}\" saved.", "success")
    return redirect(url_for("admin.services"))


# --- All bookings -----------------------------------------------------------------------

@admin_bp.get("/bookings")
@role_required(User.ROLE_ADMIN)
def bookings():
    day = scheduling.parse_day(request.args.get("day")) or scheduling.now().date()
    start = datetime.combine(day, datetime.min.time())
    appointments = db.session.execute(
        db.select(Appointment)
        .where(Appointment.starts_at >= start, Appointment.starts_at < start + timedelta(days=1))
        .order_by(Appointment.starts_at)
    ).scalars().all()
    return render_template(
        "admin/bookings.html",
        day=day,
        previous_day=day - timedelta(days=1),
        next_day=day + timedelta(days=1),
        appointments=appointments,
    )


# --- Booking for walk-in and phone customers -------------------------------------------

@admin_bp.get("/bookings/new")
@role_required(User.ROLE_ADMIN)
def new_booking():
    """Pick service, professional and day; the page then shows the free times (no minimum notice)."""
    services_list = Service.active_sorted()
    service = db.session.get(Service, request.args.get("service", type=int) or 0)
    professionals = service.bookable_professionals if service and service.active else []
    professional = db.session.get(Professional, request.args.get("professional", type=int) or 0)
    if professional not in professionals:
        professional = None
    days = scheduling.bookable_days()[:15]
    day = scheduling.parse_day(request.args.get("day"))
    if day not in days:
        # Start on the first day that still has free time (today may already be over)
        day = next(
            (d for d in days if professional and scheduling.free_slots(professional, service, d, staff=True)),
            days[0],
        )
    slots = scheduling.free_slots(professional, service, day, staff=True) if professional else []
    return render_template(
        "admin/new_booking.html", services=services_list, service=service, professionals=professionals,
        professional=professional, days=days, day=day, slots=slots,
    )


def _customer_from_form(form):
    """Use an existing customer (by email or phone) or register the walk-in customer."""
    existing_id = form.get("customer_id", "")
    if existing_id.isdigit():
        customer = db.session.get(User, int(existing_id))
        return (customer, None) if customer and customer.is_customer else (None, "Choose a customer.")

    name = form.get("name", "").strip()
    phone = form.get("phone", "").strip()
    email = User.normalize_email(form.get("email"))
    if len(name) < 2 or not phone:
        return None, "Enter the customer's name and phone, or pick an existing customer."
    if email:
        if User.find_by_email(email):
            return None, "There is already an account with this email. Pick it from the list."
    else:
        email = f"walkin-{secrets.token_hex(4)}@{User.WALK_IN_DOMAIN}"
    customer = User(name=name, phone=phone, email=email, role=User.ROLE_CUSTOMER)
    customer.set_password(secrets.token_urlsafe(16))  # they can ask the salon to reset it later
    db.session.add(customer)
    return customer, None


@admin_bp.route("/bookings/new/confirm", methods=["GET", "POST"])
@role_required(User.ROLE_ADMIN)
def confirm_new_booking():
    values = request.form if request.method == "POST" else request.args
    service = db.session.get(Service, values.get("service", type=int) or 0)
    professional = db.session.get(Professional, values.get("professional", type=int) or 0)
    starts_at = scheduling.parse_slot(values.get("slot"))
    if service is None or professional is None or starts_at is None:
        abort(400)

    customers = db.session.execute(
        db.select(User).where(User.role == User.ROLE_CUSTOMER).order_by(User.name)
    ).scalars().all()
    context = dict(service=service, professional=professional, starts_at=starts_at, customers=customers)

    if request.method == "GET":
        return render_template("admin/confirm_booking.html", form={}, error=None, **context)

    customer, error = _customer_from_form(request.form)
    if error is None:
        try:
            appointment = scheduling.book(
                customer, professional, service, starts_at, by=current_user,
                notes=request.form.get("notes", "").strip(),
            )
        except scheduling.BookingError as booking_error:
            db.session.rollback()
            error = str(booking_error)
    if error:
        return render_template("admin/confirm_booking.html", form=request.form, error=error, **context), 400

    flash(f"Booked {service.name} for {customer.name} on {starts_at:%b %d at %H:%M} (code {appointment.code}).", "success")
    return redirect(url_for("admin.bookings", day=starts_at.date().isoformat()))


# --- Reports ----------------------------------------------------------------------------

def _report_period():
    today = scheduling.now().date()
    start = scheduling.parse_day(request.args.get("start")) or today - timedelta(days=29)
    end = scheduling.parse_day(request.args.get("end")) or today
    if end < start:
        start, end = end, start
    return start, end


def _appointments_between(start, end):
    return db.session.execute(
        db.select(Appointment)
        .where(
            Appointment.starts_at >= datetime.combine(start, datetime.min.time()),
            Appointment.starts_at < datetime.combine(end + timedelta(days=1), datetime.min.time()),
        )
        .order_by(Appointment.starts_at)
    ).scalars().all()


@admin_bp.get("/reports")
@role_required(User.ROLE_ADMIN)
def reports():
    start, end = _report_period()
    appointments = _appointments_between(start, end)
    report = build_report(appointments, start, end, Professional.bookable())
    return render_template("admin/reports.html", start=start, end=end, r=report)


@admin_bp.get("/reports/bookings.csv")
@role_required(User.ROLE_ADMIN)
def reports_csv():
    start, end = _report_period()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["code", "date", "start", "end", "service", "area", "professional", "customer",
                     "status", "price", "booked_by"])
    for a in _appointments_between(start, end):
        writer.writerow([
            a.code, a.starts_at.date().isoformat(), f"{a.starts_at:%H:%M}", f"{a.ends_at:%H:%M}",
            a.service.name, a.service.area.name, a.professional.name, a.customer.name, a.status,
            f"{a.price:.2f}", "salon" if a.booked_by_staff else "online",
        ])
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=bookings-{start}-to-{end}.csv"},
    )
