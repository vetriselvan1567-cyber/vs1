"""Seed job roles and required skills into SQLite."""
from app.extensions import db
from app.models.skill_gap import JobRole, JobRoleSkill

SEED_JOB_ROLES = [
    {
        "slug": "backend-python",
        "title": "Backend Python Developer",
        "category": "Backend Engineering",
        "description": "Builds scalable APIs, services, and database-backed web applications in Python.",
        "skills": [
            ("Python", 5, "Advanced", "Core"),
            ("Flask", 4, "Intermediate", "Framework"),
            ("SQLAlchemy", 4, "Intermediate", "Database"),
            ("SQL", 5, "Intermediate", "Database"),
            ("REST APIs", 5, "Intermediate", "Architecture"),
            ("Git", 4, "Intermediate", "Tooling"),
            ("Docker", 3, "Beginner", "DevOps"),
            ("Pytest", 4, "Intermediate", "Testing"),
            ("PostgreSQL", 3, "Intermediate", "Database"),
            ("Authentication & Security", 4, "Intermediate", "Security"),
        ],
    },
    {
        "slug": "fullstack-web",
        "title": "Full Stack Web Developer",
        "category": "Web Development",
        "description": "Develops end-to-end responsive web applications across frontend and backend.",
        "skills": [
            ("HTML5", 5, "Advanced", "Frontend"),
            ("CSS3", 5, "Intermediate", "Frontend"),
            ("JavaScript", 5, "Advanced", "Frontend"),
            ("Bootstrap 5", 3, "Intermediate", "Frontend"),
            ("Python", 4, "Intermediate", "Backend"),
            ("Flask", 4, "Intermediate", "Backend"),
            ("SQL", 4, "Intermediate", "Database"),
            ("REST APIs", 4, "Intermediate", "Architecture"),
            ("Git", 4, "Intermediate", "Tooling"),
            ("Responsive Design", 4, "Intermediate", "Frontend"),
        ],
    },
    {
        "slug": "data-analyst",
        "title": "Data Analyst",
        "category": "Data & Analytics",
        "description": "Transforms raw datasets into actionable insights, dashboards, and reports.",
        "skills": [
            ("SQL", 5, "Advanced", "Database"),
            ("Python", 5, "Intermediate", "Core"),
            ("Pandas", 5, "Intermediate", "Data"),
            ("NumPy", 4, "Intermediate", "Data"),
            ("Data Visualization", 4, "Intermediate", "Analytics"),
            ("Excel", 4, "Intermediate", "Tooling"),
            ("Statistics", 4, "Intermediate", "Core"),
            ("Chart.js", 3, "Beginner", "Visualization"),
            ("Data Cleaning", 4, "Intermediate", "Data"),
            ("Communication", 3, "Intermediate", "Soft"),
        ],
    },
    {
        "slug": "junior-ml-engineer",
        "title": "Junior ML Engineer",
        "category": "Artificial Intelligence",
        "description": "Trains, evaluates, and integrates machine learning and LLM workflows into apps.",
        "skills": [
            ("Python", 5, "Advanced", "Core"),
            ("NumPy", 4, "Intermediate", "Data"),
            ("Pandas", 4, "Intermediate", "Data"),
            ("Scikit-learn", 5, "Intermediate", "ML"),
            ("Machine Learning", 5, "Intermediate", "Core"),
            ("Statistics", 4, "Intermediate", "Core"),
            ("SQL", 3, "Intermediate", "Database"),
            ("Git", 4, "Intermediate", "Tooling"),
            ("REST APIs", 3, "Intermediate", "Deployment"),
            ("Prompt Engineering", 4, "Intermediate", "LLM"),
        ],
    },
    {
        "slug": "software-engineer-fresher",
        "title": "Software Engineer (Fresher)",
        "category": "Software Engineering",
        "description": "Entry-level software developer role focused on DSA, OOP, databases, and teamwork.",
        "skills": [
            ("Data Structures", 5, "Intermediate", "Core"),
            ("Algorithms", 5, "Intermediate", "Core"),
            ("Python", 4, "Intermediate", "Language"),
            ("Object-Oriented Programming", 5, "Intermediate", "Core"),
            ("SQL", 4, "Intermediate", "Database"),
            ("Git", 4, "Intermediate", "Tooling"),
            ("Problem Solving", 5, "Intermediate", "Core"),
            ("HTML5", 3, "Intermediate", "Web"),
            ("CSS3", 3, "Intermediate", "Web"),
            ("Communication", 4, "Intermediate", "Soft"),
        ],
    },
]


def seed_job_roles() -> int:
    """Idempotently seed job roles and their weighted required skills."""
    created_count = 0
    for role_data in SEED_JOB_ROLES:
        role = JobRole.query.filter_by(slug=role_data["slug"]).first()
        if role is None:
            role = JobRole(
                slug=role_data["slug"],
                title=role_data["title"],
                category=role_data["category"],
                description=role_data["description"],
            )
            db.session.add(role)
            db.session.flush()
            for skill_name, weight, level, cat in role_data["skills"]:
                db.session.add(
                    JobRoleSkill(
                        job_role_id=role.id,
                        skill_name=skill_name,
                        weight=weight,
                        recommended_level=level,
                        category=cat,
                    )
                )
            created_count += 1
    db.session.commit()
    return created_count
