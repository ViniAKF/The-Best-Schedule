"""Sprint 4: status history, no-shows, notifications, reminders and calendar/WhatsApp integrations."""
from datetime import datetime

import pytest

from app import notifications, scheduling
from app.extensions import db
from app.integrations import calendar_file, whatsapp_link
from app.models import Appointment, Notification, User
from tests.conftest import make_professional, service

MONDAY_9 = datetime(2030, 1, 7, 9, 0)
MONDAY_15 = datetime(2030, 1, 7, 15, 0)


def haircut(people, customer=None, when=MONDAY_15):
    return scheduling.book(customer or people.maria, people.pedro, service("Men's haircut"), when)


def inbox(user):
    return db.session.execute(db.select(Notification).filter_by(user_id=user.id)).scalars().all()


def test_booking_and_cancelling_are_recorded_in_the_history(people):
    appointment = haircut(people)
    scheduling.cancel(appointment, people.maria, "Change of plans")
    steps = [(h.from_status, h.to_status, h.changed_by) for h in appointment.history]
    assert steps == [(None, "confirmed", people.maria), ("confirmed", "cancelled", people.maria)]
    assert appointment.history[-1].note == "Change of plans"


def test_no_show_only_after_start_and_only_by_staff(people, clock):
    appointment = haircut(people, when=MONDAY_9)
    with pytest.raises(scheduling.BookingError):
        scheduling.mark_no_show(appointment, people.pedro.user)
    clock.set(datetime(2030, 1, 7, 9, 20))
    with pytest.raises(scheduling.BookingError):
        scheduling.mark_no_show(appointment, people.maria)
    scheduling.mark_no_show(appointment, people.pedro.user)
    assert appointment.status == Appointment.STATUS_NO_SHOW
    assert appointment.history[-1].to_status == "no_show"


def test_booking_notifies_customer_and_professional(people):
    appointment = haircut(people)
    assert [n.kind for n in inbox(people.maria)] == ["booked"]
    assert appointment.code in inbox(people.maria)[0].body
    assert "Maria Souza" in inbox(people.pedro.user)[0].subject


def test_cancel_notifies_the_other_side(people):
    appointment = haircut(people)
    scheduling.cancel(appointment, people.maria)
    assert [n.kind for n in inbox(people.pedro.user)] == ["booked", "cancelled"]
    assert [n.kind for n in inbox(people.maria)] == ["booked"]


def test_admin_cancel_notifies_both(people):
    appointment = haircut(people)
    admin = User.find_by_email("admin@thebestschedule.com")
    scheduling.cancel(appointment, admin)
    assert inbox(people.maria)[-1].kind == "cancelled"
    assert inbox(people.pedro.user)[-1].kind == "cancelled"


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


def test_emails_are_sent_when_configured(people, mail):
    haircut(people)
    assert {m["To"] for m in mail.sent} == {"maria@example.com", "pedro@example.com"}
    assert all(n.emailed_at for n in inbox(people.maria))


def test_mail_failure_does_not_break_the_booking(people, mail):
    mail.fail = True
    appointment = haircut(people)
    assert appointment.status == "confirmed"
    assert inbox(people.maria)[0].emailed_at is None


def test_no_email_without_mail_server(people, mail, app):
    app.config["MAIL_SERVER"] = ""
    haircut(people)
    assert mail.sent == []


def test_reminders_go_out_once_for_tomorrow(people):
    tomorrow = haircut(people, when=datetime(2030, 1, 8, 10, 0))
    haircut(people, customer=people.joao, when=datetime(2030, 1, 9, 10, 0))  # day after: no reminder yet
    assert scheduling.send_reminders() == 1
    assert scheduling.send_reminders() == 0
    assert tomorrow.reminder_sent_at is not None
    assert inbox(people.maria)[-1].kind == "reminder"


def test_staff_approval_sends_a_notification(client, login):
    pro = make_professional("Lia Rocha", "lia@example.com", "Nails", ["Manicure"], approved=False)
    login("admin@thebestschedule.com", "admin123")
    client.post(f"/admin/staff/{pro.id}/approve")
    assert inbox(pro.user)[0].kind == "account"


def test_inbox_page_marks_messages_as_read(client, login, people):
    haircut(people)
    login("maria@example.com")
    assert '<span class="badge">1</span>' in client.get("/dashboard/customer").get_data(as_text=True)
    page = client.get("/dashboard/notifications").get_data(as_text=True)
    assert "Booking confirmed" in page
    assert '<span class="badge">' not in client.get("/dashboard/customer").get_data(as_text=True)


def test_booking_detail_and_calendar_only_for_people_involved(client, login, people):
    appointment = haircut(people)
    login("maria@example.com")
    page = client.get(f"/dashboard/appointments/{appointment.id}").get_data(as_text=True)
    assert "History" in page and "Booked online" in page
    ics = client.get(f"/dashboard/appointments/{appointment.id}/calendar.ics")
    assert ics.mimetype == "text/calendar"
    assert "DTSTART:20300107T150000" in ics.get_data(as_text=True)

    login("joao@example.com")
    assert client.get(f"/dashboard/appointments/{appointment.id}").status_code == 404
    assert client.get(f"/dashboard/appointments/{appointment.id}/calendar.ics").status_code == 404


def test_professional_marks_no_show_from_the_page(client, login, people, clock):
    appointment = haircut(people, when=MONDAY_9)
    clock.set(datetime(2030, 1, 7, 9, 30))
    login("pedro@example.com")
    client.post(f"/dashboard/appointments/{appointment.id}/no-show", data={"back": "/dashboard/staff"})
    db.session.refresh(appointment)
    assert appointment.status == "no_show"


def test_calendar_file_escapes_text(people):
    appointment = haircut(people)
    text = calendar_file(appointment)
    assert text.startswith("BEGIN:VCALENDAR") and "SUMMARY:Men's haircut with Pedro Alves" in text


@pytest.mark.parametrize(
    "phone, expected",
    [
        ("(11) 98888-0000", "https://wa.me/5511988880000?text=Hi"),
        ("+55 11 98888-0000", "https://wa.me/5511988880000?text=Hi"),
        (None, "https://wa.me/?text=Hi"),
    ],
)
def test_whatsapp_link(phone, expected):
    assert whatsapp_link(phone, "Hi") == expected
