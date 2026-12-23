"""JSON API (REST) for mobile apps or other front ends. Uses the same login session as the site."""
from flask import Blueprint, jsonify, request
from werkzeug.exceptions import HTTPException

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.app_errorhandler(HTTPException)
def json_errors(error):
    """Errors under /api are answered in JSON; the rest of the site keeps its HTML pages."""
    if not request.path.startswith("/api/"):
        return error
    return jsonify(error=error.description, status=error.code), error.code


from app.api import views  # noqa: E402,F401
