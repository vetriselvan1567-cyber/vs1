"""Pytest fixtures for AI Career Companion."""
import pytest
from app import create_app
from app.config import TestingConfig
from app.extensions import db
from app.services.seed_service import seed_job_roles
from app.services.security import reset_rate_limits


@pytest.fixture
def app():
    reset_rate_limits()
    application = create_app(TestingConfig)
    with application.app_context():
        db.create_all()
        seed_job_roles()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def register_and_login(client, email="ananya@example.com", name="Ananya Sharma", password="Password123"):
    resp = client.post(
        "/register",
        data={
            "full_name": name,
            "email": email,
            "password": password,
            "confirm_password": password,
            "target_role": "Backend Python Developer",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    return resp
