"""Database model for user recent activity log."""
from app.extensions import db
from app.models.user import utcnow


class Activity(db.Model):
    __tablename__ = "activities"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_type = db.Column(db.String(40), nullable=False)  # resume, skill_gap, interview, profile
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(300), nullable=False, default="")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    user = db.relationship("User", back_populates="activities")
