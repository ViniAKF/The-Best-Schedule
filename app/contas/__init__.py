from flask import Blueprint

contas_bp = Blueprint("contas", __name__)

from app.contas import views  # noqa: E402,F401
