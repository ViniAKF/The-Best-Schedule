"""Sprint 4: JSON API."""
from datetime import datetime

from app import scheduling
from tests.conftest import PASSWORD, service


def api_login(client, email, password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_catalog_endpoints(client):
    areas = client.get("/api/areas").get_json()["areas"]
    assert {a["name"] for a in areas} >= {"Hair", "Barber"}
    found = client.get("/api/services?q=corte").get_json()
    assert "Men's haircut" in {s["name"] for s in found["services"]}
    typo = client.get("/api/services?q=masage").get_json()
    assert typo["services"] == [] and typo["did_you_mean"] == "massage"


def test_professionals_and_slots(client, people):
    haircut = service("Men's haircut")
    pros = client.get(f"/api/professionals?service_id={haircut.id}").get_json()["professionals"]
    assert {p["name"] for p in pros} == {"Pedro Alves", "Bruno Ferreira"}

    slots = client.get(f"/api/professionals/{people.pedro.id}/slots?service_id={haircut.id}&date=2030-01-07").get_json()
    assert slots["slots"][0] == "09:00"
    by_time = client.get(f"/api/slots?service_id={haircut.id}&date=2030-01-07").get_json()["slots"]
    assert set(by_time[0]["professional_ids"]) == {people.pedro.id, people.bruno.id}


def test_missing_parameters_and_unknown_routes_answer_json(client):
    response = client.get("/api/slots?service_id=1")
    assert response.status_code == 400 and "date" in response.get_json()["error"]
    response = client.get("/api/nothing-here")
    assert response.status_code == 404 and response.is_json


def test_login_required(client):
    response = client.get("/api/appointments")
    assert response.status_code == 401 and response.is_json
    assert api_login(client, "maria@example.com", "wrong").status_code == 401


def test_customer_books_lists_and_cancels(client, people):
    api_login(client, "maria@example.com")
    haircut = service("Men's haircut")
    body = {"service_id": haircut.id, "professional_id": people.pedro.id, "starts_at": "2030-01-07T15:00"}
    created = client.post("/api/appointments", json=body)
    assert created.status_code == 201
    appointment = created.get_json()["appointment"]
    assert appointment["status"] == "confirmed" and appointment["can_cancel"] is True

    assert client.post("/api/appointments", json=body).status_code == 409  # same time again

    listed = client.get("/api/appointments").get_json()["appointments"]
    assert [a["code"] for a in listed] == [appointment["code"]]

    cancelled = client.patch(f"/api/appointments/{appointment['id']}/cancel", json={"reason": "Sick"})
    assert cancelled.get_json()["appointment"]["status"] == "cancelled"
    assert cancelled.get_json()["appointment"]["history"][-1]["note"] == "Sick"


def test_other_users_cannot_see_the_booking(client, people):
    appointment = scheduling.book(people.maria, people.pedro, service("Men's haircut"), datetime(2030, 1, 7, 15))
    api_login(client, "joao@example.com")
    assert client.get(f"/api/appointments/{appointment.id}").status_code == 404
    assert client.patch(f"/api/appointments/{appointment.id}/cancel").status_code == 404


def test_professional_sees_schedule_and_marks_done(client, people, clock):
    appointment = scheduling.book(people.maria, people.pedro, service("Men's haircut"), datetime(2030, 1, 7, 9))
    api_login(client, "pedro@example.com")
    listed = client.get("/api/appointments?date=2030-01-07").get_json()["appointments"]
    assert listed[0]["customer"]["name"] == "Maria Souza"

    assert client.patch(f"/api/appointments/{appointment.id}/status", json={"status": "completed"}).status_code == 409
    clock.set(datetime(2030, 1, 7, 9, 30))
    done = client.patch(f"/api/appointments/{appointment.id}/status", json={"status": "completed"})
    assert done.get_json()["appointment"]["status"] == "completed"


def test_customer_cannot_change_status_or_professional_book(client, people):
    appointment = scheduling.book(people.maria, people.pedro, service("Men's haircut"), datetime(2030, 1, 7, 9))
    api_login(client, "maria@example.com")
    assert client.patch(f"/api/appointments/{appointment.id}/status", json={"status": "completed"}).status_code == 403
    api_login(client, "pedro@example.com")
    body = {"service_id": service("Men's haircut").id, "professional_id": people.bruno.id, "starts_at": "2030-01-07T10:00"}
    assert client.post("/api/appointments", json=body).status_code == 403


def test_register_through_the_api(client):
    response = client.post("/api/auth/register",
                           json={"name": "Rita Gomes", "email": "rita@example.com", "password": "password123"})
    assert response.status_code == 201
    assert client.get("/api/me").get_json()["user"]["role"] == "customer"
    bad = client.post("/api/auth/register", json={"name": "R", "email": "x", "password": "1"})
    assert bad.status_code == 400 and set(bad.get_json()["fields"]) == {"name", "email", "password"}
