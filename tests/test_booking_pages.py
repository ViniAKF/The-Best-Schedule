"""The booking pages, staff availability and admin pages, through the browser routes."""
from datetime import datetime

from app.extensions import db
from app.models import Appointment, Service, TimeBlock
from tests.conftest import service

SLOT = "2030-01-07T09:00"


def confirm_url(service_id, professional_id, slot=SLOT):
    return f"/book/confirm?service={service_id}&professional={professional_id}&slot={slot}"


def test_catalog_search_and_not_found_message(client):
    page = client.get("/book/?q=corte").get_data(as_text=True)
    assert "Men&#39;s haircut" in page
    page = client.get("/book/?q=tattoo").get_data(as_text=True)
    assert "we don't offer" in page


def test_choose_professional_flow(client, people):
    haircut = service("Men's haircut")
    page = client.get(f"/book/{haircut.id}/professional").get_data(as_text=True)
    assert "Pedro Alves" in page and "Bruno Ferreira" in page

    page = client.get(f"/book/{haircut.id}/professional/{people.bruno.id}").get_data(as_text=True)
    assert confirm_url(haircut.id, people.bruno.id).replace("&", "&amp;") in page


def test_choose_time_flow_shows_who_is_free(client, people):
    haircut = service("Men's haircut")
    page = client.get(f"/book/{haircut.id}/time?day=2030-01-07&slot={SLOT}").get_data(as_text=True)
    assert "Free at 09:00" in page
    assert "Pedro Alves" in page and "Bruno Ferreira" in page


def test_professional_page_404_for_wrong_service(client, people):
    women = service("Women's haircut")
    assert client.get(f"/book/{women.id}/professional/{people.bruno.id}").status_code == 404


def test_visitor_must_log_in_to_confirm(client, people):
    url = confirm_url(service("Men's haircut").id, people.pedro.id)
    response = client.get(url)
    assert response.status_code == 302 and "/login" in response.headers["Location"]


def test_customer_books_and_sees_confirmation(client, login, people):
    haircut = service("Men's haircut")
    login("maria@example.com")
    assert "Review your booking" in client.get(confirm_url(haircut.id, people.pedro.id)).get_data(as_text=True)

    response = client.post(
        "/book/confirm", data={"service": haircut.id, "professional": people.pedro.id, "slot": SLOT}
    )
    assert response.status_code == 302
    page = client.get(response.headers["Location"]).get_data(as_text=True)
    assert "Booking confirmed" in page

    appointment = db.session.execute(db.select(Appointment)).scalar_one()
    assert appointment.customer == people.maria and appointment.starts_at == datetime(2030, 1, 7, 9)


def test_slot_taken_meanwhile_shows_message(client, login, people):
    haircut = service("Men's haircut")
    data = {"service": haircut.id, "professional": people.pedro.id, "slot": SLOT}
    login("maria@example.com")
    client.post("/book/confirm", data=data)
    login("joao@example.com")
    page = client.post("/book/confirm", data=data, follow_redirects=True).get_data(as_text=True)
    assert "no longer free" in page


def test_staff_cannot_book(client, login, people):
    login("bruno@example.com")
    assert client.get(confirm_url(service("Men's haircut").id, people.pedro.id)).status_code == 403


def test_customer_cancels_from_dashboard(client, login, people):
    from app import scheduling

    appointment = scheduling.book(people.maria, people.pedro, service("Men's haircut"), datetime(2030, 1, 7, 15))
    login("maria@example.com")
    client.post(f"/dashboard/appointments/{appointment.id}/cancel", data={"back": "/dashboard/customer"})
    db.session.refresh(appointment)
    assert appointment.status == Appointment.STATUS_CANCELLED


def test_staff_saves_working_hours(client, login, people):
    login("pedro@example.com")
    form = {"works_1": "on", "start1_1": "10:00", "end1_1": "14:00", "start2_1": "15:00", "end2_1": "19:00"}
    client.post("/dashboard/staff/hours", data=form)
    db.session.refresh(people.pedro)
    hours = [(h.weekday, h.start.strftime("%H:%M"), h.end.strftime("%H:%M")) for h in people.pedro.working_hours]
    assert hours == [(1, "10:00", "14:00"), (1, "15:00", "19:00")]


def test_staff_hours_reject_overlapping_periods(client, login, people):
    login("pedro@example.com")
    form = {"works_0": "on", "start1_0": "09:00", "end1_0": "13:00", "start2_0": "12:00", "end2_0": "18:00"}
    page = client.post("/dashboard/staff/hours", data=form, follow_redirects=True).get_data(as_text=True)
    assert "overlap" in page
    db.session.refresh(people.pedro)
    assert len(people.pedro.working_hours) == 12  # unchanged


def test_staff_updates_services_and_blocks_a_day(client, login, people):
    login("bruno@example.com")
    beard = service("Beard trim")
    client.post("/dashboard/staff/services", data={"service_ids": [str(beard.id)]})
    client.post("/dashboard/staff/blocks", data={"day": "2030-01-08", "whole_day": "on", "reason": "Course"})
    db.session.refresh(people.bruno)
    assert people.bruno.services == [beard]
    block = db.session.execute(db.select(TimeBlock)).scalar_one()
    assert block.starts_at == datetime(2030, 1, 8) and block.ends_at == datetime(2030, 1, 9)


def test_staff_availability_page_loads(client, login):
    login("pedro@example.com")
    page = client.get("/dashboard/staff/availability").get_data(as_text=True)
    assert "Working hours" in page and "Services I perform" in page


def test_admin_creates_and_deactivates_service(client, login):
    login("admin@thebestschedule.com", "admin123")
    hair = service("Blow-dry").area
    form = {"name": "Hair botox", "area_id": str(hair.id), "duration_min": "90", "price": "199,90",
            "description": "Smoothing treatment", "keywords": "botox", "active": "on"}
    assert client.post("/admin/services/new", data=form).status_code == 302
    created = service("Hair botox")
    assert str(created.price) == "199.90"
    ticket = '<span class="ticket-name">Hair botox</span>'
    assert ticket in client.get("/book/").get_data(as_text=True)

    form.pop("active")
    client.post(f"/admin/services/{created.id}/edit", data=form)
    assert ticket not in client.get("/book/").get_data(as_text=True)


def test_admin_service_validation(client, login):
    login("admin@thebestschedule.com", "admin123")
    response = client.post("/admin/services/new", data={"name": "Manicure", "duration_min": "7", "price": "abc"})
    page = response.get_data(as_text=True)
    assert response.status_code == 400
    assert "already a service" in page and "Choose an area" in page and "Enter a price" in page


def test_admin_bookings_page(client, login, people):
    from app import scheduling

    scheduling.book(people.maria, people.pedro, service("Men's haircut"), datetime(2030, 1, 7, 9))
    login("admin@thebestschedule.com", "admin123")
    page = client.get("/admin/bookings?day=2030-01-07").get_data(as_text=True)
    assert "Maria Souza" in page and "Pedro Alves" in page


def test_new_staff_gets_default_services_and_hours(client, app):
    nails = service("Manicure").area
    form = {"name": "Lia Rocha", "email": "lia@example.com", "phone": "1199999", "password": "password123",
            "password_confirm": "password123", "area_id": str(nails.id), "job_title": "Manicurist"}
    client.post("/register/staff", data=form)
    from app.models import User

    pro = User.find_by_email("lia@example.com").professional
    assert {s.area.name for s in pro.services} == {"Nails"}
    assert len(pro.working_hours) == 12


def test_inactive_service_cannot_be_booked(client, login, people):
    haircut = service("Men's haircut")
    haircut.active = False
    db.session.commit()
    assert client.get(f"/book/{haircut.id}").status_code == 404
    assert Service.active_sorted().count(haircut) == 0
