"""Terminal commands: `flask --app app seed [--demo]`."""
from datetime import date, datetime, time, timedelta

import click
from flask import current_app

from app.extensions import db
from app.models import Appointment, Area, Professional, User


def _ensure_areas():
    existing = {area.name for area in Area.all_sorted()}
    for name, description in Area.DEFAULTS:
        if name not in existing:
            db.session.add(Area(name=name, description=description))


def _ensure_user(name, email, password, role, phone=None):
    user = User.find_by_email(email)
    if user is None:
        user = User(name=name, email=email, role=role, phone=phone)
        user.set_password(password)
        db.session.add(user)
    return user


def _create_demo_data():
    areas = {area.name: area for area in Area.all_sorted()}

    barber_user = _ensure_user(
        "Carlos Mendes", "carlos@thebestschedule.com", "staff123", User.ROLE_PROFESSIONAL
    )
    nails_user = _ensure_user(
        "Ana Lima", "ana@thebestschedule.com", "staff123", User.ROLE_PROFESSIONAL
    )
    customer = _ensure_user(
        "Julia Costa", "julia@example.com", "customer123", User.ROLE_CUSTOMER, "(11) 98888-0000"
    )
    db.session.flush()

    if barber_user.professional is None:
        db.session.add(
            Professional(
                user=barber_user,
                area=areas["Barber"],
                job_title="Barber",
                bio="Classic cuts and beard design.",
                approved=True,
            )
        )
    if nails_user.professional is None:
        db.session.add(
            Professional(
                user=nails_user,
                area=areas["Nails"],
                job_title="Manicurist",
                bio="Gel nails and nail art.",
                approved=True,
            )
        )
    db.session.flush()

    if not customer.appointments:
        tomorrow = date.today() + timedelta(days=1)
        slots = [
            (barber_user.professional, "Haircut", time(10, 0), 45),
            (barber_user.professional, "Beard trim", time(11, 0), 30),
            (nails_user.professional, "Manicure", time(14, 30), 60),
        ]
        for professional, service, start, minutes in slots:
            starts_at = datetime.combine(tomorrow, start)
            db.session.add(
                Appointment(
                    customer=customer,
                    professional=professional,
                    service_name=service,
                    starts_at=starts_at,
                    ends_at=starts_at + timedelta(minutes=minutes),
                    status=Appointment.STATUS_CONFIRMED,
                )
            )


@click.command("seed")
@click.option("--demo", is_flag=True, help="Also create sample professionals, a customer and bookings.")
def seed(demo):
    """Create the salon areas and the administrator account."""
    _ensure_areas()
    _ensure_user(
        "Administration",
        current_app.config["ADMIN_EMAIL"],
        current_app.config["ADMIN_PASSWORD"],
        User.ROLE_ADMIN,
    )
    if demo:
        _create_demo_data()
    db.session.commit()

    click.echo("Areas and administrator ready.")
    if demo:
        click.echo("Demo data ready (see README for the sample logins).")
