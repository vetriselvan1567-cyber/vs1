"""Database models for Resume and its sections."""
from app.extensions import db
from app.models.user import utcnow


class Resume(db.Model):
    __tablename__ = "resumes"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False, default="Untitled Resume")
    template_name = db.Column(db.String(30), nullable=False, default="modern")  # classic, modern, minimal

    # Personal Info
    full_name = db.Column(db.String(150), nullable=False, default="")
    email = db.Column(db.String(255), nullable=False, default="")
    phone = db.Column(db.String(40), nullable=False, default="")
    location = db.Column(db.String(150), nullable=False, default="")
    linkedin_url = db.Column(db.String(255), nullable=False, default="")
    github_url = db.Column(db.String(255), nullable=False, default="")
    portfolio_url = db.Column(db.String(255), nullable=False, default="")

    # Narrative sections
    career_objective = db.Column(db.Text, nullable=False, default="")
    internships = db.Column(db.Text, nullable=False, default="")
    achievements = db.Column(db.Text, nullable=False, default="")

    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = db.relationship("User", back_populates="resumes")
    educations = db.relationship(
        "Education",
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="Education.id.asc()",
    )
    skills = db.relationship(
        "Skill",
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="Skill.id.asc()",
    )
    projects = db.relationship(
        "Project",
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="Project.id.asc()",
    )
    certifications = db.relationship(
        "Certification",
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="Certification.id.asc()",
    )

    @property
    def completion_percentage(self) -> int:
        checks = [
            bool(self.full_name.strip() and self.email.strip()),
            bool(self.career_objective.strip()),
            len(self.educations) > 0,
            len(self.skills) > 0,
            len(self.projects) > 0,
            bool(self.certifications or self.internships.strip() or self.achievements.strip()),
        ]
        return int(round((sum(checks) / len(checks)) * 100))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "template_name": self.template_name,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "location": self.location,
            "linkedin_url": self.linkedin_url,
            "github_url": self.github_url,
            "portfolio_url": self.portfolio_url,
            "career_objective": self.career_objective,
            "internships": self.internships,
            "achievements": self.achievements,
            "completion_percentage": self.completion_percentage,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "educations": [e.to_dict() for e in self.educations],
            "skills": [s.to_dict() for s in self.skills],
            "projects": [p.to_dict() for p in self.projects],
            "certifications": [c.to_dict() for c in self.certifications],
        }


class Education(db.Model):
    __tablename__ = "educations"

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    institution = db.Column(db.String(200), nullable=False)
    degree = db.Column(db.String(150), nullable=False)
    field_of_study = db.Column(db.String(150), nullable=False, default="")
    start_year = db.Column(db.String(20), nullable=False, default="")
    end_year = db.Column(db.String(20), nullable=False, default="")
    gpa_or_percentage = db.Column(db.String(40), nullable=False, default="")
    description = db.Column(db.Text, nullable=False, default="")

    resume = db.relationship("Resume", back_populates="educations")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "institution": self.institution,
            "degree": self.degree,
            "field_of_study": self.field_of_study,
            "start_year": self.start_year,
            "end_year": self.end_year,
            "gpa_or_percentage": self.gpa_or_percentage,
            "description": self.description,
        }


class Skill(db.Model):
    __tablename__ = "skills"

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(30), nullable=False, default="technical")  # technical | soft
    proficiency = db.Column(db.String(30), nullable=False, default="Intermediate")

    resume = db.relationship("Resume", back_populates="skills")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "proficiency": self.proficiency,
        }


class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    tech_stack = db.Column(db.String(255), nullable=False, default="")
    project_url = db.Column(db.String(255), nullable=False, default="")
    description = db.Column(db.Text, nullable=False, default="")
    highlights = db.Column(db.Text, nullable=False, default="")

    resume = db.relationship("Resume", back_populates="projects")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "tech_stack": self.tech_stack,
            "project_url": self.project_url,
            "description": self.description,
            "highlights": self.highlights,
        }


class Certification(db.Model):
    __tablename__ = "certifications"

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    issuer = db.Column(db.String(150), nullable=False, default="")
    issue_date = db.Column(db.String(50), nullable=False, default="")
    credential_url = db.Column(db.String(255), nullable=False, default="")

    resume = db.relationship("Resume", back_populates="certifications")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "issuer": self.issuer,
            "issue_date": self.issue_date,
            "credential_url": self.credential_url,
        }
