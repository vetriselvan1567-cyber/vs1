"""ReportLab PDF generator for Classic, Modern, and Minimal A4 resume templates."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _esc(text: str | None) -> str:
    return escape((text or "").strip()).replace("\n", "<br/>")


def generate_resume_pdf(resume) -> bytes:
    """Render a Resume model instance to A4 PDF bytes in its selected template."""
    buffer = BytesIO()
    template = (resume.template_name or "modern").lower()
    if template not in {"classic", "modern", "minimal"}:
        template = "modern"

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=resume.title or "Resume",
        author=resume.full_name or "AI Career Companion",
    )

    styles = getSampleStyleSheet()
    primary_color = colors.HexColor("#4F46E5") if template == "modern" else (
        colors.HexColor("#1E293B") if template == "classic" else colors.HexColor("#111827")
    )
    muted_color = colors.HexColor("#475569")
    border_color = colors.HexColor("#CBD5E1")

    name_font = "Times-Bold" if template == "classic" else "Helvetica-Bold"
    body_font = "Times-Roman" if template == "classic" else "Helvetica"
    bold_font = "Times-Bold" if template == "classic" else "Helvetica-Bold"

    name_style = ParagraphStyle(
        "ResumeName",
        parent=styles["Normal"],
        fontName=name_font,
        fontSize=20 if template != "minimal" else 18,
        leading=24,
        textColor=primary_color,
        alignment=TA_CENTER if template == "classic" else TA_LEFT,
        spaceAfter=3,
    )
    contact_style = ParagraphStyle(
        "ResumeContact",
        parent=styles["Normal"],
        fontName=body_font,
        fontSize=9,
        leading=13,
        textColor=muted_color,
        alignment=TA_CENTER if template == "classic" else TA_LEFT,
        spaceAfter=8,
    )
    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Normal"],
        fontName=bold_font,
        fontSize=11,
        leading=14,
        textColor=primary_color,
        spaceBefore=8,
        spaceAfter=3,
    )
    item_title_style = ParagraphStyle(
        "ItemTitle",
        parent=styles["Normal"],
        fontName=bold_font,
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=1,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontName=body_font,
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        "MetaText",
        parent=styles["Normal"],
        fontName=body_font,
        fontSize=8.5,
        leading=12,
        textColor=muted_color,
        spaceAfter=2,
    )

    story = []

    # Header
    display_name = resume.full_name.strip() or "Your Name"
    story.append(Paragraph(_esc(display_name), name_style))

    contact_parts = [
        p.strip()
        for p in [
            resume.email,
            resume.phone,
            resume.location,
            resume.linkedin_url,
            resume.github_url,
            resume.portfolio_url,
        ]
        if p and p.strip()
    ]
    if contact_parts:
        story.append(Paragraph(_esc("  |  ".join(contact_parts)), contact_style))

    if template == "modern":
        story.append(HRFlowable(width="100%", thickness=1.5, color=primary_color, spaceAfter=6))
    elif template == "classic":
        story.append(HRFlowable(width="100%", thickness=0.8, color=colors.black, spaceAfter=6))
    else:
        story.append(HRFlowable(width="100%", thickness=0.5, color=border_color, spaceAfter=6))

    def add_section_header(title_text: str):
        label = title_text.upper() if template in {"classic", "modern"} else title_text
        story.append(Paragraph(_esc(label), section_style))
        if template != "minimal":
            story.append(HRFlowable(width="100%", thickness=0.5, color=border_color, spaceAfter=4))

    # Career Objective
    if resume.career_objective.strip():
        add_section_header("Career Objective")
        story.append(Paragraph(_esc(resume.career_objective), body_style))

    # Education
    if resume.educations:
        add_section_header("Education")
        for edu in resume.educations:
            degree_line = f"{edu.degree}" + (f" in {edu.field_of_study}" if edu.field_of_study else "")
            years = " - ".join([y for y in [edu.start_year, edu.end_year] if y.strip()])
            right_meta = " | ".join([m for m in [years, edu.gpa_or_percentage] if m.strip()])

            if right_meta:
                tbl = Table(
                    [[Paragraph(_esc(degree_line), item_title_style), Paragraph(_esc(right_meta), meta_style)]],
                    colWidths=["70%", "30%"],
                )
                tbl.setStyle(TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                ]))
                story.append(tbl)
            else:
                story.append(Paragraph(_esc(degree_line), item_title_style))

            story.append(Paragraph(_esc(edu.institution), meta_style))
            if edu.description.strip():
                story.append(Paragraph(_esc(edu.description), body_style))
            story.append(Spacer(1, 2))

    # Skills
    if resume.skills:
        add_section_header("Skills")
        tech_skills = [f"{s.name} ({s.proficiency})" for s in resume.skills if s.category == "technical"]
        soft_skills = [s.name for s in resume.skills if s.category == "soft"]
        if tech_skills:
            story.append(Paragraph(f"<b>Technical:</b> {_esc(', '.join(tech_skills))}", body_style))
        if soft_skills:
            story.append(Paragraph(f"<b>Soft Skills:</b> {_esc(', '.join(soft_skills))}", body_style))

    # Projects
    if resume.projects:
        add_section_header("Projects")
        for proj in resume.projects:
            header = proj.title
            if proj.tech_stack.strip():
                header += f" — {proj.tech_stack}"
            story.append(Paragraph(_esc(header), item_title_style))
            if proj.project_url.strip():
                story.append(Paragraph(_esc(proj.project_url), meta_style))
            if proj.description.strip():
                story.append(Paragraph(_esc(proj.description), body_style))
            if proj.highlights.strip():
                story.append(Paragraph(_esc(proj.highlights), body_style))
            story.append(Spacer(1, 2))

    # Internships / Experience
    if resume.internships.strip():
        add_section_header("Internships & Experience")
        story.append(Paragraph(_esc(resume.internships), body_style))

    # Certifications
    if resume.certifications:
        add_section_header("Certifications")
        for cert in resume.certifications:
            line = cert.name
            if cert.issuer.strip():
                line += f" — {cert.issuer}"
            if cert.issue_date.strip():
                line += f" ({cert.issue_date})"
            story.append(Paragraph(f"• {_esc(line)}", body_style))

    # Achievements
    if resume.achievements.strip():
        add_section_header("Achievements")
        story.append(Paragraph(_esc(resume.achievements), body_style))

    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
