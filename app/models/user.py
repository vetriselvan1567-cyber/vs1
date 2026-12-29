"""Database models for User and UserProfile."""
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(150), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships (cascade delete)
    profile = db.relationship(
        "UserProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="joined",
    )
    resumes = db.relationship(
        "Resume",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="Resume.updated_at.desc()",
    )
    skill_analyses = db.relationship(
        "SkillAnalysis",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="SkillAnalysis.created_at.desc()",
    )
    interview_sessions = db.relationship(
        "InterviewSession",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="InterviewSession.created_at.desc()",
    )
    activities = db.relationship(
        "Activity",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="Activity.created_at.desc()",
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password, method="pbkdf2:sha256", salt_length=16)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def initials(self) -> str:
        parts = [p for p in (self.full_name or "").strip().split() if p]
        if not parts:
            return "U"
        if len(parts) == 1:
            return parts[0][:2].upper()
        return (parts[0][0] + parts[-1][0]).upper()


class UserProfile(db.Model):
    __tablename__ = "user_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    phone = db.Column(db.String(40), default="", nullable=False)
    location = db.Column(db.String(150), default="", nullable=False)
    headline = db.Column(db.String(200), default="", nullable=False)
    target_role = db.Column(db.String(150), default="Backend Python Developer", nullable=False)
    linkedin_url = db.Column(db.String(255), default="", nullable=False)
    github_url = db.Column(db.String(255), default="", nullable=False)
    portfolio_url = db.Column(db.String(255), default="", nullable=False)
    bio = db.Column(db.Text, default="", nullable=False)
    theme_preference = db.Column(db.String(20), default="light", nullable=False)
    is_completed = db.Column(db.Boolean, default=False, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = db.relationship("User", back_populates="profile")
