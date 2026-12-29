"""Resume Builder routes: CRUD, duplicate, live save API, AI assistance, and PDF download."""
from io import BytesIO
import re
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
    send_file,
    abort,
)
from app.extensions import db
from app.models.resume import Resume, Education, Skill, Project, Certification
from app.services.ai_service import generate_resume_objective, enhance_resume_content
from app.services.pdf_service import generate_resume_pdf
from app.services.security import login_required, get_current_user, rate_limit, log_activity

resume_bp = Blueprint("resume", __name__, url_prefix="/resumes")


def _get_owned_resume(resume_id: int, user_id: int) -> Resume:
    resume = db.session.get(Resume, resume_id)
    if resume is None:
        abort(404)
    if resume.user_id != user_id:
        abort(403)
    return resume


@resume_bp.route("")
@login_required
def list_resumes():
    user = get_current_user()
    resumes = Resume.query.filter_by(user_id=user.id).order_by(Resume.updated_at.desc()).all()
    return render_template("resume/list.html", user=user, resumes=resumes)


@resume_bp.route("/create", methods=["POST"])
@login_required
def create_resume():
    user = get_current_user()
    title = (request.form.get("title") or "My Career Resume").strip()[:200] or "My Career Resume"
    template_name = (request.form.get("template_name") or "modern").lower()
    if template_name not in {"classic", "modern", "minimal"}:
        template_name = "modern"

    profile = user.profile
    resume = Resume(
        user_id=user.id,
        title=title,
        template_name=template_name,
        full_name=user.full_name,
        email=user.email,
        phone=profile.phone if profile else "",
        location=profile.location if profile else "",
        linkedin_url=profile.linkedin_url if profile else "",
        github_url=profile.github_url if profile else "",
        portfolio_url=profile.portfolio_url if profile else "",
    )
    db.session.add(resume)
    db.session.commit()

    log_activity(user.id, "resume", f"Created resume '{resume.title}'", f"Template: {template_name.capitalize()}")
    flash(f"Created '{resume.title}'. Start filling in your details!", "success")
    return redirect(url_for("resume.edit_resume", resume_id=resume.id))


@resume_bp.route("/<int:resume_id>/edit")
@login_required
def edit_resume(resume_id: int):
    user = get_current_user()
    resume = _get_owned_resume(resume_id, user.id)
    target_role = user.profile.target_role if user.profile else "Software Developer"
    return render_template(
        "resume/builder.html",
        user=user,
        resume=resume,
        resume_json=resume.to_dict(),
        target_role=target_role,
    )


@resume_bp.route("/<int:resume_id>/save", methods=["POST"])
@login_required
def save_resume(resume_id: int):
    user = get_current_user()
    resume = _get_owned_resume(resume_id, user.id)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "error": "Invalid JSON payload."}), 400

    title = str(data.get("title") or "").strip()[:200]
    if not title:
        return jsonify({"ok": False, "error": "Resume title cannot be empty."}), 400

    template_name = str(data.get("template_name") or "modern").lower()
    if template_name not in {"classic", "modern", "minimal"}:
        template_name = "modern"

    resume.title = title
    resume.template_name = template_name
    resume.full_name = str(data.get("full_name") or "").strip()[:150]
    resume.email = str(data.get("email") or "").strip()[:255]
    resume.phone = str(data.get("phone") or "").strip()[:40]
    resume.location = str(data.get("location") or "").strip()[:150]
    resume.linkedin_url = str(data.get("linkedin_url") or "").strip()[:255]
    resume.github_url = str(data.get("github_url") or "").strip()[:255]
    resume.portfolio_url = str(data.get("portfolio_url") or "").strip()[:255]
    resume.career_objective = str(data.get("career_objective") or "").strip()[:2500]
    resume.internships = str(data.get("internships") or "").strip()[:4000]
    resume.achievements = str(data.get("achievements") or "").strip()[:3000]

    # Replace child collections cleanly
    resume.educations.clear()
    for edu in (data.get("educations") or [])[:15]:
        if not isinstance(edu, dict):
            continue
        inst = str(edu.get("institution") or "").strip()[:200]
        deg = str(edu.get("degree") or "").strip()[:150]
        if not inst and not deg:
            continue
        resume.educations.append(
            Education(
                institution=inst or "Institution",
                degree=deg or "Degree",
                field_of_study=str(edu.get("field_of_study") or "").strip()[:150],
                start_year=str(edu.get("start_year") or "").strip()[:20],
                end_year=str(edu.get("end_year") or "").strip()[:20],
                gpa_or_percentage=str(edu.get("gpa_or_percentage") or "").strip()[:40],
                description=str(edu.get("description") or "").strip()[:1000],
            )
        )

    resume.skills.clear()
    for sk in (data.get("skills") or [])[:60]:
        if not isinstance(sk, dict):
            continue
        name = str(sk.get("name") or "").strip()[:100]
        if not name:
            continue
        cat = str(sk.get("category") or "technical").lower()
        if cat not in {"technical", "soft"}:
            cat = "technical"
        prof = str(sk.get("proficiency") or "Intermediate").capitalize()
        if prof not in {"Beginner", "Intermediate", "Advanced"}:
            prof = "Intermediate"
        resume.skills.append(Skill(name=name, category=cat, proficiency=prof))

    resume.projects.clear()
    for proj in (data.get("projects") or [])[:15]:
        if not isinstance(proj, dict):
            continue
        ptitle = str(proj.get("title") or "").strip()[:200]
        if not ptitle:
            continue
        resume.projects.append(
            Project(
                title=ptitle,
                tech_stack=str(proj.get("tech_stack") or "").strip()[:255],
                project_url=str(proj.get("project_url") or "").strip()[:255],
                description=str(proj.get("description") or "").strip()[:2000],
                highlights=str(proj.get("highlights") or "").strip()[:1500],
            )
        )

    resume.certifications.clear()
    for cert in (data.get("certifications") or [])[:20]:
        if not isinstance(cert, dict):
            continue
        cname = str(cert.get("name") or "").strip()[:200]
        if not cname:
            continue
        resume.certifications.append(
            Certification(
                name=cname,
                issuer=str(cert.get("issuer") or "").strip()[:150],
                issue_date=str(cert.get("issue_date") or "").strip()[:50],
                credential_url=str(cert.get("credential_url") or "").strip()[:255],
            )
        )

    db.session.commit()
    return jsonify({"ok": True, "resume": resume.to_dict()})


@resume_bp.route("/<int:resume_id>/duplicate", methods=["POST"])
@login_required
def duplicate_resume(resume_id: int):
    user = get_current_user()
    src = _get_owned_resume(resume_id, user.id)

    copy = Resume(
        user_id=user.id,
        title=f"{src.title} (Copy)"[:200],
        template_name=src.template_name,
        full_name=src.full_name,
        email=src.email,
        phone=src.phone,
        location=src.location,
        linkedin_url=src.linkedin_url,
        github_url=src.github_url,
        portfolio_url=src.portfolio_url,
        career_objective=src.career_objective,
        internships=src.internships,
        achievements=src.achievements,
    )
    for edu in src.educations:
        copy.educations.append(
            Education(
                institution=edu.institution,
                degree=edu.degree,
                field_of_study=edu.field_of_study,
                start_year=edu.start_year,
                end_year=edu.end_year,
                gpa_or_percentage=edu.gpa_or_percentage,
                description=edu.description,
            )
        )
    for sk in src.skills:
        copy.skills.append(Skill(name=sk.name, category=sk.category, proficiency=sk.proficiency))
    for proj in src.projects:
        copy.projects.append(
            Project(
                title=proj.title,
                tech_stack=proj.tech_stack,
                project_url=proj.project_url,
                description=proj.description,
                highlights=proj.highlights,
            )
        )
    for cert in src.certifications:
        copy.certifications.append(
            Certification(
                name=cert.name,
                issuer=cert.issuer,
                issue_date=cert.issue_date,
                credential_url=cert.credential_url,
            )
        )

    db.session.add(copy)
    db.session.commit()
    log_activity(user.id, "resume", f"Duplicated resume '{src.title}'", f"New copy: '{copy.title}'")
    flash(f"Duplicated '{src.title}' as '{copy.title}'.", "success")
    return redirect(url_for("resume.list_resumes"))


@resume_bp.route("/<int:resume_id>/delete", methods=["POST"])
@login_required
def delete_resume(resume_id: int):
    user = get_current_user()
    resume = _get_owned_resume(resume_id, user.id)
    title = resume.title
    db.session.delete(resume)
    db.session.commit()
    log_activity(user.id, "resume", f"Deleted resume '{title}'", "Removed from workspace")
    flash(f"Deleted resume '{title}'.", "info")
    return redirect(url_for("resume.list_resumes"))


@resume_bp.route("/<int:resume_id>/pdf")
@login_required
def download_pdf(resume_id: int):
    user = get_current_user()
    resume = _get_owned_resume(resume_id, user.id)
    pdf_bytes = generate_resume_pdf(resume)
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", resume.title or "resume").strip("_") or "resume"
    log_activity(
        user.id,
        "resume",
        f"Exported '{resume.title}' as PDF",
        f"Template: {resume.template_name.capitalize()}",
    )
    return send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{safe_name}.pdf",
    )


@resume_bp.route("/ai/objective", methods=["POST"])
@login_required
@rate_limit("ai", "RATE_LIMIT_AI_MAX")
def ai_objective():
    data = request.get_json(silent=True) or {}
    result = generate_resume_objective(data)
    status = 200 if result["ok"] else 503
    return jsonify(result), status


@resume_bp.route("/ai/enhance", methods=["POST"])
@login_required
@rate_limit("ai", "RATE_LIMIT_AI_MAX")
def ai_enhance():
    data = request.get_json(silent=True) or {}
    section = str(data.get("section") or "Project")
    text = str(data.get("text") or "")
    target_role = str(data.get("target_role") or "")
    result = enhance_resume_content(section, text, target_role)
    status = 200 if result["ok"] else 503
    return jsonify(result), status
