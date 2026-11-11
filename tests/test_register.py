from app.extensions import db
from app.models import Area, Professional, User

CUSTOMER_FORM = {
    "name": "Julia Costa",
    "email": "julia@example.com",
    "phone": "",
    "password": "password123",
    "password_confirm": "password123",
}


def test_register_choice_page(client):
    page = client.get("/register").get_data(as_text=True)
    assert "I'm a customer" in page and "I work at the salon" in page


def test_customer_sign_up_creates_customer(app, client):
    response = client.post("/register/customer", data=CUSTOMER_FORM)
    assert response.status_code == 302
    user = User.find_by_email("julia@example.com")
    assert user.role == User.ROLE_CUSTOMER
    assert user.professional is None


def test_customer_sign_up_rejects_duplicate_email(client):
    form = dict(CUSTOMER_FORM, email="maria@example.com")
    response = client.post("/register/customer", data=form)
    assert response.status_code == 400
    assert "already an account" in response.get_data(as_text=True)


def test_customer_sign_up_rejects_password_mismatch(client):
    form = dict(CUSTOMER_FORM, password_confirm="different1")
    assert client.post("/register/customer", data=form).status_code == 400


def test_staff_sign_up_starts_pending(app, client):
    barber = db.session.execute(db.select(Area).filter_by(name="Barber")).scalar_one()
    form = dict(
        CUSTOMER_FORM,
        name="Rafael Barbosa",
        email="rafael@example.com",
        phone="(11) 97777-0000",
        area_id=str(barber.id),
        job_title="Barber",
    )
    response = client.post("/register/staff", data=form, follow_redirects=True)
    assert "waiting for approval" in response.get_data(as_text=True)

    user = User.find_by_email("rafael@example.com")
    assert user.role == User.ROLE_PROFESSIONAL
    assert user.professional.area.name == "Barber"
    assert not user.professional.approved
    # Not visible to customers until approved
    assert user.professional not in Professional.bookable()


def test_staff_sign_up_requires_area_and_phone(client):
    form = dict(CUSTOMER_FORM, email="x@example.com", job_title="Barber")
    response = client.post("/register/staff", data=form)
    page = response.get_data(as_text=True)
    assert response.status_code == 400
    assert "Choose the area" in page and "phone number is required" in page
