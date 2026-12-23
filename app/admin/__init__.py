from flask import Blueprint

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

from app.admin import bookings, catalog, reporting, views  # noqa: E402,F401
