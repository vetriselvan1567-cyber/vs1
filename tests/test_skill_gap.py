"""Tests for Skill Gap weighted matching algorithm and routes."""
import requests
from unittest.mock import patch
from app.models.skill_gap import JobRole
from app.services.skill_gap_service import compute_skill_gap
from tests.conftest import register_and_login


def test_weighted_skill_match_algorithm():
    required = [
        {"skill_name": "Python", "weight": 5, "recommended_level": "Advanced", "category": "Core"},
        {"skill_name": "Flask", "weight": 5, "recommended_level": "Intermediate", "category": "Framework"},
    ]
    # 100% match
    res_full = compute_skill_gap(
        required,
        [{"name": "Python", "level": "Advanced"}, {"name": "Flask", "level": "Intermediate"}],
    )
    assert res_full["match_percentage"] == 100.0
    assert len(res_full["matched"]) == 2
    assert len(res_full["missing"]) == 0

    # Partial match: Python Beginner (5 * 0.6 = 3.0) + Flask missing (0) = 3.0 / 10.0 = 30.0%
    res_partial = compute_skill_gap(required, [{"name": "Python", "level": "Beginner"}])
    assert res_partial["match_percentage"] == 30.0
    assert len(res_partial["improvement"]) == 1
    assert len(res_partial["missing"]) == 1


def test_skill_gap_analyze_route_with_ai_offline_fallback(client, app):
    register_and_login(client)
    with app.app_context():
        role = JobRole.query.filter_by(slug="backend-python").first()
        role_id = role.id

    with patch("app.services.ai_service.requests.post", side_effect=requests.exceptions.ConnectionError("offline")):
        resp = client.post(
            "/skill-gap/analyze",
            json={
                "job_role_id": role_id,
                "skills": [
                    {"name": "Python", "level": "Advanced"},
                    {"name": "Flask", "level": "Intermediate"},
                    {"name": "SQL", "level": "Beginner"},
                ],
                "use_ai": True,
            },
        )
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["ok"] is True
        assert body["ai_warning"] is not None
        assert body["analysis"]["match_percentage"] > 0
        assert len(body["analysis"]["roadmap"]) == 4
