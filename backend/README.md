# Backend

The current Flask application is a development skeleton with `GET /api/v1/health`. Configure `backend/.env` for a local MySQL or Railway public TCP connection, then run it from this directory after installing `requirements.txt`:

```powershell
python run.py
```

The development server listens on `http://localhost:5000`. To verify the configured database, run `python -m scripts.check_database`; it executes only `SELECT VERSION()` and `SELECT 1`. Run the backend tests from the repository root with `python -m pytest`.

`backend/config.py` loads `backend/.env` without overriding process environment variables. It supports Railway `MYSQL_PUBLIC_URL`, `DATABASE_URL`, `MYSQL_URL`, and local/Railway host variables; Railway public TCP always uses verified TLS. Secrets must stay outside Git, logs and frontend code. Automated database tests use a separate `TEST_DATABASE_URL`. MySQL models, migrations and application persistence are not implemented yet; see F01 in `docs/FEATURE_IMPLEMENTATION_PLAN.md`.
