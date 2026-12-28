"""Skill Gap Analyzer routes."""
import json
from flask import Blueprint, render_template, request, jsonify, abort, redirect, url_for, flash
from app.extensions import db
from app.models.skill_gap import JobRole, SkillAnalysis
from app.services.skill_gap_service import compute_skill_gap, build_deterministic_fallback_insights
from app.services.ai_service import analyze_skill_gap_insights, generate_learning_roadmap
from app.services.security import login_required, get_current_user, rate_limit, log_activity

skill_gap_bp = Blueprint("skill_gap", __name__, url_prefix="/skill-gap")


@skill_gap_bp.route("")
@login_required
def index():
    user = get_current_user()
    roles = JobRole.query.order_by(JobRole.title.asc()).all()
    history = (
        SkillAnalysis.query.filter_by(user_id=user.id)
        .order_by(SkillAnalysis.created_at.desc())
        .limit(10)
        .all()
    )
    latest_analysis = history[0] if history else None

    # Pre-populate skills from user's latest resume if no prior analysis
    default_skills = []
    if latest_analysis:
        default_skills = latest_analysis.entered_skills
    elif user.resumes:
        default_skills = [
            {"name": s.name, "level": s.proficiency}
            for s in user.resumes[0].skills[:12]
        ]

    return render_template(
        "skill_gap/index.html",
        user=user,
        roles=roles,
        history=history,
        latest_analysis=latest_analysis,
        default_skills=default_skills,
    )


@skill_gap_bp.route("/analyze", methods=["POST"])
@login_required
@rate_limit("ai", "RATE_LIMIT_AI_MAX")
def analyze():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    role_id = data.get("job_role_id")
    user_skills = data.get("skills") or []
    use_ai = bool(data.get("use_ai", True))

    if not role_id:
        return jsonify({"ok": False, "error": "Please select a target job role."}), 400
    role = db.session.get(JobRole, int(role_id))
    if role is None:
        return jsonify({"ok": False, "error": "Selected job role was not found."}), 404

    if not isinstance(user_skills, list) or len(user_skills) == 0:
        return jsonify({"ok": False, "error": "Please add at least one skill to analyze."}), 400

    cleaned_skills = []
    for item in user_skills[:40]:
        if isinstance(item, dict) and str(item.get("name", "")).strip():
            cleaned_skills.append({
                "name": str(item["name"]).strip()[:100],
                "level": str(item.get("level") or "Intermediate").strip().capitalize(),
            })

    if not cleaned_skills:
        return jsonify({"ok": False, "error": "Please enter at least one valid skill."}), 400

    gap = compute_skill_gap(role.required_skills, cleaned_skills)
    fallback = build_deterministic_fallback_insights(role.title, gap)

    strengths = fallback["strengths"]
    recommendations = fallback["recommendations"]
    roadmap = fallback["roadmap"]
    ai_warning = None

    if use_ai:
        insights_res = analyze_skill_gap_insights(
            role.title, gap["matched"], gap["improvement"], gap["missing"]
        )
        if insights_res["ok"]:
            strengths = insights_res["data"]["strengths"] or strengths
            recommendations = insights_res["data"]["recommendations"] or recommendations
        else:
            ai_warning = insights_res["error"]

        roadmap_res = generate_learning_roadmap(role.title, gap["missing"], gap["improvement"])
        if roadmap_res["ok"]:
            roadmap = roadmap_res["data"]["roadmap"] or roadmap
        elif not ai_warning:
            ai_warning = roadmap_res["error"]

    analysis = SkillAnalysis(
        user_id=user.id,
        job_role_id=role.id,
        role_title=role.title,
        entered_skills_json=json.dumps(cleaned_skills),
        match_percentage=gap["match_percentage"],
        matched_skills_json=json.dumps(gap["matched"]),
        improvement_skills_json=json.dumps(gap["improvement"]),
        missing_skills_json=json.dumps(gap["missing"]),
        strengths_json=json.dumps(strengths),
        recommendations_json=json.dumps(recommendations),
        roadmap_json=json.dumps(roadmap),
    )
    db.session.add(analysis)
    db.session.commit()

    log_activity(
        user.id,
        "skill_gap",
        f"Analyzed skill gap for {role.title}",
        f"Match score: {gap['match_percentage']}%",
    )

    return jsonify({
        "ok": True,
        "ai_warning": ai_warning,
        "analysis": {
            "id": analysis.id,
            "role_title": analysis.role_title,
            "match_percentage": analysis.match_percentage,
            "matched": gap["matched"],
            "improvement": gap["improvement"],
            "missing": gap["missing"],
            "strengths": strengths,
            "recommendations": recommendations,
            "roadmap": roadmap,
            "entered_skills": cleaned_skills,
            "created_at": analysis.created_at.strftime("%b %d, %Y %H:%M"),
        },
    })


@skill_gap_bp.route("/history/<int:analysis_id>")
@login_required
def get_history_item(analysis_id: int):
    user = get_current_user()
    analysis = db.session.get(SkillAnalysis, analysis_id)
    if analysis is None:
        abort(404)
    if analysis.user_id != user.id:
        abort(403)
    return jsonify({
        "ok": True,
        "analysis": {
            "id": analysis.id,
            "job_role_id": analysis.job_role_id,
            "role_title": analysis.role_title,
            "match_percentage": analysis.match_percentage,
            "matched": analysis.matched_skills,
            "improvement": analysis.improvement_skills,
            "missing": analysis.missing_skills,
            "strengths": analysis.strengths,
            "recommendations": analysis.recommendations,
            "roadmap": analysis.roadmap,
            "entered_skills": analysis.entered_skills,
            "created_at": analysis.created_at.strftime("%b %d, %Y %H:%M"),
        },
    })


@skill_gap_bp.route("/history/<int:analysis_id>/delete", methods=["POST"])
@login_required
def delete_history_item(analysis_id: int):
    user = get_current_user()
    analysis = db.session.get(SkillAnalysis, analysis_id)
    if analysis is None:
        abort(404)
    if analysis.user_id != user.id:
        abort(403)
    db.session.delete(analysis)
    db.session.commit()
    flash("Skill analysis removed from history.", "info")
    return redirect(url_for("skill_gap.index"))
