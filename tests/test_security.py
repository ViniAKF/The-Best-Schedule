"""Sprint 5: security (CSRF, login limit, password reset, headers), error pages, My account and People."""
import re
from datetime import date, datetime, timedelta

import pytest

from app import create_app, scheduling, security
from app.config import TestSettings
from app.extensions import db
from app.models import User
from tests.conftest import PASSWORD

ADMIN = ("admin@thebestschedule.com", "admin123")


# --- CSRF -------------------------------------------------------------------------------

class CsrfSettings(TestSettings):
    CSRF_ENABLED = True


@pytest.fixture
def csrf_client(clock):
    app = create_app(CsrfSettings)
    with app.app_context():
        app.test_cli_runner().invoke(args=["seed"])
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def _token(client, path="/login"):
    html = client.get(path).get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def test_form_without_csrf_token_is_rejected(csrf_client):
    response = csrf_client.post("/login", data={"email": ADMIN[0], "password": ADMIN[1]})
    assert response.status_code == 400
    assert "session expired" in response.get_data(as_text=True)


def test_form_with_csrf_token_works(csrf_client):
    token = _token(csrf_client)
    response = csrf_client.post("/login", data={"email": ADMIN[0], "password": ADMIN[1], "csrf_token": token})
    assert response.status_code == 302


def test_form_with_wrong_csrf_token_is_rejected(csrf_client):
    _token(csrf_client)
    response = csrf_client.post("/login", data={"email": ADMIN[0], "password": ADMIN[1], "csrf_token": "forged"})
    assert response.status_code == 400


def test_api_needs_json_when_csrf_is_on(csrf_client):
    assert csrf_client.post("/api/auth/login", data={"email": ADMIN[0], "password": ADMIN[1]}).status_code == 415
    assert csrf_client.post("/api/auth/login", json={"email": ADMIN[0], "password": ADMIN[1]}).status_code == 200


def test_every_post_form_has_a_csrf_field():
    import pathlib
    for template in pathlib.Path("app/templates").rglob("*.html"):
        html = template.read_text()
        forms = re.findall(r'<form[^>]*method="post"[^>]*>\s*(.{0,120})', html, re.S)
        for following in forms:
            assert "csrf_token" in following, f"{template} has a POST form without csrf_token"


# --- Login limit ------------------------------------------------------------------------

def test_login_is_locked_after_too_many_failures(app, client):
    for _ in range(app.config["LOGIN_MAX_ATTEMPTS"]):
        assert client.post("/login", data={"email": "maria@example.com", "password": "wrong"}).status_code == 401
    response = client.post("/login", data={"email": "maria@example.com", "password": PASSWORD})
    assert response.status_code == 429
    assert "Too many" in response.get_data(as_text=True)


def test_lock_ends_after_the_waiting_time(app, client):
    for _ in range(app.config["LOGIN_MAX_ATTEMPTS"]):
        client.post("/login", data={"email": "maria@example.com", "password": "wrong"})
    for attempt in db.session.execute(db.select(security.LoginAttempt)).scalars():
        attempt.created_at -= timedelta(minutes=app.config["LOGIN_LOCK_MINUTES"] + 1)
    db.session.commit()
    assert client.post("/login", data={"email": "maria@example.com", "password": PASSWORD}).status_code == 302


def test_successful_login_clears_failures(app, client):
    for _ in range(app.config["LOGIN_MAX_ATTEMPTS"] - 1):
        client.post("/login", data={"email": "maria@example.com", "password": "wrong"})
    assert client.post("/login", data={"email": "maria@example.com", "password": PASSWORD}).status_code == 302
    assert db.session.scalar(db.select(db.func.count(security.LoginAttempt.id))) == 0


def test_api_login_is_also_limited(app, client):
    for _ in range(app.config["LOGIN_MAX_ATTEMPTS"]):
        client.post("/api/auth/login", json={"email": "maria@example.com", "password": "wrong"})
    response = client.post("/api/auth/login", json={"email": "maria@example.com", "password": PASSWORD})
    assert response.status_code == 429
    assert "error" in response.get_json()


# --- Password reset ---------------------------------------------------------------------

def _reset_link(app, email):
    with app.test_request_context():
        return "/reset-password/" + security.make_reset_token(User.find_by_email(email))


def test_forgot_password_gives_the_same_answer_for_unknown_emails(client):
    known = client.post("/forgot-password", data={"email": "maria@example.com"}, follow_redirects=True)
    unknown = client.post("/forgot-password", data={"email": "nobody@example.com"}, follow_redirects=True)
    assert "If this email has an account" in known.get_data(as_text=True)
    assert "If this email has an account" in unknown.get_data(as_text=True)


def test_forgot_password_logs_the_link_without_mail_server(client, caplog):
    client.post("/forgot-password", data={"email": "maria@example.com"})
    assert "/reset-password/" in caplog.text


def test_reset_password_changes_the_password_and_link_works_once(app, client, login):
    link = _reset_link(app, "maria@example.com")
    assert client.get(link).status_code == 200
    response = client.post(link, data={"password": "newpass99", "password_confirm": "newpass99"})
    assert response.status_code == 302
    assert login("maria@example.com", "newpass99").status_code == 302
    # The password changed, so the same link no longer works
    again = client.post(link, data={"password": "other1234", "password_confirm": "other1234"}, follow_redirects=True)
    assert "invalid or has expired" in again.get_data(as_text=True)


def test_reset_password_rejects_weak_or_mismatched_passwords(app, client):
    link = _reset_link(app, "maria@example.com")
    assert client.post(link, data={"password": "short1", "password_confirm": "short1"}).status_code == 400
    assert client.post(link, data={"password": "onlyletters", "password_confirm": "onlyletters"}).status_code == 400
    assert client.post(link, data={"password": "newpass99", "password_confirm": "newpass98"}).status_code == 400


def test_reset_link_expires(app, client, monkeypatch):
    link = _reset_link(app, "maria@example.com")
    monkeypatch.setitem(app.config, "RESET_TOKEN_HOURS", 0)
    import time
    time.sleep(1.1)
    response = client.get(link, follow_redirects=True)
    assert "invalid or has expired" in response.get_data(as_text=True)


def test_tampered_reset_link_is_rejected(client):
    response = client.get("/reset-password/not-a-real-token", follow_redirects=True)
    assert "invalid or has expired" in response.get_data(as_text=True)


# --- Headers and error pages ------------------------------------------------------------

def test_security_headers(client):
    response = client.get("/")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "same-origin"


def test_friendly_404_page(client):
    response = client.get("/this-page-does-not-exist")
    assert response.status_code == 404
    assert "Page not found" in response.get_data(as_text=True)


def test_403_page_for_wrong_role(client, login):
    login("maria@example.com")
    response = client.get("/admin/")
    assert response.status_code == 403
    assert "403" in response.get_data(as_text=True)


def test_api_errors_stay_json(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.get_json()["error"]


# --- My account -------------------------------------------------------------------------

def test_customer_edits_details(client, login, people):
    login("maria@example.com")
    assert client.get("/account").status_code == 200
    client.post("/account", data={"name": "Maria Souza Lima", "phone": "(11) 95555-0000"})
    assert db.session.get(User, people.maria.id).name == "Maria Souza Lima"


def test_staff_edits_job_title_and_bio(client, login, people):
    login("pedro@example.com")
    client.post("/account", data={"name": "Pedro Alves", "job_title": "Senior hairdresser", "bio": "Cuts and color."})
    db.session.expire_all()
    assert people.pedro.job_title == "Senior hairdresser"
    assert people.pedro.bio == "Cuts and color."


def test_account_rejects_empty_name(client, login):
    login("maria@example.com")
    assert client.post("/account", data={"name": ""}).status_code == 400


def test_change_password_needs_the_current_one(client, login):
    login("maria@example.com")
    response = client.post("/account/password", data={
        "current_password": "wrong", "password": "newpass99", "password_confirm": "newpass99"}, follow_redirects=True)
    assert "current password is not correct" in response.get_data(as_text=True)
    client.post("/account/password", data={
        "current_password": PASSWORD, "password": "newpass99", "password_confirm": "newpass99"})
    assert login("maria@example.com", "newpass99").status_code == 302


def test_account_needs_login(client):
    assert client.get("/account").status_code == 302


# --- Admin: people, deactivate staff, password links -----------------------------------

def test_admin_people_page_lists_team_and_customers(client, login):
    login(*ADMIN)
    html = client.get("/admin/people").get_data(as_text=True)
    assert "Pedro Alves" in html and "Maria Souza" in html
    assert "Maria Souza" not in client.get("/admin/people?q=pedro").get_data(as_text=True).split("Customers")[1]


def test_deactivated_staff_disappear_for_customers(app, client, login, people):
    login(*ADMIN)
    client.post(f"/admin/staff/{people.bruno.id}/active")
    db.session.expire_all()
    assert not people.bruno.active
    service = next(s for s in people.bruno.services if s.name == "Beard trim")
    assert scheduling.free_slots(people.bruno, service, date(2030, 1, 8)) == []
    login("pedro@example.com")
    login("bruno@example.com")
    assert "profile is inactive" in client.get("/dashboard/staff").get_data(as_text=True)
    # The admin turns them back on
    login(*ADMIN)
    client.post(f"/admin/staff/{people.bruno.id}/active")
    db.session.expire_all()
    assert people.bruno.active
    assert scheduling.free_slots(people.bruno, service, date(2030, 1, 8))


def test_deactivating_staff_warns_about_upcoming_bookings(client, login, people):
    service = next(s for s in people.bruno.services if s.name == "Beard trim")
    scheduling.book(people.maria, people.bruno, service, datetime(2030, 1, 8, 10, 0))
    login(*ADMIN)
    response = client.post(f"/admin/staff/{people.bruno.id}/active", follow_redirects=True)
    assert "1 upcoming booking" in response.get_data(as_text=True)


def test_admin_creates_a_password_link_for_a_customer(client, login, people):
    login(*ADMIN)
    html = client.post(f"/admin/people/{people.maria.id}/reset-link").get_data(as_text=True)
    link = re.search(r'(/reset-password/[^<\s"]+)', html).group(1)
    login("maria@example.com")  # works with the old password until it is changed
    client.post("/logout")
    assert client.post(link, data={"password": "newpass99", "password_confirm": "newpass99"}).status_code == 302


def test_only_admin_sees_people(client, login, people):
    login("pedro@example.com")
    assert client.get("/admin/people").status_code == 403
    assert client.post(f"/admin/staff/{people.bruno.id}/active").status_code == 403


def test_forgot_password_emails_the_link_and_keeps_it_out_of_the_inbox(app, client, mail):
    from app.models import Notification
    client.post("/forgot-password", data={"email": "maria@example.com"})
    assert len(mail.sent) == 1
    assert "/reset-password/" in mail.sent[0].get_content()
    assert db.session.scalar(db.select(db.func.count(Notification.id))) == 0
