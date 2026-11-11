from flask import abort, flash, redirect, render_template, url_for

from app.access import role_required
from app.admin import admin_bp
from app.extensions import db
from app.models import Appointment, Professional, User


@admin_bp.get("/")
@role_required(User.ROLE_ADMIN)
def overview():
    customers = db.session.scalar(
        db.select(db.func.count(User.id)).where(User.role == User.ROLE_CUSTOMER)
    )
    bookings = db.session.scalar(db.select(db.func.count(Appointment.id)))
    return render_template(
        "admin/overview.html",
        pending=Professional.pending(),
        team=Professional.bookable(),
        customers=customers,
        bookings=bookings,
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
