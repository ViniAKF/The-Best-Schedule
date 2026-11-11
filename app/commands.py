"""Terminal commands: `flask --app app seed [--demo] [--reset]`."""
from datetime import datetime, time, timedelta
from decimal import Decimal

import click
from flask import current_app

from app import scheduling
from app.catalog_data import AREAS, DEMO_TEAM, SERVICES
from app.extensions import db
from app.models import Appointment, Area, Professional, Service, User
from app.models.availability import default_working_hours


def _ensure_catalog():
    areas = {area.name: area for area in Area.all_sorted()}
    for name, description in AREAS:
        if name not in areas:
            areas[name] = Area(name=name, description=description)
            db.session.add(areas[name])

    existing = {s.name for s in db.session.execute(db.select(Service)).scalars()}
    for area, name, minutes, price, description, keywords in SERVICES:
        if name not in existing:
            db.session.add(
                Service(
                    area=areas[area], name=name, duration_min=minutes, price=Decimal(price),
                    description=description, keywords=keywords,
                )
            )
    db.session.flush()


def _ensure_user(name, email, password, role, phone=None):
    user = User.find_by_email(email)
    if user is None:
        user = User(name=name, email=email, role=role, phone=phone)
        user.set_password(password)
        db.session.add(user)
    return user


def _next_workday(after):
    day = after + timedelta(days=1)
    while day.weekday() == 6:  # the salon is closed on Sundays
        day += timedelta(days=1)
    return day


def _create_demo_data():
    areas = {area.name: area for area in Area.all_sorted()}
    services = {s.name: s for s in db.session.execute(db.select(Service)).scalars()}

    for name, email, area, job_title, bio, offered in DEMO_TEAM:
        user = _ensure_user(name, email, "staff123", User.ROLE_PROFESSIONAL, "(11) 95555-0000")
        if user.professional is None:
            user.professional = Professional(
                area=areas[area], job_title=job_title, bio=bio, approved=True,
                services=[services[s] for s in offered], working_hours=default_working_hours(),
            )

    customer = _ensure_user(
        "Julia Costa", "julia@example.com", "customer123", User.ROLE_CUSTOMER, "(11) 98888-0000"
    )
    _ensure_user("João Silva", "joao@example.com", "customer123", User.ROLE_CUSTOMER, "(11) 97777-0000")
    db.session.flush()

    if not customer.appointments:
        day = _next_workday(scheduling.now().date())
        carlos = User.find_by_email("carlos@thebestschedule.com").professional
        ana = User.find_by_email("ana@thebestschedule.com").professional
        for professional, service, start in [
            (carlos, services["Men's haircut"], time(10, 0)),
            (carlos, services["Beard trim"], time(11, 0)),
            (ana, services["Manicure"], time(14, 30)),
        ]:
            starts_at = datetime.combine(day, start)
            db.session.add(
                Appointment(
                    customer=customer, professional=professional, service=service, price=service.price,
                    starts_at=starts_at, ends_at=starts_at + timedelta(minutes=service.duration_min),
                )
            )


@click.command("seed")
@click.option("--demo", is_flag=True, help="Also create sample staff, customers and bookings.")
@click.option("--reset", is_flag=True, help="Delete ALL data and recreate the tables first.")
def seed(demo, reset):
    """Create the salon areas, the services catalog and the administrator account."""
    if reset:
        click.confirm("This deletes every account and booking. Continue?", abort=True)
        db.drop_all()
        db.create_all()

    _ensure_catalog()
    _ensure_user(
        "Administration",
        current_app.config["ADMIN_EMAIL"],
        current_app.config["ADMIN_PASSWORD"],
        User.ROLE_ADMIN,
    )
    if demo:
        _create_demo_data()
    db.session.commit()

    click.echo(f"Catalog ready: {len(AREAS)} areas and {len(SERVICES)} services. Administrator ready.")
    if demo:
        click.echo("Demo data ready (see README for the sample logins).")
