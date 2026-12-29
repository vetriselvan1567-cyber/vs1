"""Flask application factory for AI Career Companion."""
import os
from flask import Flask, render_template
from app.config import Config
from app.extensions import db, csrf
from app.services.security import get_current_user
from app.services.seed_service import seed_job_roles


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)

    # Import models so SQLAlchemy registers all metadata
    from app import models  # noqa: F401

    # Register Blueprints
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.resume import resume_bp
    from app.routes.skill_gap import skill_gap_bp
    from app.routes.interview import interview_bp
    from app.routes.profile import profile_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(resume_bp)
    app.register_blueprint(skill_gap_bp)
    app.register_blueprint(interview_bp)
    app.register_blueprint(profile_bp)

    @app.context_processor
    def inject_globals():
        user = get_current_user()
        theme = "light"
        if user and user.profile and user.profile.theme_preference in {"light", "dark"}:
            theme = user.profile.theme_preference
        return {
            "current_user": user,
            "user_theme": theme,
            "ollama_model": app.config.get("OLLAMA_MODEL", "qwen3.5:4b"),
        }

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.errorhandler(403)
    def forbidden(_err):
        return render_template("errors/error.html", code=403, title="Access Forbidden",
                               message="You do not have permission to view or modify this resource."), 403

    @app.errorhandler(404)
    def not_found(_err):
        return render_template("errors/error.html", code=404, title="Page Not Found",
                               message="The page or record you requested could not be found."), 404

    @app.errorhandler(500)
    def server_error(_err):
        db.session.rollback()
        return render_template("errors/error.html", code=500, title="Server Error",
                               message="Something went wrong on our side. Your saved data is safe."), 500

    # CLI commands for DB initialization and seeding
    @app.cli.command("init-db")
    def init_db_cmd():
        db.create_all()
        seed_job_roles()
        print("Database initialized and job roles seeded.")

    with app.app_context():
        db.create_all()
        # Ensure existing SQLite databases have user_profiles.is_completed
        cols = [row[1] for row in db.session.execute(db.text("PRAGMA table_info(user_profiles)")).fetchall()]
        if "is_completed" not in cols:
            db.session.execute(db.text("ALTER TABLE user_profiles ADD COLUMN is_completed BOOLEAN NOT NULL DEFAULT 0"))
            db.session.commit()
        if not app.config.get("TESTING", False):
            seed_job_roles()

    return app
