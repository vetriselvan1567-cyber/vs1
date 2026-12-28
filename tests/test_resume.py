"""Tests for Resume Builder CRUD, PDF generation across templates, and AI integration."""
import requests
from unittest.mock import patch
from tests.conftest import register_and_login


def test_resume_crud_and_pdf_templates(client):
    register_and_login(client)

    # Create resume
    resp = client.post(
        "/resumes/create",
        data={"title": "Python Backend CV", "template_name": "modern"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Resume Builder" in resp.data

    # Save full resume data
    for tpl in ["classic", "modern", "minimal"]:
        save_resp = client.post(
            "/resumes/1/save",
            json={
                "title": "Python Backend CV",
                "template_name": tpl,
                "full_name": "Ananya Sharma",
                "email": "ananya@example.com",
                "phone": "+91 9876543210",
                "location": "Bengaluru, India",
                "career_objective": "Motivated B.E. CSE graduate seeking a Backend Python Developer role.",
                "internships": "Software Intern at Acme Tech (May 2026 - Jul 2026)",
                "achievements": "Winner, Smart Campus Hackathon 2026",
                "educations": [
                    {
                        "institution": "VTU College of Engineering",
                        "degree": "B.E. Computer Science",
                        "start_year": "2022",
                        "end_year": "2026",
                        "gpa_or_percentage": "8.9 CGPA",
                    }
                ],
                "skills": [
                    {"name": "Python", "category": "technical", "proficiency": "Advanced"},
                    {"name": "Communication", "category": "soft", "proficiency": "Intermediate"},
                ],
                "projects": [
                    {
                        "title": "AI Career Companion",
                        "tech_stack": "Flask, SQLite, Ollama",
                        "description": "Built a full-stack career platform.",
                    }
                ],
                "certifications": [
                    {"name": "Python Foundations", "issuer": "Coursera", "issue_date": "2025"}
                ],
            },
        )
        assert save_resp.status_code == 200
        assert save_resp.get_json()["resume"]["completion_percentage"] == 100

        # Download PDF in each template
        pdf_resp = client.get("/resumes/1/pdf")
        assert pdf_resp.status_code == 200
        assert pdf_resp.mimetype == "application/pdf"
        assert pdf_resp.data.startswith(b"%PDF")

    # Duplicate resume
    dup_resp = client.post("/resumes/1/duplicate", follow_redirects=True)
    assert dup_resp.status_code == 200
    assert b"Python Backend CV (Copy)" in dup_resp.data

    # Delete duplicated resume
    del_resp = client.post("/resumes/2/delete", follow_redirects=True)
    assert del_resp.status_code == 200


def test_resume_ai_objective_and_ollama_offline(client):
    register_and_login(client)

    # Mocked Ollama success
    with patch("app.services.ai_service.requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "response": '{"objective": "Detail-oriented CSE graduate skilled in Python and Flask."}'
        }
        resp = client.post(
            "/resumes/ai/objective",
            json={"target_role": "Backend Python Developer", "skills": ["Python", "Flask"]},
        )
        assert resp.status_code == 200
        assert resp.get_json()["data"]["objective"].startswith("Detail-oriented")

    # Ollama connection error handled gracefully
    with patch("app.services.ai_service.requests.post", side_effect=requests.exceptions.ConnectionError("refused")):
        resp = client.post(
            "/resumes/ai/enhance",
            json={"section": "Project", "text": "Built a Flask app."},
        )
        assert resp.status_code == 503
        body = resp.get_json()
        assert body["ok"] is False
        assert "Ollama is not running" in body["error"]
