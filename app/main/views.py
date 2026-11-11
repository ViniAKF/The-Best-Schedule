from flask import render_template

from app.main import main_bp
from app.models import Area, Professional

STEPS = [
    "Pick the area and the service you want.",
    "Choose your professional and a free time slot.",
    "Confirm the booking and get your confirmation.",
]


@main_bp.get("/")
def index():
    return render_template(
        "main/index.html",
        areas=Area.all_sorted(),
        team=Professional.bookable(),
        steps=STEPS,
    )
