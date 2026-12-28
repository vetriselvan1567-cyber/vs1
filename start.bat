@echo off
title AI Career Companion
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
)

if not exist ".env" (
    copy .env.example .env
)

echo Initializing database and seeding job roles...
.venv\Scripts\flask --app run init-db

echo Starting AI Career Companion on http://127.0.0.1:5000 ...
start "" http://127.0.0.1:5000
.venv\Scripts\python run.py
pause
