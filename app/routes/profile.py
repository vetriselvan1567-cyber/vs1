"""User profile, settings, theme toggle, and Ollama health check routes."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app.extensions import db
from app.models.user import UserProfile
from app.models.skill_gap import JobRole
from app.services.ai_service import check_ollama_status
from app.services.security import (
    login_required,
    get_current_user,
    validate_password,
    validate_safe_url,
    log_activity,
)

profile_bp = Blueprint("profile", __name__)


@profile_bp.route("/profile", methods=["GET", "POST"])
@login_required
def index():
    user = get_current_user()
    if user.profile is None:
        user.profile = UserProfile(user_id=user.id)
        db.session.add(user.profile)
        db.session.commit()

    roles = JobRole.query.order_by(JobRole.title.asc()).all()

    if request.method == "POST":
        action = request.form.get("action", "update_profile")

        if action == "change_password":
            current_pw = request.form.get("current_password") or ""
            new_pw = request.form.get("new_password") or ""
            confirm_pw = request.form.get("confirm_password") or ""

            if not user.check_password(current_pw):
                flash("Current password is incorrect.", "danger")
                return redirect(url_for("profile.index"))
            err = validate_password(new_pw)
            if err:
                flash(err, "danger")
                return redirect(url_for("profile.index"))
            if new_pw != confirm_pw:
                flash("New passwords do not match.", "danger")
                return redirect(url_for("profile.index"))

            user.set_password(new_pw)
            db.session.commit()
            log_activity(user.id, "profile", "Updated account password", "Security settings updated")
            flash("Password updated successfully.", "success")
            return redirect(url_for("profile.index"))

        # Update profile details
        from_modal = request.form.get("from_modal") == "1"
        redirect_target = url_for("dashboard.index") if from_modal else url_for("profile.index")

        full_name = (request.form.get("full_name") or "").strip()
        if len(full_name) < 2:
            flash("Full name must be at least 2 characters.", "danger")
            return redirect(redirect_target)

        linkedin = (request.form.get("linkedin_url") or "").strip()
        github = (request.form.get("github_url") or "").strip()
        portfolio = (request.form.get("portfolio_url") or "").strip()

        for label, val in [("LinkedIn URL", linkedin), ("GitHub URL", github), ("Portfolio URL", portfolio)]:
            if not validate_safe_url(val):
                flash(f"{label} must start with http:// or https://.", "danger")
                return redirect(redirect_target)

        user.full_name = full_name[:150]
        user.profile.phone = (request.form.get("phone") or "").strip()[:40]
        user.profile.location = (request.form.get("location") or "").strip()[:150]
        user.profile.headline = (request.form.get("headline") or "").strip()[:200]
        user.profile.target_role = (request.form.get("target_role") or "Backend Python Developer").strip()[:150]
        user.profile.linkedin_url = linkedin[:255]
        user.profile.github_url = github[:255]
        user.profile.portfolio_url = portfolio[:255]
        user.profile.bio = (request.form.get("bio") or "").strip()[:1500]
        user.profile.is_completed = True
        db.session.commit()

        log_activity(user.id, "profile", "Updated profile details", f"Target role: {user.profile.target_role}")
        flash("Profile saved successfully.", "success")
        return redirect(redirect_target)

    return render_template("profile/index.html", user=user, roles=roles)


@profile_bp.route("/account-security", methods=["GET", "POST"])
@login_required
def security():
    user = get_current_user()
    if request.method == "POST":
        current_pw = request.form.get("current_password") or ""
        new_pw = request.form.get("new_password") or ""
        confirm_pw = request.form.get("confirm_password") or ""

        if not user.check_password(current_pw):
            flash("Current password is incorrect.", "danger")
            return redirect(url_for("profile.security"))
        err = validate_password(new_pw)
        if err:
            flash(err, "danger")
            return redirect(url_for("profile.security"))
        if new_pw != confirm_pw:
            flash("New passwords do not match.", "danger")
            return redirect(url_for("profile.security"))

        user.set_password(new_pw)
        db.session.commit()
        log_activity(user.id, "profile", "Updated account password", "Security settings updated")
        flash("Password updated successfully.", "success")
        return redirect(url_for("profile.security"))

    return render_template("profile/security.html", user=user)


@profile_bp.route("/profile/theme", methods=["POST"])
@login_required
def toggle_theme():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    theme = data.get("theme", "light")
    if theme not in {"light", "dark"}:
        theme = "light"
    if user.profile is None:
        user.profile = UserProfile(user_id=user.id, theme_preference=theme)
        db.session.add(user.profile)
    else:
        user.profile.theme_preference = theme
    db.session.commit()
    return jsonify({"ok": True, "theme": theme})


@profile_bp.route("/api/ollama-status")
@login_required
def ollama_status():
    return jsonify(check_ollama_status())
