"""Authentication and public landing routes."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.extensions import db
from app.models.user import User, UserProfile
from app.services.security import (
    get_current_user,
    validate_email,
    validate_password,
    rate_limit,
    log_activity,
)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def landing():
    user = get_current_user()
    if user:
        return redirect(url_for("dashboard.index"))
    return render_template("auth/landing.html")


@auth_bp.route("/login", methods=["GET", "POST"])
@rate_limit("login", "RATE_LIMIT_LOGIN_MAX")
def login():
    if get_current_user():
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        remember = request.form.get("remember") == "on"

        if not email or not password:
            flash("Please enter both your email and password.", "danger")
            return render_template("auth/login.html", mode="login", email=email), 400

        user = User.query.filter_by(email=email).first()
        if user is None or not user.check_password(password):
            flash("Invalid email or password. Please try again.", "danger")
            return render_template("auth/login.html", mode="login", email=email), 401

        session.clear()
        session["user_id"] = user.id
        session.permanent = remember
        flash(f"Welcome back, {user.full_name}!", "success")
        next_url = request.args.get("next")
        if next_url and next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        return redirect(url_for("dashboard.index"))

    return render_template("auth/login.html", mode="login")


@auth_bp.route("/register", methods=["GET", "POST"])
@rate_limit("register", "RATE_LIMIT_LOGIN_MAX")
def register():
    if get_current_user():
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""
        target_role = (request.form.get("target_role") or "Backend Python Developer").strip()

        if not full_name or len(full_name) < 2:
            flash("Please enter your full name (at least 2 characters).", "danger")
            return render_template("auth/login.html", mode="register", full_name=full_name, email=email), 400

        email_err = validate_email(email)
        if email_err:
            flash(email_err, "danger")
            return render_template("auth/login.html", mode="register", full_name=full_name, email=email), 400

        pwd_err = validate_password(password)
        if pwd_err:
            flash(pwd_err, "danger")
            return render_template("auth/login.html", mode="register", full_name=full_name, email=email), 400

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/login.html", mode="register", full_name=full_name, email=email), 400

        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists. Please sign in.", "warning")
            return render_template("auth/login.html", mode="register", full_name=full_name, email=email), 409

        user = User(full_name=full_name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        profile = UserProfile(
            user_id=user.id,
            target_role=target_role or "Backend Python Developer",
            headline="Aspiring Software Developer",
        )
        db.session.add(profile)
        db.session.commit()

        log_activity(user.id, "profile", "Created AI Career Companion account", f"Target role: {profile.target_role}")

        session.clear()
        session["user_id"] = user.id
        session.permanent = True
        flash("Account created successfully! Welcome to AI Career Companion.", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("auth/login.html", mode="register")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been signed out safely.", "info")
    return redirect(url_for("auth.login"))
