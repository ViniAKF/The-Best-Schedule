"""Sprint 4: bookings made by the salon for walk-in customers, and the reports."""
import csv
import io
from datetime import date, datetime

import pytest

from app import scheduling
from app.extensions import db
from app.models import Appointment, User
from app.reports import build_report
from tests.conftest import service

ADMIN = ("admin@thebestschedule.com", "admin123")


def confirm_url(service_id, professional_id, slot):
    return f"/admin/bookings/new/confirm?service={service_id}&professional={professional_id}&slot={slot}"


def test_new_booking_page_lists_free_times_without_notice(client, login, people, clock):
    clock.set(datetime(2030, 1, 7, 9, 10))
    login(*ADMIN)
    haircut = service("Men's haircut")
    page = client.get(f"/admin/bookings/new?service={haircut.id}&professional={people.pedro.id}&day=2030-01-07")
    html = page.get_data(as_text=True)
    assert ">09:30<" in html  # only 20 minutes away: fine at the salon, not online
    assert ">09:00<" not in html


def test_admin_books_walk_in_without_email(client, login, people, clock):
    clock.set(datetime(2030, 1, 7, 9, 10))
    login(*ADMIN)
    haircut = service("Men's haircut")
    response = client.post(
        "/admin/bookings/new/confirm",
        data={"service": haircut.id, "professional": people.pedro.id, "slot": "2030-01-07T09:30",
              "name": "Carla Dias", "phone": "(11) 91234-5678", "notes": "Walk-in"},
    )
    assert response.status_code == 302
    appointment = db.session.execute(db.select(Appointment)).scalar_one()
    assert appointment.customer.name == "Carla Dias"
    assert not appointment.customer.has_real_email
    assert appointment.booked_by_staff and appointment.created_by.is_admin
    assert "Booked at the salon" in appointment.history[0].note


def test_admin_books_for_existing_customer(client, login, people):
    login(*ADMIN)
    haircut = service("Men's haircut")
    client.post("/admin/bookings/new/confirm",
                data={"service": haircut.id, "professional": people.bruno.id, "slot": "2030-01-07T10:00",
                      "customer_id": str(people.joao.id)})
    appointment = db.session.execute(db.select(Appointment)).scalar_one()
    assert appointment.customer == people.joao


def test_walk_in_form_errors_do_not_create_customers(client, login, people):
    login(*ADMIN)
    haircut = service("Men's haircut")
    scheduling.book(people.maria, people.pedro, haircut, datetime(2030, 1, 7, 10, 0))
    response = client.post("/admin/bookings/new/confirm",
                           data={"service": haircut.id, "professional": people.pedro.id, "slot": "2030-01-07T10:00",
                                 "name": "Carla Dias", "phone": "119999"})
    assert response.status_code == 400
    assert "no longer free" in response.get_data(as_text=True)
    assert db.session.execute(db.select(User).filter_by(name="Carla Dias")).first() is None

    response = client.post("/admin/bookings/new/confirm",
                           data={"service": haircut.id, "professional": people.pedro.id, "slot": "2030-01-07T11:00"})
    assert "name and phone" in response.get_data(as_text=True)


def test_only_admin_books_for_others(client, login, people):
    login("maria@example.com")
    assert client.get("/admin/bookings/new").status_code == 403
    assert client.get(confirm_url(1, people.pedro.id, "2030-01-07T10:00")).status_code == 403
    with pytest.raises(scheduling.BookingError):
        scheduling.book(people.joao, people.pedro, service("Men's haircut"), datetime(2030, 1, 7, 10), by=people.maria)


def _sample(people, clock):
    haircut, beard = service("Men's haircut"), service("Beard trim")
    a1 = scheduling.book(people.maria, people.pedro, haircut, datetime(2030, 1, 7, 9, 0))
    a2 = scheduling.book(people.joao, people.bruno, beard, datetime(2030, 1, 7, 9, 0))
    a3 = scheduling.book(people.maria, people.bruno, haircut, datetime(2030, 1, 8, 10, 0))
    scheduling.book(people.joao, people.pedro, haircut, datetime(2030, 1, 8, 15, 0))
    scheduling.cancel(a3, people.maria)
    clock.set(datetime(2030, 1, 7, 9, 45))
    scheduling.complete(a1, people.pedro.user)
    scheduling.mark_no_show(a2, people.bruno.user)


def test_report_numbers(people, clock):
    _sample(people, clock)
    appointments = db.session.execute(db.select(Appointment)).scalars().all()
    r = build_report(appointments, date(2030, 1, 7), date(2030, 1, 8), [people.pedro, people.bruno])
    assert r["total"] == 4
    assert r["status"]["completed"] == 1 and r["status"]["no_show"] == 1 and r["status"]["cancelled"] == 1
    assert r["revenue_done"] == service("Men's haircut").price
    assert r["revenue_expected"] == service("Men's haircut").price  # the one still confirmed
    assert r["cancel_rate"] == 25 and r["no_show_rate"] == 50
    pedro = next(row for row in r["team"] if row["professional"] == people.pedro)
    assert pedro["bookings"] == 2 and pedro["completed"] == 1
    # 2 days x 8 working hours = 960 min; 2 x 30 min booked = 60 min -> 6%
    assert pedro["occupancy"] == 6


def test_reports_page_and_csv(client, login, people, clock):
    _sample(people, clock)
    login(*ADMIN)
    page = client.get("/admin/reports?start=2030-01-07&end=2030-01-08").get_data(as_text=True)
    assert "Most booked services" in page and "Pedro Alves" in page
    response = client.get("/admin/reports/bookings.csv?start=2030-01-07&end=2030-01-08")
    rows = list(csv.reader(io.StringIO(response.get_data(as_text=True))))
    assert rows[0][0] == "code" and len(rows) == 5
