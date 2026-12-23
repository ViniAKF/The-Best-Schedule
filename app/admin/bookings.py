"""Admin: all bookings of a day, and bookings for walk-in or phone customers."""
import secrets
from datetime import datetime, timedelta

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import scheduling
from app.access import role_required
from app.admin import admin_bp
from app.extensions import db
from app.models import Appointment, Professional, Service, User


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
