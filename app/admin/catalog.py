"""Admin: the services catalog."""
from decimal import Decimal, InvalidOperation

from flask import abort, flash, redirect, render_template, request, url_for

from app.access import role_required
from app.admin import admin_bp
from app.extensions import db
from app.models import Area, Service, User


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
