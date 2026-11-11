from datetime import datetime
from itertools import groupby

from flask import redirect, render_template, url_for
from flask_login import current_user, login_required

from app.access import role_required
from app.dashboard import dashboard_bp
from app.models import Appointment, User


def _split_by_time(appointments):
    now = datetime.now()
    upcoming = [a for a in appointments if a.ends_at >= now and a.status != Appointment.STATUS_CANCELLED]
    past = [a for a in appointments if a not in upcoming]
    return upcoming, list(reversed(past))


def _by_day(appointments):
    return [(day, list(items)) for day, items in groupby(appointments, key=lambda a: a.starts_at.date())]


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
    upcoming, _ = _split_by_time(profile.appointments)
    return render_template("dashboard/staff.html", profile=profile, schedule=_by_day(upcoming))
