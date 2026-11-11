from flask import Blueprint

booking_bp = Blueprint("booking", __name__, url_prefix="/book")

from app.booking import views  # noqa: E402,F401
