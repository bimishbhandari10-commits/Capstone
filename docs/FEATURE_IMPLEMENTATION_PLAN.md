# SmartCare: feature-by-feature implementation plan

ITS320 Capstone Experience | City Health Medical Clinic

**Purpose:** finish one integrated, runnable React + Flask + MySQL application, one verified feature at a time. This canonical plan is stored at `docs/FEATURE_IMPLEMENTATION_PLAN.md` and supersedes the old execution order in `docs/IMPLEMENTATION_PLAN.md` and `docs/stages/` but does not replace the product, API, database or test requirements. It assumes the developer has already set up the frontend and backend skeleton; the actual local source and test results must be checked rather than regenerated or assumed correct. All phase completion statuses are unverified until the agent inspects the current repository. No clinical policy or assessment approval is inferred.

## 1. Installation and source of truth

Save this file at `docs/FEATURE_IMPLEMENTATION_PLAN.md` and the accompanying `copilot-instructions.md` at `.github/copilot-instructions.md` (replace the old repository-wide instructions). Open the existing repository root in VS Code, not a nested frontend directory. Keep current source and Git history.

| Document | Use |
| --- | --- |
| `docs/FEATURE_IMPLEMENTATION_PLAN.md` | Current execution order, per-feature scope, prerequisites and gates |
| `docs/PRD.md` | FR01-FR10, NFR01-NFR06, roles and scope |
| `docs/DECISIONS.md` | D01-D28 technical settings and proposed demo policies |
| `docs/API_CONTRACT.md` | API paths, payloads, responses, role/owner rules |
| `docs/DATABASE.md` | Schema, migrations, transactions and lock order |
| `docs/UI_SPEC.md` | Routes, component targets, design and accessibility |
| `docs/TEST_PLAN.md` | T01-T11, B01-B04, test evidence and release criteria |
| `docs/PROGRESS.md` | Actual status and compact handoff for the next session |
| `docs/team-responsibilities.md` | Final ownership guidance only, not a restriction on implementation |

Original SQL, DBML, diagrams and `docs/reference/` are preserved. Do not load every file in every session. Use the current phase, progress, relevant contract sections and nearest existing source. If a contract conflicts with another or with code, identify it and resolve/document it before changing behavior. Product requirements and accepted policy decisions outrank convenience. Ownership paragraphs in older PRD, UI, API and stage documents do not override the new ownership policy below.

## 2. Architecture and boundaries

- React JavaScript, Vite, React Router, modular CSS. Flask 3.1 application factory, blueprints, SQLAlchemy 2.x, Flask-Migrate/Alembic and MySQL 8.4 InnoDB; use current compatible pinned dependencies rather than reinstalling the skeleton. Keep local same-origin `/api/v1` integration via Vite proxy. No second frontend/backend, new DBMS or unnecessary infrastructure.
- One public home/login/register flow and four role-based portals: patient, receptionist, doctor, administrator. The server enforces roles and record ownership. Use fictional data only; exclude clinical records, diagnosis, billing, prescriptions, telehealth and external SMS/email.
- Backend `routes/` are controllers (HTTP only); `services/` handle authorization-sensitive business rules, transactions and ORM operations; `models/` map database tables. Reuse the current package layout (for example `backend/app/routes/` if that already exists). Do not add a duplicate `controllers/` or generic repository layer just to follow this document. Separate modules by feature, not by person. Use validation, serializers and shared helpers only where useful.
- Frontend pages compose reusable components, feature API modules, hooks and one shared API client. Keep global CSS and shared layout consistent; prefer local component state, avoid unnecessary state management libraries. Every action must use actual API responses and render loading, empty, failure and success states. Hide unavailable features until implemented; remove all placeholders by release.
- Service methods own transaction boundaries, never commit in controllers. Helpers called inside a larger transaction must not commit independently. Follow the canonical lock order in DATABASE.md; use constraints plus row locks, validated input and atomic writes. Use UTC storage and configured clinic-local display; inject clock in tests. Do not duplicate security, booking or queue rules across modules.
- Use one short, clear function per responsibility, meaningful names, focused tests, no hardcoded dashboard data, no premature abstractions or unnecessary dependencies. Reuse existing code and only refactor what is needed. Do not optimize queries without evidence; use appropriate indexes, bounded pagination and avoid N+1 queries.

## 3. Suggested file organization

Adapt names to the actual skeleton instead of creating parallel modules. Paths are relative to repository root, and backend paths refer to the existing Python package (the example assumes it lives directly under `backend/`).

```text
frontend/src/
  App.jsx, main.jsx
  components/          # shared layout, buttons, fields, dialogs, states, guards
  context/             # AuthContext, clinic config if needed
  hooks/               # reusable data/loading/queue polling hooks
  services/            # api.js plus auth, patient, schedule, appointment,
                       # queue, admin, notification and report API functions
  pages/
    auth/              # Login, Register
    patient/           # Dashboard, BookAppointment, MyAppointments, Queue, Notifications
    receptionist/      # Dashboard, PatientManagement, ReceptionAppointments, QueueManagement
    doctor/            # Dashboard, DoctorSchedule, DoctorQueue
    admin/             # Dashboard, UserManagement, AdminSchedules, Reports
  styles/              # shared tokens, layout and feature CSS
backend/
  app.py, config.py, extensions.py  # adapt to actual app factory
  routes/              # auth, patients, doctors, schedules, appointments,
                       # arrivals, queue, admin, notifications, reports
  services/            # auth_service, patient_service, schedule_service,
                       # booking_service, arrival_service, queue_service,
                       # admin_service, notification_service, report_service
  models/              # all ORM tables, enums and relationships
  security/ or security.py   # session, CSRF, access and login limits
  utils/               # small shared time/validation/serialization/error helpers
  workers/             # reminder worker (one process, no extra broker)
  migrations/          # actual Alembic path used by the app
database/              # original schema, seed and verify SQL; DBML
tests/                # unit, integration, concurrency and test fixtures
docs/                 # contracts, progress, setup, evidence, final ownership
```

Register each Flask route exactly once even if `arrivals.py` uses the `/appointments/{id}/check-in` prefix. Keep route registration in a single app factory/blueprint composition. Shared appointment and notification helpers can be imported by the arrival/queue services; avoid circular imports and duplicated transaction ownership. All frontend code remains under `frontend/`, including queue polling and admin screens. Browser tests may live under `frontend/` if the existing test runner requires it, but their final functional owner is P-3; see F18.

## 4. Phase index and dependency order

IDs below are execution phases, not assessment weeks. Select one phase per session, in order. Split only that phase into smaller tasks if needed and record them in progress. Do not automatically advance.

| ID | Feature/result | Previous gate | Trace |
| --- | --- | --- | --- |
| F00 | Audit existing setup and align instructions | Existing skeleton | NFR06 |
| F01 | MySQL models, migrations, demo seed and test DB | F00 | NFR01/05/06 |
| F02 | Authentication, registration, role navigation | F01 | FR01/02, T01/T08 |
| F03 | Reception patient search and assisted registration, doctor directory | F02 | FR01/02/04, T01 |
| F04 | Doctor schedules and available slots | F03 | FR03, T02 |
| F05 | New booking and appointment list/detail | F04 | FR04/09, T02 |
| F06 | Appointment cancellation | F05 | FR05/09, T03 |
| F07 | Appointment rescheduling | F06 | FR05/09, T03 |
| F08 | Patient check-in and daily tokens | F07 | FR06, T04 |
| F09 | Walk-in booking and arrival | F08 | FR06, T04 |
| F10 | No-show handling | F09 | FR06, T11 |
| F11 | Doctor consultation and queue transitions | F10 | FR07/08, T05/T11 |
| F12 | Role-specific live queue monitoring | F11 | FR08, NFR03, T05/T09 |
| F13 | Patient notifications and reminder worker | F12 | FR09, T06 |
| F14 | Administrator staff accounts and roles | F13 | FR10, T07/T08 |
| F15 | Operational reports and admin dashboard | F14 | FR10, T07 |
| F16 | Complete portal integration and UI/accessibility | F15 | FR01-FR10, NFR04, B01-B04 |
| F17 | Full system verification and release readiness | F16 | T01-T11, NFR01-NFR06 |
| F18 | Final source allocation and packaging | F17 | NFR06, final handoff |

A gate marked BLOCKED or FAIL is not DONE. Do not skip a dependency to declare a working release. It is acceptable to inspect later independent UI requirements while blocked, but do not implement another phase without the developer's instruction. F00 may use the user-confirmed setup as a starting point, but cannot certify a build or API test based on a screenshot.

## 5. Implementation instructions per phase

All API paths below are relative to `/api/v1`. Follow existing contract payloads, status codes and response envelopes. Add tests in the same phase as the feature; the listed cases are gates, not the only cases. Run focused tests and relevant regression checks; every affected frontend phase runs lint/build. Tests that need MySQL must run on the isolated real database. Read only the listed contract sections plus the relevant existing implementation; expand context if a dependency is unclear.

### F00 - Existing setup audit and documentation alignment

**Read:** this plan, current `docs/PROGRESS.md`, `DECISIONS.md` D01-D10 and D11-D28 as needed, root README, existing instruction files, frontend/backend dependency manifests, app entry points, proxy and Git status.

- Verify the existing skeleton: package scripts, lockfiles, app factory, health endpoint, API proxy, lint/build and test commands. Reuse the setup; fix only foundation defects. Inspect unexpected temp folders; remove only proven redundant generated artifacts, never unique files. Keep `node_modules`, virtual envs and `dist` out of version control; keep lockfiles.
- Inspect `AGENTS.md`, `.github/instructions/`, `.github/prompts/`, `COPILOT_START.md`, legacy plan and progress. Align conflicting instructions: remove ownership restrictions during implementation; point active workflow to F-phases. Keep nonconflicting security/test/design rules and historical documents. Mark old stage files as legacy execution references. Do not discard earlier evidence or overwrite uncommitted work.
- Confirm which demo defaults are accepted locally (timezone, 30-minute slots, hours, grace, reminder lead, secure dev cookies, D23 retry fields). If approval is absent, request a single grouped decision before affected phases; do not treat demonstration settings as real clinic rules. Record approved demo choices and unresolved decisions.
- Check Python, Node/npm, MySQL and Git on this actual machine, `.env.example`, isolated test DB target and run commands. No destructive cleanup or remote push. Update README with working commands and put the compact phase table at the top of PROGRESS.md while retaining previous logs.

**Gate:** actual frontend lint/build, backend health test and through-proxy request succeed; missing tools, migrations or runtime prerequisites explicitly recorded. Database readiness is verified in F01. F00 stops after audit and minimal setup fixes.

### F01 - MySQL persistence, migrations and demo seed

**Read:** DATABASE.md sections 1-4, DECISIONS D03/D09/D10/D23-D25, original SQL/DBML and `.env.example`.

- Create/reconcile ORM models for all 12 tables: roles, users, patients, doctors, slots, appointments, reservations, queue, daily_queue_counters, notifications, audit_logs and sessions. Preserve composite reservation FK, unique indexes, enums and UTC semantics. Map reserved ORM names correctly.
- Inspect current database before migration. If empty, apply reviewed baseline migration and approved retry-column migration; if baseline already exists, verify schema against migration before any explicit stamp/reconciliation. Never blindly create/drop or stamp an unknown database. Keep migrations as runtime schema authority and historical SQL unchanged. Do not implement D23 changes before approval of those demo implementation choices.
- Implement safe demo seed CLI for active accounts for all four roles and second patient/doctor isolation fixtures. Generate valid future slots and synthetic scenarios; password from secure local input/env, no committed default. Deterministic test fixtures with a fixed clock; explicit test database allowlist/guard before writes. Configure DB readiness check per contract without leaking secrets.

**Gate:** fresh isolated MySQL upgrade, schema/constraint inspection, seed and safe rerun, readiness, uniqueness/FK failures and rollback tested. Do not claim a disabled original SQL seed account can log in. Store reproducible setup commands without credentials.

### F02 - Authentication, patient registration and role navigation

**Read:** API sections 1-3 and 7; D06-D08/D26; UI auth/common layout; T01/T08.

- Implement `/auth/csrf`, `/auth/register`, `/auth/login`, `/auth/me`, `/auth/logout`, `/config`; normalized unique email, validation, atomic account/profile creation, adaptive password hashes, opaque DB-backed session digest/expiry/revocation, secure cookie policy, CSRF on every mutation and rate limits. Public registration always patient.
- Centralize server role/ownership helpers and safe error responses. Build Home, Login, Register, AuthContext, ProtectedRoute, role landing pages and role-specific navigation. Restore identity from `/auth/me`; never store session token/password in localStorage. Initial role landing views may be minimal and clearly unfinished, not fake functional dashboards.

**Gate:** valid and invalid registration/login, duplicate normalized email, role injection denied, four demo logins, session persistence/logout/expiry, CSRF rejection and throttling; protected API and frontend URL access denied correctly. No secrets in responses/logs. T01/T08 applicable subset verified.

### F03 - Reception patient records and doctor directory

**Read:** API section 3 and GET `/doctors` in section 4; D26/D27; UI receptionist patient page; T01.

- Implement `GET/POST /patients` for reception only: bounded search/pagination, assisted registration via same patient service and validations, safe result DTO. No plaintext or returned passwords. Implement authorized `GET /doctors` active list; historical inactive filter only admin.
- Build PatientManagement and shared doctor selector; connect actual API data and form validation. Show role-safe errors, empty search, loading and paging. Do not implement booking until F05.

**Gate:** search/create patient works on DB, duplicate/invalid details rejected, wrong role denied, doctor filter permissions and paging correct; assisted registration can log in. T01 subset verified.

### F04 - Doctor schedules and available slots

**Read:** API section 4 slots; DATABASE schedule rules; D11-D13/D24-D25; UI doctor/admin schedule; T02.

- Implement `GET/POST /slots`, `PATCH/DELETE /slots/{id}`; doctor own/admin authorized future scheduling, configured fixed duration/hours/weekdays, offset-qualified UTC boundaries, overlap rejection under doctor lock, no modifications to any referenced slot. Only active doctor/future/unreserved slots exposed to booking users.
- Build DoctorSchedule and AdminSchedules using shared schedule UI; add doctor/date/slot selection UI for subsequent booking. Date labels in clinic timezone. Connect filtering and conflict feedback.

**Gate:** create/edit/delete unreferenced future slot, wrong duration/outside hours/past/overlap denied, cross-doctor write denied, referenced-slot protection, available filter and concurrent overlap test on MySQL. T02 schedule subset verified.

### F05 - Appointment booking, lists and confirmation events

**Read:** API section 4 appointments, DATABASE booking rules, D14/D23-D25/D20; UI patient/reception/doctor appointment views; T02.

- Implement `POST /appointments`, list and detail endpoints. Patient own/reception verified patient; doctor own read. Use Idempotency-Key, canonical payload fingerprint, reservation uniqueness, locks and one transaction for appointment + reservation + delivered confirmation + eligible pending reminder + audit. Introduce reusable internal notification event functions now; worker and inbox are F13. Do not put commits in helpers needed later by walk-in.
- Implement BookAppointment, MyAppointments read view, reception booking and doctor appointment views. Shared slot selection and request-key retry behavior; retain key for ambiguous retry of same operation and new key for new intent. Refresh available slots on 409; no queue entry created yet. Return only contract-authorized fields.

**Gate:** real patient/reception booking, list/detail ownership and staff-only fields, occupied slot denied, two concurrent users produce exactly one booking/reservation, same key same payload replay and changed payload conflict, no orphan notifications/audit on rollback; correct confirmation/reminder events. T02 booking subset verified.

### F06 - Appointment cancellation

**Read:** API cancel route; DATABASE cancel rules; D14/D24; T03.

- Implement `POST /appointments/{id}/cancel` with role/ownership, expected version, future BOOKED-only, optional safe reason. Atomic status/version update, reservation release, pending reminder suppression and audit; never delete appointment history.
- Add cancel action and confirmation dialog to patient and reception appointment pages. Refresh lists/slots after success; on stale version display conflict and refresh rather than silently retry.

**Gate:** released slot available again, history retained, pending reminder suppressed, wrong owner, stale version, past/check-in/terminal cancel rejected. T03 cancellation subset verified.

### F07 - Appointment rescheduling

**Read:** API reschedule route; DATABASE reschedule rules; D14/D23-D25; T03.

- Implement `POST /appointments/{id}/reschedule` with sorted doctor/slot locks, expected version, availability and policy. Delete old reservation and flush before changing appointment slot; insert new reservation and notification events in same transaction; suppress obsolete reminder. Preserve original booking on failed replacement. Use existing booking/notification helpers without duplicating reservation logic.
- Add rescheduling form to patient and reception pages, reuse available slot selector; show current and new time, conflict/error handling, refresh versions.

**Gate:** success updates reservation/version and releases old slot, failed occupied replacement preserves original booking and notifications, stale/wrong-owner/after-check-in denied; cross-doctor lock order and rollback verified. T03 complete.

### F08 - Reception check-in and token allocation

**Read:** API section 5 check-in; DATABASE check-in rules; D15/D16/D18; T04/T11.

- Implement `POST /appointments/{id}/check-in`: reception only, correct clinic date/grace, BOOKED and expected version. Existing queue entry returned before stale/time checks after auth; lock doctor/slot/appointment/counter, allocate unique positive daily token, update linked appointment CHECKED_IN, suppress pending reminders and audit in one transaction. Create reusable arrival helper for F09 without nested commits.
- Add check-in action to reception appointment page, token/status receipt and clear already-checked-in behavior. Do not create queue on booking.

**Gate:** valid arrival gets token, simultaneous/repeated check-in returns same existing token/state, per-doctor/day uniqueness/reset, invalid time and wrong role denied, atomic rollback. T04/T11 subset verified.

### F09 - Walk-in registration and check-in

**Read:** API `/walk-ins`, DATABASE walk-in/booking/check-in, D17/D23; T04.

- Implement reception-only walk-in using existing patient selection/assisted registration and same-day future capacity. Combine booking and arrival internal helpers inside one transaction, preserve idempotency key replay, avoid two commits. No overbooking and no arbitrary slot creation.
- Add walk-in flow on reception queue/appointment page, real available slots, confirmation/token and no-capacity error.

**Gate:** valid walk-in creates one appointment/reservation/queue/token; duplicate retry returns same records; capacity failure leaves no orphan data, wrong role and invalid date denied. T04 complete.

### F10 - No-show management

**Read:** API `/appointments/{id}/no-show`, D15/D16/D24, DATABASE queue/no-show, T11.

- Implement reception-only no-show endpoint: BOOKED, no queue, expected version, server time strictly after slot start + grace; retain reservation/history, update version, suppress pending reminder if any and audit. Never auto-mark no-show.
- Add no-show action to reception appointment list with policy guidance and backend error handling. Display eligible state based on server policy; client time is not authoritative.

**Gate:** before/at deadline denied, just after deadline valid, checked-in/cancelled/completed/other-role denied; clinic date/DST boundary tested with fixed clock. T11 no-show subset verified.

### F11 - Doctor consultation and queue transitions

**Read:** API section 5 queue routes; PRD state model; DATABASE queue rules; D18/D19; T05/T11.

- Implement authorized `GET /queue`, `POST /queue/call-next`, `POST /queue/{id}/transition`. Doctor FIFO by check-in then token, at most one CALLED/SERVING entry per doctor across dates. Doctor owns call/start/skip/requeue/complete; authorized receptionist/doctor departure only from permitted states. Follow state table, expected version, required reasons, atomic linked appointment state/timestamps/version, audit and reservation/reminder changes. Terminal states never reopen.
- Build DoctorQueue and operational reception QueueManagement views. Wire actual actions; use server states and explicit reason/confirmation fields, refresh on mutation. No arbitrary patient selection for call-next or clinical triage.

**Gate:** FIFO, concurrent call cannot double-claim or create two active entries; valid state transitions and reason validation, stale version and illegal/terminal transitions denied, cross-doctor/role access denied, correct linked DB statuses and timestamps. T05/T11 operational subset verified.

### F12 - Live queue monitoring in all permitted portals

**Read:** API section 5 GET queue routes and section 7; D18/D27; UI queue pages; NFR03/T05/T09.

- Implement `GET /appointments/{id}/queue` with patient own token/state only, reception and assigned doctor appropriate staff view, valid no-entry returns data:null. Reuse role-safe queries, not a public queue feed. Admin sees no identifiable queue.
- Implement one reusable queue polling hook (config default 5s), non-overlapping requests, abort/cleanup on route unmount/logout, last successful update/stale warning, retry and refresh after mutations. Wire patient, reception and doctor pages/dashboards; use authorized data only.

**Gate:** patient cannot see other identities/order or another appointment; receptionist/doctor correctly filtered; live refresh across roles, network failure shows stale status, recovery and cleanup tested. T05 complete; T09 refresh subset verified.

### F13 - Notifications and scheduled reminders

**Read:** API section 6 notifications; DATABASE worker rules; D20/D24; T06.

- Complete patient inbox `/notifications` and `/notifications/{id}/read`. Reuse events created earlier, return delivered own notifications only, read idempotently. Implement independent scheduled worker with configurable poll interval and bounded batches. Follow lock order, recheck due/PENDING/current appointment status/version and suppress obsolete reminders. No external email/SMS or duplicate events; no worker launched per web request.
- Build Notifications page and real unread indicator. Show generic confirmation/reminder text; do not misrepresent old appointment time after reschedule. Update setup docs with worker start/stop command.

**Gate:** booking confirmation visible; due reminder delivered once on repeated/concurrent worker runs, early delivery denied, cancellation/reschedule/check-in suppress obsolete pending events, wrong owner denied, idempotent read. T06 complete.

### F14 - Administrator staff management

**Read:** API section 6 staff endpoints; D21/D26; DATABASE account management; T07/T08.

- Implement `GET/POST /admin/users`, `PATCH /admin/users/{id}`. Admin-only staff list/create/change role/active, doctor profile atomically if applicable, no patient conversion/hard delete. Protect last active admin under role lock, reject unsafe doctor changes while active work exists, revoke sessions and audit affected changes atomically. Reuse auth/password validation and safe DTOs.
- Build UserManagement with list/search, add staff, role/active changes, specialisation when needed, confirmation and safe errors. Keep admin schedule page integrated with F04.

**Gate:** valid staff role creation, role change/deactivation, session revocation and audit, final-admin protection (including concurrency), doctor active-work protection, no patient conversion, non-admin denied. T07 staff and T08 applicable subset verified.

### F15 - Operational reporting and admin dashboard

**Read:** API `/reports` and response schema; D22/D27; UI reports/admin; T07.

- Implement administrator-only date/doctor-filtered aggregate report. Use configured clinic-local inclusive dates converted to UTC half-open interval, max 90 days, inactive historical doctor filter. Calculate counts, utilisation, no-show eligible denominator/unresolved booked, served and median valid wait exactly per D22. Zero denominator/empty median null; no PII. Use efficient bounded aggregate queries and correct indexes, not browser-calculated totals or dummy data.
- Build Reports and AdminDashboard using actual report response, filters, date labels, count cards/tables, fractions as percentages, denominators and N/A where needed. Charts optional; no export or heavyweight chart dependency required.

**Gate:** deterministic known fixtures match every count/rate/median including empty and historical cases, date/doctor filters correct, no patient names and wrong-role access denied. T07 complete.

### F16 - Whole-portal integration, usability and design polish

**Read:** PRD FR01-FR10; UI_SPEC all pages; TEST_PLAN B01-B04 and NFR04.

- Connect all four landing dashboards to existing authorized API endpoints; complete navigation and home/login/logout redirects, appointment/queue/reminder summaries and staff/report actions. Remove Vite starter branding, dead buttons, unused placeholders and duplicate CSS/components. No feature expansion; only fix integration defects and finish missing specified UI.
- Use one accessible visual system (white/off-white, navy, teal), keyboard focus/labels, contrast, error feedback, responsive tables and navigation at mobile and desktop sizes. Do not expose protected information via direct URLs or stale authenticated client state after logout. Test actual API and UI consistency, not four independent demo sites.

**Gate:** B01-B04 smoke flows on real MySQL-backed app; desktop/mobile and keyboard checks, all required pages/operations present, no runtime mock data or broken navigation; lint/build and relevant tests pass. Record remaining issues before F17.

### F17 - Full verification, security, performance and setup

**Read:** TEST_PLAN all; PRD NFR01-NFR06; DATABASE backup/restore; all relevant prior test records.

- Run complete pytest suite, real MySQL concurrency tests, frontend lint/build and browser E2E (use existing runner or add a minimal documented Playwright setup). Verify T01-T11 and B01-B04; fix failed mandatory tests rather than weakening assertions. Check CSRF, session expiry/revocation, rate limit, wrong-role/owner, invalid state/version, injection-shaped input and no secret disclosure. Verify terminal no-reopen and retry behavior.
- Measure p95 ordinary API latency under 20 simulated concurrent sessions (target <=2s), record environment and samples. Verify queue 5s refresh/stale behavior. Check keyboard/contrast/mobile; fresh clean setup from lockfiles/migrations/seed; backup synthetic DB and restore to a distinct disposable schema, compare rows/invariants. Confirm worker start and all four demo logins. Never use dev DB for destructive tests or publish dumps.
- Update real test evidence (ID, expected, actual, command, exit code, status, date, retest), README installation/run/test instructions, known limitations. Targets are not actual results until measured. No fabricated evidence, security/WCAG certification or claimed clinical benefit.

**Gate:** all mandatory FR/NFR tests recorded PASS, no unresolved high/critical defects, repeatable run and restore demonstrated. If any prerequisite/test fails or is unavailable, mark FAIL/BLOCKED/NOT_RUN and report not release-ready; do not continue to F18 as verified release.

### F18 - Actual file ownership and final packaging

**Read:** actual tested source tree, Git diff/status, `docs/team-responsibilities.md`, verification record. Ignore old proposed file names when the real code uses different paths.

- Create `FILE_OWNERSHIP.md` at the repository root. Map every relevant tracked source/config/test/migration file or clearly bounded folder to one primary owner and state purpose/dependencies. Resolve shared helpers/app registration/config through primary ownership plus integration review, not duplicate source. Use P-1/P-2/P-3 until names are confirmed.
- P-1: all React runtime source, UI for all roles, shared frontend layout/CSS/hooks/API client and frontend build config. P-2: core Flask factory/config/security/auth, patient/doctor directory/appointment controllers and services, all ORM models/migrations, database SQL/DBML, shared backend helpers/config. P-3: schedule, check-in, walk-in, no-show, queue, admin, reporting, notification controllers/services/worker and all tests/fixtures/test config, verification and packaging. Frontend-located test files belong to P-3 as an explicit exception to P-1 runtime ownership. Record cross-module dependencies (e.g. P-3 arrival calls P-2 booking helper; P-2 booking calls P-3 notification event helper). Ownership is assigned responsibility, not authorship evidence. Everyone can review/integrate code.
- Generate `SmartCare_Complete.zip`, `P-1_Frontend.zip`, `P-2_Backend_Database.zip`, `P-3_Queue_Admin_Testing.zip` from the same verified source snapshot, preserving original paths. Include member-specific manifest and dependency README in each subset; do not claim subsets run independently. Do not include `.env`, credentials, local DB dumps, `.git`, virtual environments, `node_modules`, temp folders or unneeded generated artifacts. Include lockfiles and reproducible setup instructions in complete package.
- Verify archive integrity, compare member source file hashes to complete package, check every relevant file assigned once (shared references allowed; avoid duplicated ownership). Extract full package to a clean path and repeat appropriate startup/smoke checks if environment permits; record actual results. No invented attribution, screenshots, commits or progress.

**Gate:** complete tested snapshot and three clearly documented subsets, manifest and accurate release status. If source extraction cannot be rerun, state exactly which checks were not executed.

## 6. Session protocol (reduce repeated context and tokens)

### Start of every session

1. Read `.github/copilot-instructions.md`, the compact state at the top of `docs/PROGRESS.md` and ONLY the selected phase section in this file. Read the referenced parts of the API/database/UI/test contracts, then inspect relevant actual source files and `git status --short`. Use `rg`, file lists and targeted reads instead of re-reading the entire repo, long histories, lockfiles, generated files or reference docs. Load more only if a dependency/conflict requires it.
2. Confirm prerequisite statuses and actual code; state the narrow change set in a few lines. Implement current feature end to end (model/migration if needed -> service -> controller -> frontend -> tests). Keep user changes, do not rewrite working modules or update dependencies casually.
3. Run focused tests and relevant regressions; use actual commands established in F00/F01. Fix failures within scope. If prerequisite unavailable, record blocker and stop, not simulate a successful result. Never automatically push/merge/delete/reset or advance to another feature.
4. Update progress before ending even for a partial or failed attempt. Return a short summary of changed files, verified results, blocker and next recommended phase. Human chooses next phase. New session can resume from disk without pasted chat history.

### Compact state in existing `docs/PROGRESS.md`

At F00, add this at the top, preserving historical logs below. Keep the current state short (roughly 30-50 lines plus table); do not copy all source code, full terminal logs or prior conversations into it. Link to evidence files when available. Initially mark F00 IN_PROGRESS and remaining phases PENDING unless actual verification justifies another status.

```markdown
## Current state (feature implementation plan)
- Current phase: F00
- Last verified phase: none yet
- Next phase: F01 (only after F00 passes)
- Baseline: frontend/backend setup reported by developer; verification pending
- Accepted demo decisions: [IDs and actual changes]
- Environment and working commands: [verified paths, no secrets]
- Current blocker: [none or exact reason]
- Changed files in current session: [paths]
- Latest evidence: [command, exit code, result, evidence path]
- Resume action: [specific next task or test]

| Phase | Status | Evidence / short note |
| --- | --- | --- |
| F00 | IN_PROGRESS | Audit existing setup |
| F01 | PENDING | MySQL models and seed |
| ... | ... | Add all F00-F18 rows from phase index |
```

Allowed status: PENDING, IN_PROGRESS, DONE, FAIL, BLOCKED; test status PASS, FAIL, BLOCKED, NOT_RUN. A DONE phase must have its actual gate checks passing. If a regression breaks a DONE feature, reopen its status and log the regression. Keep detailed prior records under a separate historical section or an existing evidence path; never invent or erase real evidence.

### Short agent prompts

First session:

> Read `.github/copilot-instructions.md`, `docs/FEATURE_IMPLEMENTATION_PLAN.md` F00, and current `docs/PROGRESS.md`. Audit and align the existing setup only; do not recreate it. Verify the F00 gate, update progress, and stop.

Subsequent session (replace F01 with selected next phase):

> Implement F01 only in `docs/FEATURE_IMPLEMENTATION_PLAN.md`. Read current progress and the referenced contract sections. Reuse existing code, implement the feature and tests, verify its gate, update progress, and stop. Do not move to the next phase.

Resume interrupted session:

> Resume the current incomplete phase in `docs/PROGRESS.md`. Read its plan section, inspect current diff and pending tests, complete only the unfinished work, record real results, and stop.

Keep each request scoped; do not ask the agent to repeatedly generate a full project plan or print entire source files in chat. Markdown links are navigation, not a guarantee that referenced content was read; explicitly ask the agent to read the relevant files and verify its output.
