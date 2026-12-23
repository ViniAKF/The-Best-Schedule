from datetime import datetime

import pytest

from app import create_app, notifications, scheduling
from app.config import TestSettings
from app.extensions import db
from app.models import Area, Professional, Service, User
from app.models.availability import default_working_hours

PASSWORD = "secret123"
# Frozen clock for every test: Monday, 7 January 2030, 08:00
NOW = datetime(2030, 1, 7, 8, 0)


def make_user(name, email, role):
    user = User(name=name, email=email, role=role, phone="(11) 90000-0000")
    user.set_password(PASSWORD)
    db.session.add(user)
    return user


def service(name):
    return db.session.execute(db.select(Service).filter_by(name=name)).scalar_one()


def make_professional(name, email, area_name, service_names, approved=True):
    area = db.session.execute(db.select(Area).filter_by(name=area_name)).scalar_one()
    user = make_user(name, email, User.ROLE_PROFESSIONAL)
    user.professional = Professional(
        area=area,
        job_title=area_name,
        approved=approved,
        services=[service(n) for n in service_names],
        working_hours=default_working_hours(),  # Mon-Sat 09-12 and 13-18
    )
    db.session.commit()
    return user.professional


@pytest.fixture
def clock(monkeypatch):
    """Lets a test move the frozen clock: clock.set(datetime(...))."""

    class Clock:
        current = NOW

        def set(self, value):
            self.current = value

    c = Clock()
    monkeypatch.setattr(scheduling, "now", lambda: c.current)
    return c


@pytest.fixture
def app(clock):
    app = create_app(TestSettings)
    with app.app_context():
        app.test_cli_runner().invoke(args=["seed"])
        make_user("Maria Souza", "maria@example.com", User.ROLE_CUSTOMER)
        make_user("João Silva", "joao@example.com", User.ROLE_CUSTOMER)
        make_professional("Pedro Alves", "pedro@example.com", "Hair", ["Women's haircut", "Men's haircut"])
        make_professional("Bruno Ferreira", "bruno@example.com", "Barber", ["Men's haircut", "Beard trim"])
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def login(client):
    def do_login(email, password=PASSWORD):
        client.post("/logout")
        return client.post("/login", data={"email": email, "password": password})

    return do_login


@pytest.fixture
def people(app):
    """Shortcuts to the users and professionals created above."""

    class People:
        maria = User.find_by_email("maria@example.com")
        joao = User.find_by_email("joao@example.com")
        pedro = User.find_by_email("pedro@example.com").professional
        bruno = User.find_by_email("bruno@example.com").professional

    return People


class FakeSMTP:
    sent = []
    fail = False

    def __init__(self, host, port, timeout):
        if FakeSMTP.fail:
            raise OSError("mail server down")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def starttls(self):
        pass

    def login(self, user, password):
        pass

    def send_message(self, message):
        FakeSMTP.sent.append(message)


@pytest.fixture
def mail(app, monkeypatch):
    monkeypatch.setattr(notifications.smtplib, "SMTP", FakeSMTP)
    app.config["MAIL_SERVER"] = "smtp.example.com"
    FakeSMTP.sent, FakeSMTP.fail = [], False
    return FakeSMTP
