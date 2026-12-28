"""Database models for AI Interview Preparation."""
import json
from app.extensions import db
from app.models.user import utcnow


class InterviewSession(db.Model):
    __tablename__ = "interview_sessions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_role = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), nullable=False)  # Technical, HR, Programming
    difficulty = db.Column(db.String(30), nullable=False)  # Easy, Medium, Hard
    status = db.Column(db.String(30), nullable=False, default="in_progress")  # in_progress, completed
    total_questions = db.Column(db.Integer, nullable=False, default=5)
    average_score = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    user = db.relationship("User", back_populates="interview_sessions")
    questions = db.relationship(
        "InterviewQuestion",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="InterviewQuestion.question_order.asc()",
    )

    @property
    def answered_count(self) -> int:
        return sum(1 for q in self.questions if q.answer is not None)


class InterviewQuestion(db.Model):
    __tablename__ = "interview_questions"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(
        db.Integer,
        db.ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_order = db.Column(db.Integer, nullable=False, default=1)
    question_text = db.Column(db.Text, nullable=False)
    topic_hint = db.Column(db.String(150), nullable=False, default="")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    session = db.relationship("InterviewSession", back_populates="questions")
    answer = db.relationship(
        "InterviewAnswer",
        back_populates="question",
        uselist=False,
        cascade="all, delete-orphan",
    )


class InterviewAnswer(db.Model):
    __tablename__ = "interview_answers"

    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(
        db.Integer,
        db.ForeignKey("interview_questions.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    answer_text = db.Column(db.Text, nullable=False)
    score = db.Column(db.Float, nullable=False, default=0.0)
    strengths_json = db.Column(db.Text, nullable=False, default="[]")
    improvements_json = db.Column(db.Text, nullable=False, default="[]")
    feedback_text = db.Column(db.Text, nullable=False, default="")
    sample_answer = db.Column(db.Text, nullable=False, default="")
    evaluated_by_ai = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    question = db.relationship("InterviewQuestion", back_populates="answer")

    @property
    def strengths(self) -> list:
        return json.loads(self.strengths_json or "[]")

    @property
    def improvements(self) -> list:
        return json.loads(self.improvements_json or "[]")
