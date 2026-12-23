"""Friendly error pages for the site and JSON errors for the API."""
from flask import jsonify, render_template, request
from werkzeug.exceptions import HTTPException

TITLES = {
    400: "Something is wrong with this request",
    403: "You can't open this page",
    404: "Page not found",
    405: "This action is not allowed here",
    415: "Unsupported request",
    429: "Too many attempts",
    500: "Something went wrong on our side",
}


def register(app):
    @app.errorhandler(HTTPException)
    def http_error(error):
        if request.path.startswith("/api/"):
            return jsonify(error=error.description, status=error.code), error.code
        title = TITLES.get(error.code, error.name)
        return render_template("error.html", code=error.code, title=title, message=error.description), error.code

    @app.errorhandler(Exception)
    def unexpected_error(error):
        if app.testing or app.debug:
            raise error
        app.logger.exception("Unexpected error")
        if request.path.startswith("/api/"):
            return jsonify(error="Unexpected error. Please try again.", status=500), 500
        return render_template("error.html", code=500, title=TITLES[500],
                               message="Please try again in a moment."), 500
