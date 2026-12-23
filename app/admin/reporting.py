"""Admin: reports and CSV export."""
import csv
import io
from datetime import datetime, timedelta

from flask import Response, render_template, request

from app import scheduling
from app.access import role_required
from app.admin import admin_bp
from app.extensions import db
from app.models import Appointment, Professional, User
from app.reports import build_report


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
