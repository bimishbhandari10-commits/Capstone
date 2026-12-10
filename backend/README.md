# Backend

The current Flask application is a development skeleton with `GET /api/v1/health`. Configure `backend/.env` for a local MySQL or Railway public TCP connection, then run it from this directory after installing `requirements.txt`:

```powershell
python run.py
```

The development server listens on `http://localhost:5000`. To verify the configured database, run `python -m scripts.check_database`; it executes only `SELECT VERSION()` and `SELECT 1`. Run the backend tests from the repository root with `python -m pytest`.

`backend/config.py` loads `backend/.env` without overriding process environment variables. It supports Railway `MYSQL_PUBLIC_URL`, `DATABASE_URL`, `MYSQL_URL`, and local/Railway host variables. Public Railway connections use TLS; `DB_SSL_VERIFY=true` verifies certificates and `DB_SSL_VERIFY=false` is available only for the Railway proxy certificate issue. Secrets must stay outside Git, logs and frontend code. Automated database tests use a separate `TEST_DATABASE_URL`.

F01 migration commands:

```powershell
Set-Location backend
python -m flask --app app:create_app db upgrade
$env:DEMO_PASSWORD='<secure-local-value>'
python -m scripts.seed_database
python -m scripts.check_database
```

The seed is rerunnable and creates six fictional active accounts plus isolation fixtures and future slots. The migration defines exactly 12 application tables; Alembic also uses one separate `alembic_version` table. Historical SQL files remain reference-only.
