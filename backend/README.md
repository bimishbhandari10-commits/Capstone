# Backend

The backend is a Flask application factory in `app/` with SQLAlchemy, Alembic migrations and blueprints under `app/controllers/`.

From the repository root:

```powershell
Set-Location backend
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Set `MYSQL_PUBLIC_URL`, `SECRET_KEY` and TLS settings in `backend/.env`. The application uses the configured Railway MySQL database; do not switch it to a local or alternate database.

Apply migrations and optionally seed synthetic demo data:

```powershell
.\.venv\Scripts\python.exe -m flask --app app:create_app db upgrade
.\.venv\Scripts\python.exe -m scripts.seed_database
```

Start the server:

```powershell
.\.venv\Scripts\python.exe run.py
```

The development server listens on `http://127.0.0.1:5000`.

Verify the database connection:

```powershell
.\.venv\Scripts\python.exe -m scripts.check_database
```

This executes only `SELECT VERSION()` and `SELECT 1`; it makes no writes.

Run tests from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
```

`backend/config.py` loads `backend/.env` without overriding process environment variables. It supports Railway `MYSQL_PUBLIC_URL`, `DATABASE_URL`, `MYSQL_URL`, and local/Railway host variables. Public Railway connections use TLS; `DB_SSL_VERIFY=true` verifies certificates and `DB_SSL_VERIFY=false` is available only for the Railway proxy certificate issue. Secrets must stay outside Git, logs and frontend code. Automated database tests use a separate `TEST_DATABASE_URL`.
