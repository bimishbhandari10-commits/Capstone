# Current state (feature implementation plan)

- Current phase: F04 (IN_PROGRESS)
- Last verified phase: F03
- Next phase: Resume F04 verification; F05 is not started
- Baseline: F01 Railway migration, 12 application tables and seed remain intact
- Accepted demo decisions: Asia/Kathmandu timezone; Monday-Friday, 09:00-17:00; 30-minute slots; secure env password only; no demo password committed
- Environment: `backend/.env` remains at its existing location; Railway MySQL only
- Current blocker: F04 MySQL integration/concurrency verification needs a separate local test database/account; the default `test_runner` connection was denied (MySQL 1045). Never use Railway for test writes. The unrelated localhost:5000 service remains untouched
- F02 changes:
  - Flask auth routes and patient registration service
  - Opaque hashed DB-backed sessions, secure cookies, CSRF and login throttling
  - Reusable role and patient-ownership authorization helpers
  - React auth context, protected routes, login/register pages and role dashboards
- F03 changes:
  - Receptionist-only patient search and assisted registration APIs
  - Authorized active doctor directory API
  - Reusable doctor selector and receptionist patient management page
  - Pagination, search, loading, validation and role-safe error states
- Requested auth UI change:
  - Accessible show/hide password control on login, public registration and receptionist patient registration
- F04 changes:
  - Schedule policy configuration and offset-qualified local-time validation
  - Doctor-owned/admin schedule APIs with doctor-row locking, overlap checks and referenced-slot protection
  - Doctor schedule and administrator schedule pages plus reusable available-slot picker
- Latest evidence:
  - `python -m pytest backend/tests -q`: 18 passed
  - `npm --prefix frontend run lint`: passed
  - `npm --prefix frontend run build`: passed
  - Live Railway smoke: patient, receptionist, doctor and administrator login/me/logout passed
  - No F02 data change remained active after smoke logout
  - `python -m pytest backend/tests -q`: 23 passed
  - `npm --prefix frontend run lint`: passed
  - `npm --prefix frontend run build`: passed
  - Live Railway F03 smoke: patient search, doctor directory, assisted registration, duplicate rejection and new-patient login passed
  - 2026-12-10 Playwright browser run: 18 UI checks passed with isolated mocked API responses; registration/login/logout, all role dashboards, protected routing, patient search/create/conflict, doctor directory and session restoration
  - `python -m pytest backend/tests -q`: 23 passed
  - `npm --prefix frontend run lint`: passed
  - `npm --prefix frontend run build`: passed
  - Replaced the remaining Vite page title and obsolete F02 dashboard message
  - Current Flask backend on `127.0.0.1:5001`: `/health`, `/auth/csrf` and `/auth/config` returned 200; Vite proxy reached `/auth/csrf` successfully
  - Browser registration validation through the real Flask/Vite path returned 422 with the expected password detail; no database write was attempted
  - Railway read-only database check: MySQL 8.4.13 and `SELECT 1` succeeded
  - Live API through Vite: health, CSRF, config and anonymous session returned 200; anonymous doctor/patient lists returned 401; missing CSRF returned 403; invalid login/registration returned 422. No database writes were made
  - `backend\venv\Scripts\python.exe -m pytest backend\tests -q`: 33 passed
  - `backend\venv\Scripts\python.exe -m compileall -q backend\app backend\tests`: passed
  - `npm --prefix frontend run lint`: passed
  - `npm --prefix frontend run build`: passed
  - `git diff --check`: passed
  - Browser check: login and registration password toggles switched password/text/password and preserved the entered value
  - Database-backed F04 create/update/delete, ownership, referenced-slot and overlap/concurrency behavior remains unverified
- Resume action: configure a guarded, separate local MySQL test account/database; add and run F04 integration and concurrency tests there, never against Railway. Keep F04 IN_PROGRESS until its gate passes; then request phase selection before F05

| Phase | Status | Evidence |
| --- | --- | --- |
| F00 | DONE | Existing setup audit |
| F01 | DONE | Railway migration, 12 tables, seed and 11 backend tests |
| F02 | DONE | Auth, authorization, CSRF, sessions and frontend integration verified |
| F03 | DONE | Patient management and doctor directory verified |
| F04 | IN_PROGRESS | Implementation and unit/API checks pass; isolated MySQL integration/concurrency gate blocked |
| F05-F18 | PENDING | Not started |
