from datetime import datetime, time, timedelta
from functools import wraps

from flask import abort, jsonify, request
from flask_login import current_user, login_user, logout_user

from app import scheduling, security
from app.api import api_bp
from app.auth.forms import validate_account
from app.extensions import db
from app.models import Appointment, Area, Professional, Service, User
from app.search import search_services


# --- helpers --------------------------------------------------------------------------

def api_login_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401, "Log in first: POST /api/auth/login")
            if roles and current_user.role not in roles:
                abort(403, "Your account type cannot do this.")
            return view(*args, **kwargs)

        return wrapper

    return decorator


def _body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Send a JSON object in the request body.")
    return data


def _get(model, object_id, what):
    obj = db.session.get(model, object_id) if isinstance(object_id, int) else None
    if obj is None:
        abort(404, f"{what} not found.")
    return obj


def _int_arg(name):
    value = request.args.get(name, type=int)
    if value is None:
        abort(400, f"The query parameter '{name}' is required.")
    return value


def _day_arg():
    day = scheduling.parse_day(request.args.get("date"))
    if day is None:
        abort(400, "The query parameter 'date' is required, in the format YYYY-MM-DD.")
    return day


def user_json(user):
    return {"id": user.id, "name": user.name, "email": user.email, "phone": user.phone, "role": user.role}


def service_json(service):
    return {
        "id": service.id, "name": service.name, "area": service.area.name, "area_id": service.area_id,
        "description": service.description, "duration_min": service.duration_min,
        "price": f"{service.price:.2f}", "active": service.active,
    }


def professional_json(professional):
    return {
        "id": professional.id, "name": professional.name, "job_title": professional.job_title,
        "area": professional.area.name, "bio": professional.bio,
        "service_ids": [s.id for s in professional.services if s.active],
    }


def appointment_json(a):
    return {
        "id": a.id, "code": a.code, "status": a.status,
        "starts_at": a.starts_at.isoformat(timespec="minutes"), "ends_at": a.ends_at.isoformat(timespec="minutes"),
        "price": f"{a.price:.2f}", "notes": a.notes,
        "service": {"id": a.service_id, "name": a.service.name},
        "professional": {"id": a.professional_id, "name": a.professional.name},
        "customer": {"id": a.customer_id, "name": a.customer.name},
        "booked_at_salon": a.booked_by_staff,
        "can_cancel": scheduling.can_cancel(a, current_user),
        "history": [
            {"from": h.from_status, "to": h.to_status, "note": h.note,
             "at": h.changed_at.isoformat(timespec="seconds")}
            for h in a.history
        ],
    }


# --- auth -----------------------------------------------------------------------------

@api_bp.post("/auth/login")
def login():
    data = _body()
    email = User.normalize_email(str(data.get("email", "")))
    if security.login_locked(email):
        abort(429, security.lock_message())
    user = User.find_by_email(email)
    if not user or not user.check_password(str(data.get("password", ""))):
        security.record_failed_login(email)
        abort(401, "Wrong email or password.")
    security.clear_failed_logins(email)
    login_user(user)
    return jsonify(user=user_json(user))


@api_bp.post("/auth/logout")
@api_login_required()
def logout():
    logout_user()
    return jsonify(ok=True)


@api_bp.post("/auth/register")
def register():
    data = {k: str(v) for k, v in _body().items()}
    data.setdefault("password_confirm", data.get("password", ""))
    errors = validate_account(data)
    if errors:
        return jsonify(error="Please fix the fields.", fields=errors, status=400), 400
    user = User(name=data["name"].strip(), email=User.normalize_email(data["email"]),
                phone=data.get("phone", "").strip() or None, role=User.ROLE_CUSTOMER)
    user.set_password(data["password"])
    db.session.add(user)
    db.session.commit()
    login_user(user)
    return jsonify(user=user_json(user)), 201


@api_bp.get("/me")
@api_login_required()
def me():
    return jsonify(user=user_json(current_user))


# --- catalog --------------------------------------------------------------------------

@api_bp.get("/areas")
def areas():
    return jsonify(areas=[{"id": a.id, "name": a.name, "description": a.description} for a in Area.all_sorted()])


@api_bp.get("/services")
def services():
    items = Service.active_sorted()
    area_id = request.args.get("area_id", type=int)
    if area_id:
        items = [s for s in items if s.area_id == area_id]
    query = request.args.get("q", "")
    results, suggestions, did_you_mean = search_services(query, items)
    return jsonify(
        services=[service_json(s) for s in results],
        suggestions=[service_json(s) for s in suggestions],
        did_you_mean=did_you_mean,
    )


@api_bp.get("/professionals")
def professionals():
    service_id = request.args.get("service_id", type=int)
    if service_id:
        team = _get(Service, service_id, "Service").bookable_professionals
    else:
        team = sorted(Professional.bookable(), key=lambda p: p.name)
    return jsonify(professionals=[professional_json(p) for p in team])


# --- availability ---------------------------------------------------------------------

@api_bp.get("/professionals/<int:professional_id>/slots")
def professional_slots(professional_id):
    """Free start times of one professional: ?service_id=1&date=2026-12-01"""
    professional = _get(Professional, professional_id, "Professional")
    service = _get(Service, _int_arg("service_id"), "Service")
    day = _day_arg()
    slots = scheduling.free_slots(professional, service, day)
    return jsonify(date=day.isoformat(), slots=[s.strftime("%H:%M") for s in slots])


@api_bp.get("/slots")
def slots_by_time():
    """Who is free at each time for a service: ?service_id=1&date=2026-12-01"""
    service = _get(Service, _int_arg("service_id"), "Service")
    day = _day_arg()
    by_time = scheduling.slots_by_time(service, day)
    return jsonify(
        date=day.isoformat(),
        slots=[{"time": t.strftime("%H:%M"), "professional_ids": [p.id for p in pros]} for t, pros in by_time.items()],
    )


# --- appointments ---------------------------------------------------------------------

def _visible(appointment):
    user = current_user
    return (
        user.is_admin
        or appointment.customer_id == user.id
        or (user.is_professional and user.professional and appointment.professional_id == user.professional.id)
    )


@api_bp.get("/appointments")
@api_login_required()
def list_appointments():
    """Customers get their bookings, professionals their schedule, admins everything. ?date= filters a day."""
    query = db.select(Appointment).order_by(Appointment.starts_at)
    if current_user.is_customer:
        query = query.where(Appointment.customer_id == current_user.id)
    elif current_user.is_professional:
        query = query.where(Appointment.professional_id == current_user.professional.id)
    if request.args.get("date"):
        day = _day_arg()
        start = datetime.combine(day, time.min)
        query = query.where(Appointment.starts_at >= start, Appointment.starts_at < start + timedelta(days=1))
    return jsonify(appointments=[appointment_json(a) for a in db.session.execute(query).scalars()])


@api_bp.post("/appointments")
@api_login_required(User.ROLE_CUSTOMER)
def create_appointment():
    """{"service_id": 1, "professional_id": 2, "starts_at": "2026-12-01T10:00"}"""
    data = _body()
    service = _get(Service, data.get("service_id"), "Service")
    professional = _get(Professional, data.get("professional_id"), "Professional")
    starts_at = scheduling.parse_slot(str(data.get("starts_at", "")))
    if starts_at is None:
        abort(400, "starts_at must look like 2026-12-01T10:00.")
    try:
        appointment = scheduling.book(current_user, professional, service, starts_at, notes=str(data.get("notes", "")))
    except scheduling.BookingError as error:
        abort(409, str(error))
    return jsonify(appointment=appointment_json(appointment)), 201


@api_bp.get("/appointments/<int:appointment_id>")
@api_login_required()
def get_appointment(appointment_id):
    appointment = _get(Appointment, appointment_id, "Appointment")
    if not _visible(appointment):
        abort(404, "Appointment not found.")
    return jsonify(appointment=appointment_json(appointment))


@api_bp.patch("/appointments/<int:appointment_id>/cancel")
@api_login_required()
def cancel_appointment(appointment_id):
    appointment = _get(Appointment, appointment_id, "Appointment")
    if not _visible(appointment):
        abort(404, "Appointment not found.")
    reason = str((request.get_json(silent=True) or {}).get("reason", ""))
    try:
        scheduling.cancel(appointment, current_user, reason)
    except scheduling.BookingError as error:
        abort(409, str(error))
    return jsonify(appointment=appointment_json(appointment))


@api_bp.patch("/appointments/<int:appointment_id>/status")
@api_login_required(User.ROLE_PROFESSIONAL, User.ROLE_ADMIN)
def change_status(appointment_id):
    """{"status": "completed"} or {"status": "no_show"}"""
    appointment = _get(Appointment, appointment_id, "Appointment")
    if not _visible(appointment):
        abort(404, "Appointment not found.")
    actions = {Appointment.STATUS_COMPLETED: scheduling.complete, Appointment.STATUS_NO_SHOW: scheduling.mark_no_show}
    action = actions.get(_body().get("status"))
    if action is None:
        abort(400, "status must be 'completed' or 'no_show'. To cancel use PATCH .../cancel.")
    try:
        action(appointment, current_user)
    except scheduling.BookingError as error:
        abort(409, str(error))
    return jsonify(appointment=appointment_json(appointment))
