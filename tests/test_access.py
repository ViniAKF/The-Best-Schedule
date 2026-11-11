from datetime import datetime

from app import scheduling
from app.extensions import db
from app.models import Area, Professional, User
from tests.conftest import make_user, service


def test_dashboard_requires_login(client):
    response = client.get("/dashboard/staff")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_dashboard_sends_each_role_to_its_page(client, login):
    login("maria@example.com")
    assert client.get("/dashboard/").headers["Location"] == "/dashboard/customer"
    client.post("/logout")
    login("pedro@example.com")
    assert client.get("/dashboard/").headers["Location"] == "/dashboard/staff"
    client.post("/logout")
    login("admin@thebestschedule.com", "admin123")
    assert client.get("/dashboard/").headers["Location"] == "/admin/"


def test_customer_cannot_open_staff_or_admin_pages(client, login):
    login("maria@example.com")
    assert client.get("/dashboard/staff").status_code == 403
    assert client.get("/admin/").status_code == 403


def test_staff_cannot_open_admin_page(client, login):
    login("pedro@example.com")
    assert client.get("/admin/").status_code == 403


def test_staff_sees_customers_in_their_schedule(client, login, people):

    scheduling.book(people.maria, people.pedro, service("Men's haircut"), datetime(2030, 1, 8, 10, 0))

    login("pedro@example.com")
    staff_page = client.get("/dashboard/staff").get_data(as_text=True)
    assert "Men&#39;s haircut" in staff_page and "Maria Souza" in staff_page

    login("maria@example.com")
    customer_page = client.get("/dashboard/customer").get_data(as_text=True)
    assert "Men&#39;s haircut" in customer_page and "Pedro Alves" in customer_page


def _pending_professional():
    area = db.session.execute(db.select(Area).filter_by(name="Nails")).scalar_one()
    user = make_user("Lia Rocha", "lia@example.com", User.ROLE_PROFESSIONAL)
    user.professional = Professional(area=area, job_title="Manicurist")
    db.session.commit()
    return user.professional


def test_admin_approves_staff(app, client, login):
    pro = _pending_professional()
    login("admin@thebestschedule.com", "admin123")
    assert "Lia Rocha" in client.get("/admin/").get_data(as_text=True)

    client.post(f"/admin/staff/{pro.id}/approve")
    db.session.refresh(pro)
    assert pro.approved
    assert "Lia Rocha" in client.get("/").get_data(as_text=True)


def test_admin_rejects_staff(app, client, login):
    pro_id = _pending_professional().id
    login("admin@thebestschedule.com", "admin123")
    client.post(f"/admin/staff/{pro_id}/reject")
    assert db.session.get(Professional, pro_id) is None
    assert User.find_by_email("lia@example.com") is None


def test_only_admin_can_approve(app, client, login):
    pro = _pending_professional()
    login("pedro@example.com")
    assert client.post(f"/admin/staff/{pro.id}/approve").status_code == 403
