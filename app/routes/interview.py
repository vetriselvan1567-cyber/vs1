"""AI Interview Preparation routes."""
import json
from flask import Blueprint, render_template, request, jsonify, abort, redirect, url_for, flash
from app.extensions import db
from app.models.user import utcnow
from app.models.skill_gap import JobRole
from app.models.interview import InterviewSession, InterviewQuestion, InterviewAnswer
from app.services.ai_service import generate_interview_questions, evaluate_interview_answer
from app.services.security import login_required, get_current_user, rate_limit, log_activity

interview_bp = Blueprint("interview", __name__, url_prefix="/interview")


def _serialize_session(sess: InterviewSession) -> dict:
    questions_out = []
    for q in sess.questions:
        ans = q.answer
        questions_out.append({
            "id": q.id,
            "order": q.question_order,
            "question_text": q.question_text,
            "topic_hint": q.topic_hint,
            "answer": {
                "answer_text": ans.answer_text,
                "score": ans.score,
                "strengths": ans.strengths,
                "improvements": ans.improvements,
                "feedback": ans.feedback_text,
                "sample_answer": ans.sample_answer,
                "evaluated_by_ai": ans.evaluated_by_ai,
            } if ans else None,
        })
    return {
        "id": sess.id,
        "job_role": sess.job_role,
        "category": sess.category,
        "difficulty": sess.difficulty,
        "status": sess.status,
        "total_questions": sess.total_questions,
        "answered_count": sess.answered_count,
        "average_score": sess.average_score,
        "created_at": sess.created_at.strftime("%b %d, %Y %H:%M"),
        "questions": questions_out,
    }


@interview_bp.route("")
@login_required
def index():
    user = get_current_user()
    roles = JobRole.query.order_by(JobRole.title.asc()).all()
    sessions = (
        InterviewSession.query.filter_by(user_id=user.id)
        .order_by(InterviewSession.created_at.desc())
        .all()
    )
    completed = [s for s in sessions if s.average_score is not None]
    trend_sessions = list(reversed(completed[:10]))
    trend_labels = [f"{s.created_at.strftime('%b %d')} ({s.category[:4]})" for s in trend_sessions]
    trend_scores = [round(s.average_score, 1) for s in trend_sessions]

    return render_template(
        "interview/index.html",
        user=user,
        roles=roles,
        sessions=sessions,
        trend_labels=trend_labels,
        trend_scores=trend_scores,
    )


@interview_bp.route("/start", methods=["POST"])
@login_required
@rate_limit("ai", "RATE_LIMIT_AI_MAX")
def start_session():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    job_role = str(data.get("job_role") or "Backend Python Developer").strip()[:150]
    category = str(data.get("category") or "Technical").strip()[:50]
    difficulty = str(data.get("difficulty") or "Medium").strip().capitalize()
    count = int(data.get("count") or 5)
    count = max(3, min(count, 8))

    if difficulty not in {"Easy", "Medium", "Hard"}:
        difficulty = "Medium"

    ai_res = generate_interview_questions(job_role, category, difficulty, count=count)
    if not ai_res["ok"]:
        return jsonify({"ok": False, "error": ai_res["error"]}), 503

    questions_data = ai_res["data"]["questions"]
    sess = InterviewSession(
        user_id=user.id,
        job_role=job_role,
        category=category,
        difficulty=difficulty,
        status="in_progress",
        total_questions=len(questions_data),
    )
    db.session.add(sess)
    db.session.flush()

    for idx, q_item in enumerate(questions_data, start=1):
        db.session.add(
            InterviewQuestion(
                session_id=sess.id,
                question_order=idx,
                question_text=q_item["question"],
                topic_hint=q_item.get("topic_hint", ""),
            )
        )
    db.session.commit()

    log_activity(
        user.id,
        "interview",
        f"Started {difficulty} {category} interview",
        f"Target role: {job_role} ({len(questions_data)} questions)",
    )
    return jsonify({"ok": True, "session": _serialize_session(sess)})


@interview_bp.route("/session/<int:session_id>")
@login_required
def get_session(session_id: int):
    user = get_current_user()
    sess = db.session.get(InterviewSession, session_id)
    if sess is None:
        abort(404)
    if sess.user_id != user.id:
        abort(403)
    return jsonify({"ok": True, "session": _serialize_session(sess)})


@interview_bp.route("/session/<int:session_id>/answer", methods=["POST"])
@login_required
@rate_limit("ai", "RATE_LIMIT_AI_MAX")
def submit_answer(session_id: int):
    user = get_current_user()
    sess = db.session.get(InterviewSession, session_id)
    if sess is None:
        abort(404)
    if sess.user_id != user.id:
        abort(403)

    data = request.get_json(silent=True) or {}
    question_id = data.get("question_id")
    answer_text = str(data.get("answer_text") or "").strip()
    if not question_id or not answer_text:
        return jsonify({"ok": False, "error": "Please provide an answer before submitting."}), 400

    question = db.session.get(InterviewQuestion, int(question_id))
    if question is None or question.session_id != sess.id:
        return jsonify({"ok": False, "error": "Question not found in this session."}), 404

    eval_res = evaluate_interview_answer(
        sess.job_role, sess.category, sess.difficulty, question.question_text, answer_text
    )

    if eval_res["ok"]:
        ev = eval_res["data"]
        evaluated_by_ai = True
        ai_warning = None
    else:
        # Save answer even if Ollama is offline, with clear fallback message (NFR-08)
        ev = {
            "score": 0.0,
            "strengths": ["Your answer has been saved locally."],
            "improvements": ["Restart Ollama to receive AI evaluation for this answer."],
            "feedback": eval_res["error"],
            "sample_answer": "",
        }
        evaluated_by_ai = False
        ai_warning = eval_res["error"]

    if question.answer is None:
        ans = InterviewAnswer(
            question_id=question.id,
            answer_text=answer_text,
            score=ev["score"],
            strengths_json=json.dumps(ev["strengths"]),
            improvements_json=json.dumps(ev["improvements"]),
            feedback_text=ev["feedback"],
            sample_answer=ev["sample_answer"],
            evaluated_by_ai=evaluated_by_ai,
        )
        question.answer = ans
        db.session.add(ans)
    else:
        question.answer.answer_text = answer_text
        question.answer.score = ev["score"]
        question.answer.strengths_json = json.dumps(ev["strengths"])
        question.answer.improvements_json = json.dumps(ev["improvements"])
        question.answer.feedback_text = ev["feedback"]
        question.answer.sample_answer = ev["sample_answer"]
        question.answer.evaluated_by_ai = evaluated_by_ai

    db.session.flush()

    # Recompute session average score & completion status
    scored = [q.answer.score for q in sess.questions if q.answer is not None and q.answer.evaluated_by_ai]
    sess.average_score = round(sum(scored) / len(scored), 1) if scored else None
    if sess.answered_count >= sess.total_questions:
        sess.status = "completed"
        sess.completed_at = utcnow()
        log_activity(
            user.id,
            "interview",
            f"Completed {sess.category} interview ({sess.job_role})",
            f"Average score: {sess.average_score or 'Pending'} / 10",
        )

    db.session.commit()
    return jsonify({
        "ok": True,
        "ai_warning": ai_warning,
        "evaluation": {
            "score": ev["score"],
            "strengths": ev["strengths"],
            "improvements": ev["improvements"],
            "feedback": ev["feedback"],
            "sample_answer": ev["sample_answer"],
            "evaluated_by_ai": evaluated_by_ai,
        },
        "session": _serialize_session(sess),
    })


@interview_bp.route("/session/<int:session_id>/delete", methods=["POST"])
@login_required
def delete_session(session_id: int):
    user = get_current_user()
    sess = db.session.get(InterviewSession, session_id)
    if sess is None:
        abort(404)
    if sess.user_id != user.id:
        abort(403)
    db.session.delete(sess)
    db.session.commit()
    flash("Interview session deleted.", "info")
    return redirect(url_for("interview.index"))
