import pytest

from app import create_app
from app.config import TestSettings
from app.extensions import db
from app.models import Conta


@pytest.fixture
def app():
    app = create_app(TestSettings)
    with app.app_context():
        cliente = Conta(nome="Maria Souza", email="maria@exemplo.com")
        cliente.definir_senha("segredo123")
        db.session.add(cliente)
        db.session.commit()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()
