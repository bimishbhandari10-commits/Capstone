# SmartCare repository instructions

Active execution phases are defined in `docs/FEATURE_IMPLEMENTATION_PLAN.md`.

SmartCare is an ITS320 educational, single-clinic appointment and queue prototype. Build one integrated application using React JavaScript/Vite, Flask 3.1/SQLAlchemy/Alembic and MySQL 8.4 InnoDB. Use synthetic data only. No real clinical records, billing, prescriptions, telehealth, SMS/email, second backend or alternative database.

## Workflow and context

- `docs/FEATURE_IMPLEMENTATION_PLAN.md` is the active execution plan (F00-F18); it supersedes old numbered stages. `docs/PROGRESS.md` is the resume state. Frontend/backend setup is reported done, not verified: F00 inspects and preserves current code; never re-scaffold working setup.
- Read progress, the requested phase section, and only the relevant portions of `docs/PRD.md`, `DECISIONS.md`, `API_CONTRACT.md`, `DATABASE.md`, `UI_SPEC.md` and `TEST_PLAN.md`. Inspect nearby source, manifests and Git diff. Read more only when needed. Do not scan generated dependencies, full logs or historical reference docs routinely.
- Implement only the selected feature phase, including tests and UI/API integration. If no phase is specified, identify the next eligible phase and ask for selection. If interrupted, resume unfinished work from progress; never automatically advance. Report conflicts/blockers and preserve real evidence. Do not silently change requirements, schema or unapproved demo settings.
- F00 aligns older `AGENTS.md`, scoped instructions, prompts and legacy stage references with this plan; preserve useful security/quality rules and historical logs. No ownership-based editing restrictions. Do not overwrite user changes, delete uncertain files, expose credentials, or push/merge/deploy without instruction.

## Code and architecture

- Keep all runtime React code in `frontend/`. Use existing app structure, reusable components, role-based pages, shared API client/hooks, modular CSS and React Router. Use actual API data and handle loading/empty/error/success/409 states. Responsive, keyboard accessible, labeled controls, visible focus. No fake dashboard totals or auth tokens/passwords in localStorage.
- Flask `routes/` are HTTP controllers; `services/` hold business logic and transaction boundaries; `models/` are ORM mappings. Reuse existing app factory, blueprints, validation/serialization and shared helpers. Do not duplicate controllers, create one backend per person, use fat routes, or introduce generic abstraction layers unnecessarily. Keep auth, booking, schedules, arrival, queue, admin, notifications and reporting modular. A helper inside a larger transaction must not commit independently.
- Follow `/api/v1` contract, response envelopes, server-side role/record ownership, validation, opaque hashed session tokens, adaptive password hashes, CSRF, login limits and safe errors. No credentials, patient data or raw tokens in logs. UI guards are not authorization. Follow DATABASE.md lock order, uniqueness/FKs, versions, idempotent retries and atomic state changes. Use UTC storage and configured clinic timezone. Preserve 12 tables and baseline SQL; approved schema changes via migrations only.
- Prefer readable focused functions, meaningful names, existing dependencies and bounded queries. Avoid duplicate logic and speculative optimization. Test regression risks when refactoring. Do not perform unrelated cleanup.

## Verification and handoff

- Add focused tests in every feature phase. Run actual established commands (typically `python -m pytest tests -q`, `npm --prefix frontend run lint`, `npm --prefix frontend run build`; use focused paths first). Real MySQL with guarded separate test database is required for integration/concurrency; mocks/SQLite are not proof of InnoDB behavior. Never drop/truncate an unverified target. Do not claim tests passed unless run and passed.
- Before ending, update the compact state at the top of `docs/PROGRESS.md`: phase status, changes, actual commands/results, evidence, blockers, exact resume action and next phase. Preserve past records. DONE means the phase gate passed; otherwise mark IN_PROGRESS/FAIL/BLOCKED and tests NOT_RUN when appropriate. Keep chat summary short. Full release requires F17 verification, not just generated code.
- Ownership is assigned after the integrated app works: P-1 frontend runtime, P-2 core backend/database/models/migrations, P-3 operational backend (schedules, arrivals/queues, admin, reports, notifications) and all tests. Tests located in frontend are P-3's exception. Use modular boundaries throughout, but do not enforce ownership during implementation. F18 generates actual `FILE_OWNERSHIP.md` and complete/member archives from the same verified snapshot; no false authorship claims or separate runnable subsets.
