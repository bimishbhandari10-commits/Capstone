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
F00 setup checks passed on 2026-12-09. F01 is implemented and verified against the Railway MySQL database: 12 application tables are migrated, active fictional accounts and future slots are seeded, and backend tests pass. F02 authentication and authorization are verified. F03 receptionist patient management and the doctor directory are implemented and verified. F04 doctor schedule management and slot availability are verified, including opt-in Railway integration tests and Playwright availability checks. F05 appointment booking, lists and confirmation events are implemented and verified, including Railway booking/concurrency tests and patient/receptionist Playwright flows. Shared dashboards for all four roles are implemented using existing API data; lint/build pass, with browser validation pending. See `docs/PROGRESS.md`.

## Run locally
Keep the existing Railway connection in `backend/.env`; this project uses Railway MySQL only, including for database-backed tests. Do not point the app or tests at a local or alternate database. Never commit `.env` or paste its contents into source files, frontend configuration or logs. Railway public TCP uses TLS; `DB_SSL_VERIFY` can enable verified certificates when a trusted CA is configured.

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
Use only the configured Railway MySQL connection for database-backed project tests. The default backend suite makes no Railway test writes; the F04 and F05 integration tests are skipped unless `SMARTCARE_RAILWAY_TEST_WRITES=YES` is explicitly set. Those tests verify the Railway host and selected schema, create synthetic records, and clean up only the exact rows they create. They never drop or truncate tables. The SQL files under `database/` are reference baseline scripts; do not run them against the active database. The sample accounts are disabled and have no usable passwords.

Run the opt-in F04 and F05 integration checks from the repository root in PowerShell:
```powershell
$env:SMARTCARE_RAILWAY_TEST_WRITES = "YES"
python -m pytest backend\tests\test_f04_railway_integration.py -q
python -m pytest backend\tests\test_f05_railway_integration.py -q
Remove-Item Env:\SMARTCARE_RAILWAY_TEST_WRITES
```

## Team workflow
Use the shared repository and meaningful commits. Review changes before merging. See `docs/team-responsibilities.md` and `weekly-progress/README.md`.

## Scope and privacy
Use fictional data only. Do not commit passwords, real patient information, environment files or database exports containing personal information. Billing, prescriptions, clinical notes, telehealth, SMS and commercial EHR integration are outside the prototype scope.
