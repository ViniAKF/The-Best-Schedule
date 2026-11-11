from flask import render_template

from app.main import main_bp
from app.models import Area, Professional

STEPS = [
    "Search or pick the service you want.",
    "Choose your professional, or choose the time and see who is free.",
    "Confirm. Your booking is confirmed on the spot, with a booking code.",
]


@main_bp.get("/")
def index():
    return render_template(
        "main/index.html",
        areas=Area.all_sorted(),
        team=sorted(Professional.bookable(), key=lambda p: (p.area.name, p.name)),
        steps=STEPS,
    )
