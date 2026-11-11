from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from flask import abort, flash, redirect, render_template, request, url_for

from app import scheduling
from app.access import role_required
from app.admin import admin_bp
from app.extensions import db
from app.models import Appointment, Area, Professional, Service, User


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
