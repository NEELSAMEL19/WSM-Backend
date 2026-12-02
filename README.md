# WSM Backend

Django REST Framework API for warehouse locations, pallets, shuttle status,
authentication, role-based access, occupancy history, audit logs, and reports.

## Requirements

- Python 3.13
- PostgreSQL; configure the Neon connection URL with `DATABASE_URL`

## Local setup

Create and activate a virtual environment, then install dependencies:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `DATABASE_URL` in `.env` to your Neon connection URL. The connection URL
contains a password, so keep `.env` private and never commit it. Rotate any
database password that has been shared in chat or another public place.

Apply database migrations:

```powershell
python manage.py migrate --noinput
```

Create the initial administrator account when needed:

```powershell
python manage.py createsuperuser
python manage.py shell -c "from accounts.models import User; User.objects.filter(is_superuser=True).update(role='ADMIN')"
```

Admins can create Auditor and Technician accounts through
`POST /api/auth/register/`. Account listing, updating, and deletion endpoints
and demo-account seeding are not enabled. Authentication and role-based
authorization remain active.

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
- `DATABASE_URL`: PostgreSQL connection URL. The example uses Neon-compatible
  `sslmode=require` and `channel_binding=require` options.
- `SQLITE_PATH`: optional local SQLite override; if set, it takes precedence
  over `DATABASE_URL`.
- `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`: comma-separated origins
  for browser clients.

The `DATABASE_URL` must be set for PostgreSQL. `SQLITE_PATH` can be used to
override it for local development.

## Main API routes

- Authentication: `/api/auth/`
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
