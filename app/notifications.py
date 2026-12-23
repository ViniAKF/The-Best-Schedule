"""Automatic messages: booking confirmations, cancellations, reminders and account news.

Every message goes to the user's inbox (/notifications). When MAIL_SERVER is set in the
environment it is also sent by email. Walk-in customers without an email only get the inbox.
"""
import smtplib
from email.message import EmailMessage

from flask import current_app

from app.extensions import db
from app.models import Notification
from app.models._time import utcnow


def _when(appointment):
    return f"{appointment.starts_at:%a, %b %d} at {appointment.starts_at:%H:%M}"


def _send_email(notification):
    if _send_mail(notification.user, notification.subject, notification.body):
        notification.emailed_at = utcnow()


def _send_mail(user, subject, body):
    """Returns True when the email was sent. Without a mail server it does nothing."""
    config = current_app.config
    if not config.get("MAIL_SERVER") or not user.has_real_email:
        current_app.logger.info("Inbox only (no email sent) to %s: %s", user.email, subject)
        return False

    message = EmailMessage()
    message["Subject"] = f"[The Best Schedule] {subject}"
    message["From"] = config["MAIL_SENDER"]
    message["To"] = user.email
    message.set_content(f"Hi {user.first_name},\n\n{body}\n\nThe Best Schedule")
    try:
        with smtplib.SMTP(config["MAIL_SERVER"], config["MAIL_PORT"], timeout=10) as smtp:
            if config.get("MAIL_USE_TLS"):
                smtp.starttls()
            if config.get("MAIL_USERNAME"):
                smtp.login(config["MAIL_USERNAME"], config["MAIL_PASSWORD"])
            smtp.send_message(message)
        return True
    except (OSError, smtplib.SMTPException) as error:
        # A failing mail server must never break a booking; the inbox still has the message.
        current_app.logger.warning("Could not email %s: %s", user.email, error)
        return False


def notify(user, kind, subject, body, appointment=None):
    notification = Notification(user=user, kind=kind, subject=subject, body=body, appointment=appointment)
    db.session.add(notification)
    _send_email(notification)
    return notification


def booking_confirmed(appointment):
    a = appointment
    notify(
        a.customer, Notification.KIND_BOOKED,
        f"Booking confirmed: {a.service.name}, {_when(a)}",
        f"Your booking is confirmed.\n\nService: {a.service.name}\nProfessional: {a.professional.name}\n"
        f"When: {_when(a)} (until {a.ends_at:%H:%M})\nPrice: R$ {a.price:.2f}\nBooking code: {a.code}\n\n"
        f"You can cancel up to {current_app.config['CANCEL_NOTICE_HOURS']} hours before.",
        a,
    )
    notify(
        a.professional.user, Notification.KIND_BOOKED,
        f"New booking: {a.customer.name}, {_when(a)}",
        f"{a.customer.name} booked {a.service.name} with you on {_when(a)}."
        + (f"\nPhone: {a.customer.phone}" if a.customer.phone else ""),
        a,
    )


def booking_cancelled(appointment, cancelled_by):
    a = appointment
    text = f"The booking {a.code} for {a.service.name} on {_when(a)} was cancelled by {cancelled_by.name}."
    if cancelled_by.id != a.customer_id:
        notify(a.customer, Notification.KIND_CANCELLED, f"Booking cancelled: {a.service.name}, {_when(a)}",
               text + "\nPlease book another time on The Best Schedule.", a)
    if cancelled_by.id != a.professional.user_id:
        notify(a.professional.user, Notification.KIND_CANCELLED,
               f"Cancelled: {a.customer.name}, {_when(a)}", text + "\nThis time is free again.", a)


def no_show(appointment):
    a = appointment
    notify(a.customer, Notification.KIND_STATUS, f"We missed you: {a.service.name}, {_when(a)}",
           "You were marked as absent for this booking. If this is a mistake, please contact the salon.", a)


def reminder(appointment):
    a = appointment
    notify(a.customer, Notification.KIND_REMINDER, f"Reminder: {a.service.name} tomorrow at {a.starts_at:%H:%M}",
           f"See you tomorrow! {a.service.name} with {a.professional.name} on {_when(a)}.\n"
           f"Booking code: {a.code}. If you cannot come, please cancel so someone else can use the time.", a)


def staff_approved(professional):
    notify(professional.user, Notification.KIND_ACCOUNT, "Your staff profile was approved",
           "Customers can now find you and book your services. "
           "Check your working hours and services on the Availability page.")


def password_reset(user, link):
    """Sent only by email, never to the inbox (reading the inbox needs a login).
    Without a mail server the link is written to the server log, so a developer can still use it."""
    if not current_app.config.get("MAIL_SERVER"):
        current_app.logger.warning("Password reset link for %s (no mail server configured): %s", user.email, link)
        return
    _send_mail(
        user, "Choose a new password",
        f"Someone asked to reset your password. To choose a new one, open this link within "
        f"{current_app.config['RESET_TOKEN_HOURS']} hour(s):\n{link}\n\nIf it was not you, ignore this email.",
    )
