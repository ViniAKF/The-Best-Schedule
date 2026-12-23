"""Web security: CSRF protection, login throttling, password-reset tokens and HTTP headers.

Implemented with what Flask already ships (itsdangerous, secrets), so no extra package is needed.
"""
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from flask import abort, current_app, request, session
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.extensions import db

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
DEFAULT_SECRET = "local-development-key"


# --- CSRF -------------------------------------------------------------------------------

def csrf_token():
    """The token every HTML form sends back in a hidden field (one per session)."""
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


def check_csrf():
    """Runs before every request.

    HTML forms must send the session's token. The JSON API must send `Content-Type: application/json`:
    a page on another site cannot send that cross-site without the browser asking first (CORS), and the
    session cookie is SameSite=Lax, so it is not sent on cross-site POSTs anyway.
    """
    if request.method not in UNSAFE_METHODS or not current_app.config.get("CSRF_ENABLED", True):
        return
    if request.path.startswith("/api/"):
        if not request.is_json:
            abort(415, "Send the request body as JSON (Content-Type: application/json).")
        return
    sent = request.form.get("csrf_token", "")
    expected = session.get("_csrf", "")
    if not expected or not hmac.compare_digest(sent, expected):
        abort(400, "Your session expired or the form is invalid. Go back, reload the page and try again.")


# --- Login throttling ---------------------------------------------------------------------

class LoginAttempt(db.Model):
    """A failed login. Too many for one email in a short time locks that email for a while."""

    __tablename__ = "login_attempts"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), nullable=False, index=True)
    ip = db.Column(db.String(64), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


def _window_start():
    minutes = current_app.config["LOGIN_LOCK_MINUTES"]
    return datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=minutes)


def login_locked(email):
    failures = db.session.scalar(
        db.select(db.func.count(LoginAttempt.id)).where(
            LoginAttempt.email == email, LoginAttempt.created_at >= _window_start()
        )
    )
    return failures >= current_app.config["LOGIN_MAX_ATTEMPTS"]


def record_failed_login(email):
    db.session.add(LoginAttempt(email=email, ip=request.remote_addr or ""))
    # Old rows are no longer needed
    db.session.execute(db.delete(LoginAttempt).where(LoginAttempt.created_at < _window_start()))
    db.session.commit()


def clear_failed_logins(email):
    db.session.execute(db.delete(LoginAttempt).where(LoginAttempt.email == email))
    db.session.commit()


def lock_message():
    return (
        f"Too many failed attempts. For your security, try again in {current_app.config['LOGIN_LOCK_MINUTES']} "
        "minutes or reset your password."
    )


# --- Password reset tokens ----------------------------------------------------------------

def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="password-reset")


def make_reset_token(user):
    # Part of the current password hash goes in the token, so it stops working once the password changes
    return _serializer().dumps({"id": user.id, "h": user.password_hash[-16:]})


def user_from_reset_token(token):
    from app.models import User

    try:
        data = _serializer().loads(token, max_age=current_app.config["RESET_TOKEN_HOURS"] * 3600)
    except (SignatureExpired, BadSignature):
        return None
    user = db.session.get(User, data.get("id")) if isinstance(data, dict) else None
    if user is None or user.password_hash[-16:] != data.get("h"):
        return None
    return user


# --- Headers and startup checks -----------------------------------------------------------

def security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    return response


def init_security(app):
    app.before_request(check_csrf)
    app.after_request(security_headers)
    app.jinja_env.globals["csrf_token"] = csrf_token
    if app.config["SECRET_KEY"] == DEFAULT_SECRET and not (app.debug or app.testing):
        app.logger.warning("TBS_SECRET_KEY is not set: using the development key. Set it before going live.")
