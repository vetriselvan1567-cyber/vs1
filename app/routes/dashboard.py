"""Dashboard routes."""
from flask import Blueprint, render_template
from app.extensions import db
from app.models.user import UserProfile
from app.models.resume import Resume
from app.models.skill_gap import SkillAnalysis, JobRole
from app.models.interview import InterviewSession
from app.models.activity import Activity
from app.services.security import login_required, get_current_user

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def index():
    user = get_current_user()
    if user.profile is None:
        user.profile = UserProfile(user_id=user.id, is_completed=False)
        db.session.add(user.profile)
        db.session.commit()

    show_profile_modal = not bool(user.profile.is_completed)
    profile_roles = JobRole.query.order_by(JobRole.title.asc()).all() if show_profile_modal else []

    resumes = Resume.query.filter_by(user_id=user.id).order_by(Resume.updated_at.desc()).all()
    latest_resume = resumes[0] if resumes else None
    resume_completion = latest_resume.completion_percentage if latest_resume else 0

    analyses = SkillAnalysis.query.filter_by(user_id=user.id).order_by(SkillAnalysis.created_at.desc()).all()
    latest_analysis = analyses[0] if analyses else None
    latest_match = round(latest_analysis.match_percentage, 1) if latest_analysis else 0.0

    sessions = InterviewSession.query.filter_by(user_id=user.id).order_by(InterviewSession.created_at.desc()).all()
    completed_sessions = [s for s in sessions if s.average_score is not None]
    avg_interview_score = (
        round(sum(s.average_score for s in completed_sessions) / len(completed_sessions), 1)
        if completed_sessions
        else 0.0
    )

    # Overall Career Progress (weighted composite of Resume 35%, Skill Match 35%, Interview 30%)
    interview_pct = (avg_interview_score / 10.0) * 100.0 if completed_sessions else 0.0
    career_progress = int(round((resume_completion * 0.35) + (latest_match * 0.35) + (interview_pct * 0.30)))

    recent_activities = (
        Activity.query.filter_by(user_id=user.id)
        .order_by(Activity.created_at.desc())
        .limit(8)
        .all()
    )

    # Chart data: Skill match breakdown & Interview score trend
    trend_sessions = list(reversed(completed_sessions[:6]))
    score_trend_labels = [f"#{i+1} {s.category}" for i, s in enumerate(trend_sessions)]
    score_trend_values = [round(s.average_score, 1) for s in trend_sessions]

    return render_template(
        "dashboard/index.html",
        user=user,
        resumes=resumes,
        latest_resume=latest_resume,
        resume_completion=resume_completion,
        latest_analysis=latest_analysis,
        latest_match=latest_match,
        total_analyses=len(analyses),
        sessions=sessions,
        completed_sessions_count=len(completed_sessions),
        avg_interview_score=avg_interview_score,
        career_progress=career_progress,
        recent_activities=recent_activities,
        score_trend_labels=score_trend_labels,
        score_trend_values=score_trend_values,
        show_profile_modal=show_profile_modal,
        profile_roles=profile_roles,
    )
