"""Admin overview and team management."""
from flask import abort, flash, redirect, render_template, request, url_for

from app import notifications, scheduling, security
from app.access import role_required
from app.admin import admin_bp
from app.extensions import db
from app.models import Appointment, Professional, Service, User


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


# --- People: team and customers ---------------------------------------------------------

def _future_bookings(professional):
    now = scheduling.now()
    return [a for a in professional.appointments if a.is_active and a.starts_at >= now]


@admin_bp.get("/people")
@role_required(User.ROLE_ADMIN)
def people():
    team = db.session.execute(
        db.select(Professional).where(Professional.approved.is_(True)).join(Professional.user).order_by(User.name)
    ).scalars().all()
    customers = db.session.execute(
        db.select(User).where(User.role == User.ROLE_CUSTOMER).order_by(User.name)
    ).scalars().all()
    query = request.args.get("q", "").strip().lower()
    if query:
        customers = [c for c in customers if query in c.name.lower() or query in (c.phone or "") or query in c.email]
    return render_template(
        "admin/people.html", team=team, customers=customers, query=query,
        future={p.id: len(_future_bookings(p)) for p in team},
    )


@admin_bp.post("/staff/<int:professional_id>/active")
@role_required(User.ROLE_ADMIN)
def toggle_staff(professional_id):
    """Deactivate a professional who left or is on leave (hidden from customers), or bring them back."""
    professional = _get_professional(professional_id)
    professional.active = not professional.active
    db.session.commit()
    if professional.active:
        flash(f"{professional.name} is active again and visible to customers.", "success")
    else:
        pending = len(_future_bookings(professional))
        message = f"{professional.name} is now hidden from customers."
        if pending:
            message += f" They still have {pending} upcoming booking(s): cancel or move them on the Bookings page."
        flash(message, "info" if not pending else "error")
    return redirect(url_for("admin.people"))


@admin_bp.post("/people/<int:user_id>/reset-link")
@role_required(User.ROLE_ADMIN)
def reset_link(user_id):
    """For customers without email (walk-ins): the reception gives them this link to choose a password."""
    user = db.session.get(User, user_id)
    if user is None or user.is_admin:
        abort(404)
    link = url_for("auth.reset_password", token=security.make_reset_token(user), _external=True)
    return render_template("admin/reset_link.html", person=user, link=link)
