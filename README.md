# SmartCare - Clinic Appointment and Queue Management System

ITS320 - Capstone Experience | City Health Medical Clinic | T3/2026

## Overview
SmartCare is a proposed web-based prototype to manage clinic appointments, doctor availability and patient queues in one system. It aims to reduce manual coordination and improve access to appointment information. It is not a production clinical system.

## Planned features
- Patient registration, login and role-based access.
- Appointment booking, cancellation and rescheduling.
- Doctor availability and schedule management.
- Receptionist check-in and patient queue monitoring.
- In-app reminders and administrative reports.

## Technology
React and Vite (frontend), Python Flask and SQLAlchemy (backend), MySQL 8.4 InnoDB (database), Git and GitHub (version control), pytest and Postman (testing).

## Repository structure
```text
.
├── frontend/        # React source and dependencies
├── backend/         # Flask API and dependencies
├── database/        # Initial SQL schema and synthetic seed data
├── docs/            # Product docs, implementation plan and progress
├── tests/           # Cross-project tests
├── weekly-progress/ # Actual weekly progress records
├── .gitignore
└── README.md
```

## Current status
F00 setup checks passed on 2026-12-09. F01 is implemented and verified against the Railway MySQL database: 12 application tables are migrated, active fictional accounts and future slots are seeded, and backend tests pass. F02 authentication and authorization are verified. F03 receptionist patient management and the doctor directory are implemented and verified. F04 doctor schedule management and slot availability are in progress; isolated local MySQL integration/concurrency verification is still blocked. F05 booking, queue and later portal features remain pending.

## Run locally
Keep the environment file at `backend/.env`. Copy `backend/.env.example` to `backend/.env` and set either local MySQL `DB_*` values or Railway's `MYSQL_PUBLIC_URL`. Never commit `.env` or paste its contents into source files, frontend configuration or logs. Railway public TCP uses TLS; `DB_SSL_VERIFY` can enable verified certificates when a trusted CA is configured.

Use separate terminals from the repository root.

Backend (Python 3.13 or a compatible version):
```powershell
Set-Location backend
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

Frontend:
```powershell
Set-Location frontend
npm install
npm run dev
```

The Vite development server proxies `/api` to Flask at `http://localhost:5000` by default. To use another backend port, set `SMARTCARE_API_PROXY_TARGET` before starting Vite (for example, `http://127.0.0.1:5001`). With both servers running, verify the connection in PowerShell:
```powershell
Invoke-RestMethod http://localhost:5173/api/v1/health
```
The current health response is `{"status":"ok"}`. The health route does not verify database connectivity.

To verify MySQL from the `backend/` directory, run:
```powershell
python -m scripts.check_database
```
This runs only `SELECT VERSION()` and `SELECT 1`; it makes no writes.

Run checks from the repository root:
```powershell
python -m pytest
npm --prefix frontend run lint
npm --prefix frontend run build
```

## Database status
Automated database tests must use `TEST_DATABASE_URL` for a separate MySQL database and must never target the shared Railway application database. The SQL files under `database/` are reference baseline scripts; the Flask app does not yet have ORM models or migrations. Do not run these scripts against an unknown database. The sample accounts are disabled and have no usable passwords. See `docs/DATABASE.md`, `docs/DECISIONS.md` and `database/README.md` for the current schema and connection requirements.

## Team workflow
Use the shared repository and meaningful commits. Review changes before merging. See `docs/team-responsibilities.md` and `weekly-progress/README.md`.

## Scope and privacy
Use fictional data only. Do not commit passwords, real patient information, environment files or database exports containing personal information. Billing, prescriptions, clinical notes, telehealth, SMS and commercial EHR integration are outside the prototype scope.
