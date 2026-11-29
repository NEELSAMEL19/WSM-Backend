# WSM Backend

Django REST Framework API for warehouse locations, pallets, shuttle status,
authentication, role-based user management, occupancy history, audit logs,
and reports.

## Requirements

- Python 3.13
- SQLite for local evaluation; PostgreSQL can be selected with `DATABASE_URL`

## Local setup

Create and activate a virtual environment, then install dependencies:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set the six `EVAL_*` username/password values in `.env`. Use separate
disposable passwords, each 12–128 characters with no whitespace. Never commit
`.env` or use hosted credentials for local testing.

Migrate and seed the database:

```powershell
python manage.py migrate --noinput
python manage.py seed_demo
```

The seed command initializes the 5×5 warehouse, creates or updates the three
demo accounts from the environment, creates synthetic pallet and shuttle
records without deleting existing data, and prepares occupancy history. It is
safe to rerun.

Start the API:

```powershell
python manage.py runserver 127.0.0.1:8000 --noreload
```

The unauthenticated readiness endpoint is `GET /health/`.

## Configuration

Copy `.env.example` to `.env` and configure values as needed:

- `DJANGO_SECRET_KEY`: required when `DJANGO_DEBUG=False`; development uses a
  process-local key if omitted.
- `DJANGO_DEBUG` and `DJANGO_ALLOWED_HOSTS`: Django runtime configuration.
- `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, `SESSION_COOKIE_SECURE`, and
  `CSRF_COOKIE_SECURE`: HTTPS deployment security settings. Configure HSTS
  only after confirming the deployed domain is HTTPS-only; enable
  `SECURE_HSTS_INCLUDE_SUBDOMAINS` or `SECURE_HSTS_PRELOAD` only when every
  affected hostname is guaranteed to remain HTTPS.
- `DJANGO_SECURE_PROXY_SSL_HEADER`: set to `True` only when the trusted
  deployment proxy sets `X-Forwarded-Proto`.
- `DJANGO_EMAIL_BACKEND`: development defaults to the console backend;
  production defaults to SMTP.
- `SQLITE_PATH`: SQLite file path; takes precedence over `DATABASE_URL`.
- `DATABASE_URL`: optional PostgreSQL connection URL for hosted deployments.
- `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`: comma-separated origins
  for browser clients.
- `EVAL_ADMIN_USERNAME`, `EVAL_ADMIN_PASSWORD`,
  `EVAL_AUDITOR_USERNAME`, `EVAL_AUDITOR_PASSWORD`,
  `EVAL_TECHNICIAN_USERNAME`, and `EVAL_TECHNICIAN_PASSWORD`: demo account
  credentials required by `seed_demo`.

SQLite is intended for local evaluation. Hosted deployments should use a
persistent PostgreSQL database and set `DATABASE_URL`; do not rely on an
ephemeral application filesystem for durable data.

## Main API routes

- Authentication: `/api/auth/`
- User management (Admin): `/api/users/`
- Warehouse, pallets, dashboard, audit logs, and reports: `/api/warehouse/`
- Shuttle status: `/api/shuttle/`

All API routes except `/health/` require authentication unless specifically
noted in the endpoint documentation.

## Checks

```powershell
python manage.py check
python manage.py test
```

`Warehouse_module.md` and `Shuttle_module.md` describe the warehouse and
shuttle APIs. The separate UI repository is not included in this repository.
