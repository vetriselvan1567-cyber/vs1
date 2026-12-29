"""Tests for the first-login Personal Profile setup modal flow."""
from app.extensions import db
from app.models.user import User, UserProfile


def test_first_login_profile_setup_flow(client, app):
    # 1. Register a new user -> redirected to dashboard with profile modal shown
    resp = client.post(
        "/register",
        data={
            "full_name": "First Login User",
            "email": "firstlogin@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b'id="first-login-profile-modal"' in resp.data
    assert b"Complete Your Personal Profile" in resp.data
    assert b"Save Profile" in resp.data

    # 2. Save profile from the modal -> redirects to dashboard, modal hidden, is_completed=True
    save_resp = client.post(
        "/profile",
        data={
            "action": "update_profile",
            "from_modal": "1",
            "full_name": "First Login User",
            "phone": "9876543210",
            "location": "Bengaluru, India",
            "headline": "Backend Python Developer",
            "target_role": "Backend Python Developer",
            "linkedin_url": "https://linkedin.com/in/firstlogin",
            "github_url": "https://github.com/firstlogin",
            "portfolio_url": "https://firstlogin.dev",
            "bio": "Building Flask APIs.",
        },
        follow_redirects=True,
    )
    assert save_resp.status_code == 200
    assert b"Profile saved successfully." in save_resp.data
    assert b'id="first-login-profile-modal"' not in save_resp.data

    with app.app_context():
        user = User.query.filter_by(email="firstlogin@example.com").first()
        assert user is not None
        assert user.profile.is_completed is True
        assert user.profile.location == "Bengaluru, India"

    # 3. Logout and log back in as returning user -> modal is NOT shown
    client.post("/logout", follow_redirects=True)
    login_resp = client.post(
        "/login",
        data={"email": "firstlogin@example.com", "password": "Password123!"},
        follow_redirects=True,
    )
    assert login_resp.status_code == 200
    assert b'id="first-login-profile-modal"' not in login_resp.data

    # 4. Existing user with incomplete profile -> modal IS shown after login
    with app.app_context():
        existing = User(full_name="Existing Incomplete", email="incomplete@example.com")
        existing.set_password("Password123!")
        db.session.add(existing)
        db.session.flush()
        db.session.add(UserProfile(user_id=existing.id, is_completed=False))
        db.session.commit()

    client.post("/logout", follow_redirects=True)
    inc_resp = client.post(
        "/login",
        data={"email": "incomplete@example.com", "password": "Password123!"},
        follow_redirects=True,
    )
    assert inc_resp.status_code == 200
    assert b'id="first-login-profile-modal"' in inc_resp.data
