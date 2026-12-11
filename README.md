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
F01-F12 contain implemented backend and frontend functionality. F08-F12 are in progress and their Railway synthetic-write/browser gates are deferred. The latest regression evidence is recorded in `docs/PROGRESS.md`.

## Run locally
### Prerequisites
- Python 3.13 or a compatible Python 3 runtime
- Node.js and npm
- A configured Railway MySQL database
- PowerShell

This project uses the Railway MySQL schema for the application and database-backed tests. Do not configure a local or alternate application database. Never commit `backend/.env`, paste credentials into source files, or print database URLs in logs.

### 1. Configure the backend
From the repository root:

```powershell
Set-Location backend
Copy-Item .env.example .env
```

Edit `backend/.env` and set:
- `MYSQL_PUBLIC_URL` to the Railway public MySQL connection URL.
- `SECRET_KEY` to a unique long random value.
- `DB_SSL_VERIFY=true` when a trusted certificate is available. Keep `DB_SSL_VERIFY=false` only if Railway's proxy certificate requires that fallback.

Do not put credentials or the secret key in frontend files or `VITE_*` variables.

### 2. Create the Python environment and install dependencies
Run in PowerShell from the repository root:

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

After setup, use `backend\.venv\Scripts\python.exe` for backend commands.

### 3. Initialize or verify the database
For a database that has not been migrated:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m flask --app app:create_app db upgrade
```

For synthetic demo data, enter a password of at least 12 characters when prompted:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m scripts.seed_database
```

The seed is rerunnable and creates fictional accounts plus future slots. It does not commit a demo password. To seed without an interactive password, set `DEMO_PASSWORD` only in the current PowerShell process, not in source files or committed configuration.

Verify the configured database:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m scripts.check_database
```

This is a read-only check that runs `SELECT VERSION()` and `SELECT 1`.

### 4. Start the backend
Keep the backend terminal at the repository root and run:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe run.py
```

Flask listens on `http://127.0.0.1:5000`.

### 5. Install frontend dependencies and start Vite
Open a second terminal at the repository root:

```powershell
npm --prefix frontend install
npm --prefix frontend run dev
```

Vite serves the frontend at `http://localhost:5173` and proxies `/api` to `http://localhost:5000`. To use another backend port, set `SMARTCARE_API_PROXY_TARGET` in the process environment before starting Vite:

```powershell
$env:SMARTCARE_API_PROXY_TARGET = "http://127.0.0.1:5001"
npm --prefix frontend run dev
```

With both servers running, verify the through-proxy health endpoint:

```powershell
Invoke-RestMethod http://localhost:5173/api/v1/health
```

The health response is `{"status":"ok"}`. The route confirms the Flask process but does not verify database connectivity.

## Validation
Run from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
npm --prefix frontend run lint
npm --prefix frontend run build
```

## Database status
Use only the configured Railway MySQL connection for database-backed project tests. The default backend suite makes no Railway test writes; guarded Railway integration tests are skipped unless `SMARTCARE_RAILWAY_TEST_WRITES=YES` is explicitly set. Those tests verify the Railway host and selected schema, create synthetic records, and clean up only the exact rows they create. They never drop or truncate tables. The SQL files under `database/` are reference baseline scripts; do not run them against the active database. Synthetic accounts receive the password supplied through `DEMO_PASSWORD` or the seed prompt; never use or publish real credentials.

Run the opt-in F04 and F05 integration checks from the repository root in PowerShell:
```powershell
$env:SMARTCARE_RAILWAY_TEST_WRITES = "YES"
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\test_f04_railway_integration.py -q
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\test_f05_railway_integration.py -q
Remove-Item Env:\SMARTCARE_RAILWAY_TEST_WRITES
```

## Team workflow
Use the shared repository and meaningful commits. Review changes before merging. See `docs/team-responsibilities.md` and `weekly-progress/README.md`.

## Scope and privacy
Use fictional data only. Do not commit passwords, real patient information, environment files or database exports containing personal information. Billing, prescriptions, clinical notes, telehealth, SMS and commercial EHR integration are outside the prototype scope.
