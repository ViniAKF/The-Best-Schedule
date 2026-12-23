from urllib.parse import urlsplit

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app import notifications, security
from app.auth import auth_bp
from app.auth.forms import MIN_PASSWORD_LENGTH, validate_account, validate_password, validate_professional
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
    if security.login_locked(email):
        flash(security.lock_message(), "error")
        return render_template("auth/login.html", email=email), 429

    user = User.find_by_email(email)
    if not user or not user.check_password(request.form.get("password", "")):
        security.record_failed_login(email)
        flash("We could not find an account with that email and password.", "error")
        return render_template("auth/login.html", email=email), 401

    security.clear_failed_logins(email)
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


# --- Password reset ---------------------------------------------------------------------

@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "GET":
        return render_template("auth/forgot_password.html")

    user = User.find_by_email(request.form.get("email"))
    if user and user.has_real_email:
        link = url_for("auth.reset_password", token=security.make_reset_token(user), _external=True)
        notifications.password_reset(user, link)
    # Same answer whether or not the email exists, so nobody can test which emails have accounts
    flash("If this email has an account, we sent a link to choose a new password. It works for 1 hour.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    user = security.user_from_reset_token(token)
    if user is None:
        flash("This link is invalid or has expired. Please ask for a new one.", "error")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "GET":
        return render_template("auth/reset_password.html", errors={}, min_length=MIN_PASSWORD_LENGTH)

    errors = validate_password(request.form)
    if errors:
        return render_template("auth/reset_password.html", errors=errors, min_length=MIN_PASSWORD_LENGTH), 400
    user.set_password(request.form["password"])
    security.clear_failed_logins(user.email)
    db.session.commit()
    flash("Your password was changed. You can log in now.", "success")
    return redirect(url_for("auth.login"))


# --- My account -------------------------------------------------------------------------

@auth_bp.route("/account", methods=["GET", "POST"])
@login_required
def account():
    """Everyone can update their name and phone; staff also their job title and bio."""
    errors = {}
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if len(name) < 2:
            errors["name"] = "Enter your full name."
        if current_user.is_professional and len(request.form.get("job_title", "").strip()) < 2:
            errors["job_title"] = "Tell customers your job title."
        if not errors:
            current_user.name = name
            current_user.phone = request.form.get("phone", "").strip() or None
            if current_user.is_professional:
                current_user.professional.job_title = request.form["job_title"].strip()[:80]
                current_user.professional.bio = request.form.get("bio", "").strip()[:500]
            db.session.commit()
            flash("Your details were saved.", "success")
            return redirect(url_for("auth.account"))
    return render_template("auth/account.html", errors=errors, form=request.form, min_length=MIN_PASSWORD_LENGTH), (
        400 if errors else 200
    )


@auth_bp.post("/account/password")
@login_required
def change_password():
    if not current_user.check_password(request.form.get("current_password", "")):
        flash("Your current password is not correct.", "error")
        return redirect(url_for("auth.account"))
    errors = validate_password(request.form)
    if errors:
        for message in errors.values():
            flash(message, "error")
        return redirect(url_for("auth.account"))
    current_user.set_password(request.form["password"])
    db.session.commit()
    flash("Your password was changed.", "success")
    return redirect(url_for("auth.account"))
