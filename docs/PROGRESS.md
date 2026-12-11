# Current state (feature implementation plan)

- Current phase: F07 (DONE)
- Last verified phase: F07
- Next phase: F08 (PENDING; wait for explicit selection)
- Prioritized follow-up: role-based dashboard UI refresh (DONE; feature phase remains F07; do not start F08)
- Prioritized follow-up: core validation hardening (DONE; non-phase work; F08 remains pending)
- Baseline: F01 Railway migration, 12 application tables and seed remain intact
- Accepted demo decisions: Asia/Kathmandu timezone; Monday-Friday, 09:00-17:00; 30-minute slots; secure env password only; no demo password committed
- Environment: `backend/.env` remains at its existing location; Railway MySQL only
- Current blocker: none. Do not advance to F08 without explicit selection. Validation follow-up changed no schema or database data. Railway integration writes require the explicit `SMARTCARE_RAILWAY_TEST_WRITES=YES` opt-in and use synthetic records with targeted cleanup. No local or alternate database is used. The existing localhost:5000 service remains untouched
- Validation follow-up changes:
  - Added shared numeric, strict ISO-date, bounded date-range and UTC-naive/future-time helpers in `backend/app/validation.py`
  - Reused the helpers across appointment and slot controllers/services, schedule policy, auth clock and notification scheduling; guarded non-object JSON in auth and assisted patient creation
  - Added clinic-timezone-aware minimum dates to booking/rescheduling and schedule creation inputs; server-side future-slot validation remains authoritative
- Validation follow-up evidence:
  - `backend\venv\Scripts\python.exe -m pytest backend\tests -q`: 79 passed, 12 opt-in Railway tests skipped
  - `backend\venv\Scripts\python.exe -m compileall -q backend\app backend\tests`: passed
  - `npm --prefix frontend run lint` and `npm --prefix frontend run build`: passed
  - `git diff --check`: passed
  - Mocked-API Playwright verified booking and schedule date minimums equal the clinic-local current date and past-date selection sets `rangeUnderflow`; no database writes
  - Resume action: wait for explicit direction before F08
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
- F05 changes:
  - Atomic appointment booking with reservation locking, payload-bound idempotency, confirmation/reminder events and booking audit
  - Patient, receptionist and doctor appointment list/detail APIs with role-scoped fields and ownership
  - Patient and receptionist booking UI with idempotent retries, refreshed availability on conflicts and appointment details
  - Railway-only opt-in integration coverage for booking, reception booking, ownership, idempotency, notifications, rollback and concurrency
- F06 changes:
  - Patient-owned and receptionist cancellation endpoint with CSRF, expected-version checks and safe optional reason validation
  - Atomic future BOOKED cancellation, version increment, reservation release, pending reminder suppression and audit event; appointment history retained
  - Reusable accessible cancellation dialog; patient/reception pages refresh appointments and slot availability, and display/refresh on 409 conflicts
  - Railway-only opt-in integration coverage for patient/reception cancellation, ownership, role denial, stale version, past/check-in rejection, reminder suppression, reservation release and retained history
- F07 changes (DONE):
  - Patient/reception rescheduling endpoint with sorted doctor/slot locks, expected-version checks, atomic reservation replacement, reminder replacement and audit
  - Accessible rescheduling dialog with shared slot picker, current/new times, conflict refresh and explicit errors
  - Focused unit, guarded Railway MySQL, and mocked-API browser coverage passed
- User-prioritized dashboard follow-up (DONE):
  - Shared metric, panel, appointment-preview and quick-action components for all four roles
  - Live appointment data for patients, receptionists and doctors; active-doctor and clinic-schedule data for administrators
  - Staff/admin role-specific icon sidebar and independent desktop content scrolling; responsive mobile drawer; simplified patient navigation
  - Queue monitoring and operational reports remain deferred to their planned phases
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
  - `backend\venv\Scripts\python.exe -m pytest backend\tests -q`: 33 passed, 3 Railway-write integration tests skipped by default
  - `backend\venv\Scripts\python.exe -m compileall -q backend\app backend\tests`: passed
  - `SMARTCARE_RAILWAY_TEST_WRITES=YES` with `backend\venv\Scripts\python.exe -m pytest backend\tests\test_f04_railway_integration.py -q -rs`: 3 passed against the configured Railway schema; CRUD, available-slot filtering, reference protection, cross-doctor ownership, overlap concurrency and targeted cleanup verified
  - Integration test emitted two SQLAlchemy `datetime.utcnow()` deprecation warnings; no test failures
  - Playwright patient sign-in passed against the current backend; 31-day availability queries returned 4 future/available slots for each of 2 active doctors, with no unavailable or past slots
  - Playwright patient access to `/doctor/schedule` correctly redirected to the patient dashboard
  - Patient session was logged out after browser checks
  - `git diff --check`: passed
  - `backend\venv\Scripts\python.exe -m pytest backend\tests -q`: 37 passed, 6 opt-in Railway tests skipped
  - `backend\venv\Scripts\python.exe -m compileall -q backend\app backend\tests`: passed
  - `SMARTCARE_RAILWAY_TEST_WRITES=YES` with `backend\venv\Scripts\python.exe -m pytest backend\tests\test_f05_railway_integration.py -q -rs`: 3 passed on the configured Railway schema; booking/reception booking, idempotency replay/conflict, ownership, staff fields, notifications, rollback and concurrent reservation verified
  - Railway F05 integration emitted 11 existing SQLAlchemy `datetime.utcnow()` deprecation warnings; no test failures
  - `npm --prefix frontend run lint`: passed with no warnings
  - `npm --prefix frontend run build`: passed
  - Playwright with isolated mocked API responses verified patient booking, idempotency header, list/detail refresh, receptionist patient search (including repeated same-query search) and booking for the selected patient; no browser DB writes
  - F05 Railway cleanup scopes audit deletion to appointment booking records by resource type and action; tests use synthetic rows and exact-row cleanup
  - `git diff --check`: passed
  - Shared-dashboard `npm --prefix frontend run lint`: passed
  - Shared-dashboard `npm --prefix frontend run build`: passed
  - Isolated Vite dashboard page returned HTTP 200
  - Dashboard browser smoke: NOT_RUN
  - Dashboard work makes no database writes; all displayed data uses existing API clients
  - Read-only `flask db current`: Alembic revision `a5053bff22db (head)` on configured Railway MySQL
  - `Set-Location backend; .\venv\Scripts\python.exe -m pytest tests -q`: 45 passed, 9 opt-in Railway tests skipped
  - `SMARTCARE_RAILWAY_TEST_WRITES=YES` with the focused F06 Railway integration tests: 3 passed; existing SQLAlchemy `datetime.utcnow()` deprecation warnings only
  - `Set-Location backend; .\venv\Scripts\python.exe -m compileall -q app tests`: passed
  - `npm --prefix frontend run lint`: passed
  - `npm --prefix frontend run build`: passed
  - Browser smoke with isolated mocked APIs verified patient cancellation dialog/reason/payload and refreshed CANCELLED state; stale-version 409 displayed the conflict and refreshed the appointment state without retry
  - `git diff --check`: passed
  - Historical `database/01_schema.sql`, `02_seed.sql` and `03_verify.sql` retained as documented reference material; runtime migration is current
  - `backend\venv\Scripts\python.exe -m pytest backend\tests\test_f07_reschedule.py -q`: 8 passed
  - `backend\venv\Scripts\python.exe -m pytest backend\tests -q`: 53 passed, 12 opt-in Railway tests skipped by default
  - `SMARTCARE_RAILWAY_TEST_WRITES=YES` with `backend\venv\Scripts\python.exe -m pytest backend\tests\test_f05_railway_integration.py -k reschedule -q`: 3 passed against the guarded Railway schema; reservation replacement, occupied/stale/wrong-owner/check-in conflicts, receptionist reschedule, notification replacement, sorted cross-doctor locks and targeted cleanup verified
  - Railway F07 integration emitted existing SQLAlchemy `datetime.utcnow()` deprecation warnings only
  - `backend\venv\Scripts\python.exe -m compileall -q backend\app backend\tests`: passed
  - `npm --prefix frontend run lint`: passed
  - `npm --prefix frontend run build`: passed
  - `git diff --check`: passed
  - Playwright with isolated mocked APIs verified patient and receptionist reschedule success; patient stale-version 409 displayed the conflict and refreshed the latest appointment time
  - `npm --prefix frontend run lint`: passed with no warnings
  - `npm --prefix frontend run build`: passed
  - `git diff --check`: passed
  - Playwright with isolated mocked APIs verified all four role dashboards, role-specific sidebar links, existing staff schedule/patient/appointment routes, desktop inner scrolling, mobile drawer open/Escape/navigation/focus, and no horizontal overflow on long receptionist or patient mobile views; no database writes
- Resume action: UI-only refresh is complete. Do not start F08 or another feature phase unless explicitly requested. Use only Railway for database-backed tests

| Phase | Status | Evidence |
| --- | --- | --- |
| F00 | DONE | Existing setup audit |
| F01 | DONE | Railway migration, 12 tables, seed and 11 backend tests |
| F02 | DONE | Auth, authorization, CSRF, sessions and frontend integration verified |
| F03 | DONE | Patient management and doctor directory verified |
| F04 | DONE | Backend suite, Railway-only CRUD/availability/reference/ownership/concurrency integration checks, compile and frontend lint/build passed |
| F05 | DONE | Railway booking/idempotency/ownership/notification/rollback/concurrency tests, backend regression suite, compile, frontend lint/build and patient/receptionist Playwright flows passed |
| F06 | DONE | Patient/reception cancellation, MySQL atomicity and cleanup, regression suite, browser smoke, frontend lint/build passed |
| F07 | DONE | Patient/reception rescheduling, Railway transaction/lock tests, mocked-API browser flows, regression suite and frontend lint/build passed |
| F08-F18 | PENDING | Not started |
