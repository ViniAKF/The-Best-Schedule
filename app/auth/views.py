from urllib.parse import urlsplit

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.auth import auth_bp
from app.auth.forms import validate_account, validate_professional
from app.extensions import db
from app.models import Area, Professional, User
from app.models.availability import default_working_hours


def _next_page():
    """Go back to the page requested before login, accepting internal paths only."""
    target = request.args.get("next", "")
    parts = urlsplit(target)
    if target.startswith("/") and not target.startswith("//") and not parts.scheme and not parts.netloc:
        return target
    return url_for("dashboard.home")


def _new_user(form, role):
    user = User(
        name=form["name"].strip(),
        email=User.normalize_email(form["email"]),
        phone=form.get("phone", "").strip() or None,
        role=role,
    )
    user.set_password(form["password"])
    return user


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))

    if request.method == "GET":
        return render_template("auth/login.html")

    email = User.normalize_email(request.form.get("email"))
    user = User.find_by_email(email)

    if not user or not user.check_password(request.form.get("password", "")):
        flash("We could not find an account with that email and password.", "error")
        return render_template("auth/login.html", email=email), 401

    login_user(user, remember=request.form.get("remember_me") == "on")
    flash(f"Welcome, {user.first_name}!", "success")
    return redirect(_next_page())


@auth_bp.post("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out. See you soon!", "info")
    return redirect(url_for("main.index"))


@auth_bp.get("/register")
def register():
    """Lets the visitor choose between a customer and a staff account."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    return render_template("auth/register_choice.html")


@auth_bp.route("/register/customer", methods=["GET", "POST"])
def register_customer():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))

    if request.method == "GET":
        return render_template("auth/register_customer.html", form={}, errors={})

    errors = validate_account(request.form)
    if errors:
        return render_template("auth/register_customer.html", form=request.form, errors=errors), 400

    user = _new_user(request.form, User.ROLE_CUSTOMER)
    db.session.add(user)
    db.session.commit()

    login_user(user)
    flash("Your account is ready. Welcome to The Best Schedule!", "success")
    return redirect(_next_page())


@auth_bp.route("/register/staff", methods=["GET", "POST"])
def register_staff():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))

    areas = Area.all_sorted()
    if request.method == "GET":
        return render_template("auth/register_staff.html", form={}, errors={}, areas=areas)

    errors = validate_professional(request.form)
    if errors:
        return (
            render_template("auth/register_staff.html", form=request.form, errors=errors, areas=areas),
            400,
        )

    area = db.session.get(Area, int(request.form["area_id"]))
    user = _new_user(request.form, User.ROLE_PROFESSIONAL)
    user.professional = Professional(
        area=area,
        job_title=request.form["job_title"].strip(),
        bio=request.form.get("bio", "").strip()[:500],
        approved=False,
        # Sensible defaults the professional can change on the Availability page
        services=[s for s in area.services if s.active],
        working_hours=default_working_hours(),
    )
    db.session.add(user)
    db.session.commit()

    login_user(user)
    flash("Account created. The salon administration needs to approve your profile.", "info")
    return redirect(url_for("dashboard.home"))
