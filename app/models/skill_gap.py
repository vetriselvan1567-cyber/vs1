"""Database models for Job Roles, Required Skills, and Skill Gap Analyses."""
import json
from app.extensions import db
from app.models.user import utcnow


class JobRole(db.Model):
    __tablename__ = "job_roles"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), unique=True, nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(80), nullable=False, default="Software Engineering")
    description = db.Column(db.Text, nullable=False, default="")

    required_skills = db.relationship(
        "JobRoleSkill",
        back_populates="job_role",
        cascade="all, delete-orphan",
        order_by="JobRoleSkill.weight.desc()",
    )
    analyses = db.relationship("SkillAnalysis", back_populates="job_role")


class JobRoleSkill(db.Model):
    __tablename__ = "job_role_skills"

    id = db.Column(db.Integer, primary_key=True)
    job_role_id = db.Column(db.Integer, db.ForeignKey("job_roles.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = db.Column(db.String(100), nullable=False)
    weight = db.Column(db.Integer, nullable=False, default=3)  # 1 to 5
    recommended_level = db.Column(db.String(30), nullable=False, default="Intermediate")
    category = db.Column(db.String(50), nullable=False, default="Core")

    job_role = db.relationship("JobRole", back_populates="required_skills")


class SkillAnalysis(db.Model):
    __tablename__ = "skill_analyses"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_role_id = db.Column(db.Integer, db.ForeignKey("job_roles.id", ondelete="SET NULL"), nullable=True)
    role_title = db.Column(db.String(150), nullable=False)

    entered_skills_json = db.Column(db.Text, nullable=False, default="[]")
    match_percentage = db.Column(db.Float, nullable=False, default=0.0)
    matched_skills_json = db.Column(db.Text, nullable=False, default="[]")
    improvement_skills_json = db.Column(db.Text, nullable=False, default="[]")
    missing_skills_json = db.Column(db.Text, nullable=False, default="[]")
    strengths_json = db.Column(db.Text, nullable=False, default="[]")
    recommendations_json = db.Column(db.Text, nullable=False, default="[]")
    roadmap_json = db.Column(db.Text, nullable=False, default="[]")

    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    user = db.relationship("User", back_populates="skill_analyses")
    job_role = db.relationship("JobRole", back_populates="analyses")

    @property
    def entered_skills(self) -> list:
        return json.loads(self.entered_skills_json or "[]")

    @property
    def matched_skills(self) -> list:
        return json.loads(self.matched_skills_json or "[]")

    @property
    def improvement_skills(self) -> list:
        return json.loads(self.improvement_skills_json or "[]")

    @property
    def missing_skills(self) -> list:
        return json.loads(self.missing_skills_json or "[]")

    @property
    def strengths(self) -> list:
        return json.loads(self.strengths_json or "[]")

    @property
    def recommendations(self) -> list:
        return json.loads(self.recommendations_json or "[]")

    @property
    def roadmap(self) -> list:
        return json.loads(self.roadmap_json or "[]")
