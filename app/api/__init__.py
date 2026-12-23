"""JSON API (REST) for mobile apps or other front ends. Uses the same login session as the site."""
from flask import Blueprint

api_bp = Blueprint("api", __name__, url_prefix="/api")

from app.api import views  # noqa: E402,F401
