"""Validation for the sign-up forms. Each function returns a dict of field -> error message."""
import re

from app.extensions import db
from app.models import Area, User

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8


def validate_account(form):
    errors = {}
    name = form.get("name", "").strip()
    email = User.normalize_email(form.get("email"))
    password = form.get("password", "")

    if len(name) < 2:
        errors["name"] = "Enter your full name."
    if not EMAIL_PATTERN.match(email):
        errors["email"] = "Enter a valid email address."
    elif User.find_by_email(email):
        errors["email"] = "There is already an account with this email."
    if len(password) < MIN_PASSWORD_LENGTH:
        errors["password"] = f"The password needs at least {MIN_PASSWORD_LENGTH} characters."
    elif password != form.get("password_confirm", ""):
        errors["password_confirm"] = "The passwords do not match."
    return errors


def validate_professional(form):
    errors = validate_account(form)
    area_id = form.get("area_id", "")
    if not area_id.isdigit() or db.session.get(Area, int(area_id)) is None:
        errors["area_id"] = "Choose the area you work in."
    if len(form.get("job_title", "").strip()) < 2:
        errors["job_title"] = "Tell us your job title (e.g. Barber, Hairdresser)."
    if not form.get("phone", "").strip():
        errors["phone"] = "A phone number is required for staff."
    return errors
