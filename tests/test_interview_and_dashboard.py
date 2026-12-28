"""Tests for Interview Preparation flow and Dashboard data integration."""
import requests
from unittest.mock import patch
from tests.conftest import register_and_login


def test_interview_full_session_and_dashboard_stats(client):
    register_and_login(client)

    # Start interview with mocked AI questions
    with patch("app.services.ai_service.requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "response": '{"questions": [{"question": "Explain Python GIL.", "topic_hint": "Concurrency"}, {"question": "What is REST?", "topic_hint": "APIs"}, {"question": "Explain SQL joins.", "topic_hint": "Databases"}]}'
        }
        start_resp = client.post(
            "/interview/start",
            json={"job_role": "Backend Python Developer", "category": "Technical", "difficulty": "Medium", "count": 3},
        )
        assert start_resp.status_code == 200
        sess = start_resp.get_json()["session"]
        assert sess["total_questions"] == 3
        q1_id = sess["questions"][0]["id"]

    # Submit answer with mocked AI evaluation
    with patch("app.services.ai_service.requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "response": '{"score": 8.5, "strengths": ["Clear explanation"], "improvements": ["Mention multiprocessing"], "feedback": "Solid answer.", "sample_answer": "The GIL is a mutex..."}'
        }
        ans_resp = client.post(
            f"/interview/session/{sess['id']}/answer",
            json={"question_id": q1_id, "answer_text": "The Global Interpreter Lock allows one thread to execute Python bytecode at a time."},
        )
        assert ans_resp.status_code == 200
        body = ans_resp.get_json()
        assert body["evaluation"]["score"] == 8.5
        assert body["session"]["average_score"] == 8.5

    # Dashboard renders real score
    dash_resp = client.get("/dashboard")
    assert dash_resp.status_code == 200
    assert b"8.5 / 10" in dash_resp.data


def test_interview_ai_unavailable_handling(client):
    register_and_login(client)
    with patch("app.services.ai_service.requests.post", side_effect=requests.exceptions.ConnectionError("offline")):
        resp = client.post(
            "/interview/start",
            json={"job_role": "Data Analyst", "category": "Technical", "difficulty": "Easy", "count": 3},
        )
        assert resp.status_code == 503
        assert "Ollama is not running" in resp.get_json()["error"]
