import pytest

from app import create_app
from app.config import TestSettings
from app.extensions import db
from app.models import Area, Professional, User

PASSWORD = "secret123"


def make_user(name, email, role):
    user = User(name=name, email=email, role=role, phone="(11) 90000-0000")
    user.set_password(PASSWORD)
    db.session.add(user)
    return user


@pytest.fixture
def app():
    app = create_app(TestSettings)
    with app.app_context():
        app.test_cli_runner().invoke(args=["seed"])
        hair = db.session.execute(db.select(Area).filter_by(name="Hair")).scalar_one()

        make_user("Maria Souza", "maria@example.com", User.ROLE_CUSTOMER)
        pro = make_user("Pedro Alves", "pedro@example.com", User.ROLE_PROFESSIONAL)
        pro.professional = Professional(area=hair, job_title="Hairdresser", approved=True)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def login(client):
    def do_login(email, password=PASSWORD):
        return client.post("/login", data={"email": email, "password": password})

    return do_login
