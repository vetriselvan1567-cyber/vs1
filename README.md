# AI Career Companion

**AI Career Companion** is a local-first, open-source career assistance platform built for college students, fresh graduates, and job seekers using **Flask**, **SQLite / SQLAlchemy**, **ReportLab**, **Chart.js**, and **Ollama**.

## Features

- **User Authentication & Profile**: Salted PBKDF2 password hashing, CSRF protection, rate limiting, session management, light/dark theme persistence, and strict per-user data isolation.
- **AI Resume Builder**: 5-step editor (Personal & Objective, Education, Skills, Projects & Internships, Certifications & Achievements), live A4 preview in **Classic**, **Modern**, and **Minimal** templates, AI objective generation & content improvement (with Accept/Reject), duplicate/delete, and **ReportLab** A4 PDF export.
- **Skill Gap Analyzer**: Transparent weighted skill-matching algorithm against seeded job roles, Chart.js coverage breakdown, matched/improvement/missing skill lists, AI strengths & recommendations, personalized 4-week learning roadmap, and saved analysis history.
- **AI Interview Preparation**: Role/category/difficulty setup, AI question generation, one-question-at-a-time interface, AI evaluation (0–10 score, strengths, improvements, model answer), session history, and Chart.js score trend.
- **Dashboard**: Real-time statistics from SQLite (resume completion, skill match %, average interview score, overall career progress), score trend chart, quick navigation, and recent activity feed.

---

## Project Architecture

```text
ai_career_companion/
├── app/
│   ├── __init__.py              # Flask app factory, blueprints, error handlers
│   ├── config.py                # Config & TestingConfig from .env
│   ├── extensions.py            # SQLAlchemy & CSRFProtect
│   ├── models/                  # User, UserProfile, Resume, SkillGap, Interview, Activity
│   ├── routes/                  # auth, dashboard, resume, skill_gap, interview, profile
│   ├── services/                # ai_service (Ollama), pdf_service (ReportLab), skill_gap_service, security, seed_service
│   ├── static/                  # css/custom.css, js/{app,resume_builder,skill_gap,interview}.js
│   └── templates/               # Jinja2 templates (auth, dashboard, resume, skill_gap, interview, profile, errors)
├── tests/                       # Pytest test suite
├── .env.example                 # Environment variable template
├── requirements.txt             # Pinned Python dependencies
├── run.py                       # Waitress / Flask entry point
└── start.bat                    # One-click Windows launcher
```

---

## Windows Installation Instructions

### 1. Install Python (3.11 or 3.12)
1. Download Python from [https://www.python.org/downloads/windows/](https://www.python.org/downloads/windows/).
2. During installation, **check "Add python.exe to PATH"**.
3. Verify in PowerShell or Command Prompt:
   ```bat
   python --version
   ```

### 2. Set Up VS Code
1. Download and install [Visual Studio Code](https://code.visualstudio.com/).
2. Install the **Python** extension by Microsoft (`ms-python.python`).
3. Open the `ai_career_companion` folder in VS Code (`File -> Open Folder...`).
4. Open the integrated terminal (`Ctrl + ~`).

### 3. Create Virtual Environment & Install Dependencies
```bat
python -m venv .venv
.venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Install Ollama & Pull Free Local AI Model
1. Download Ollama for Windows from [https://ollama.com/download/windows](https://ollama.com/download/windows) and run the installer.
2. Open a terminal and pull the default model (and optional smaller fallback):
   ```bat
   ollama pull qwen3.5:4b
   ollama pull llama3.2:3b
   ```
3. Confirm Ollama is running locally on port `11434`:
   ```bat
   ollama list
   ```

### 5. Configure Environment Variables
Copy `.env.example` to `.env`:
```bat
copy .env.example .env
```
Edit `.env` to set a strong `SECRET_KEY` (and adjust `OLLAMA_MODEL` if desired).

### 6. Initialize SQLite Database & Seed Job Roles
```bat
flask --app run init-db
```

### 7. Run the Application
Run with Waitress (recommended):
```bat
python run.py
```
Or double-click **`start.bat`**!
Open your browser to `http://127.0.0.1:5000`.

---

## Running Tests

```bat
.venv\Scripts\pytest -v
```

---

## Database Backup & Restore

- **Backup**: Copy `instance\career_companion.db` to a safe folder while the app is stopped.
- **Restore**: Replace `instance\career_companion.db` with your backup copy and restart `python run.py`.
