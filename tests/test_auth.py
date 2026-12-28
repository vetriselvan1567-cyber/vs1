"""Tests for authentication, validation, session security, and user-specific access control."""
from tests.conftest import register_and_login


def test_register_login_logout(client):
    # Register
    resp = register_and_login(client, email="student1@example.com")
    assert b"Welcome back" in resp.data

    # Logout
    resp = client.post("/logout", follow_redirects=True)
    assert resp.status_code == 200
    assert b"Sign In" in resp.data

    # Protected page redirects when logged out
    resp = client.get("/dashboard", follow_redirects=False)
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]

    # Login again
    resp = client.post(
        "/login",
        data={"email": "student1@example.com", "password": "Password123"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Welcome back" in resp.data


def test_invalid_registration_inputs(client):
    # Weak password
    resp = client.post(
        "/register",
        data={
            "full_name": "Test User",
            "email": "bad@example.com",
            "password": "short",
            "confirm_password": "short",
        },
    )
    assert resp.status_code == 400
    assert b"at least 8 characters" in resp.data

    # Invalid email
    resp = client.post(
        "/register",
        data={
            "full_name": "Test User",
            "email": "not-an-email",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert resp.status_code == 400


def test_user_isolation_prevents_cross_account_access(client):
    # User 1 creates a resume
    register_and_login(client, email="user1@example.com", name="User One")
    client.post("/resumes/create", data={"title": "User1 Private Resume", "template_name": "modern"})
    client.post("/logout")

    # User 2 logs in and tries to access User 1's resume (ID 1)
    register_and_login(client, email="user2@example.com", name="User Two")
    assert client.get("/resumes/1/edit").status_code == 403
    assert client.get("/resumes/1/pdf").status_code == 403
    assert client.post("/resumes/1/delete").status_code == 403
    assert client.post("/resumes/1/save", json={"title": "Hacked"}).status_code == 403
