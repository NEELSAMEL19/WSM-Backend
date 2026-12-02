# Authentication Setup

The backend uses the custom `accounts.User` model for login and role-based
authorization. Login uses JWTs in HttpOnly cookies; warehouse and shuttle
endpoints use the user's `ADMIN`, `AUDITOR`, or `TECHNICIAN` role.

## Configure the database

Copy `.env.example` to `.env` and set `DATABASE_URL` to the Neon PostgreSQL
connection URL. Keep `.env` out of source control and rotate database
credentials if they have been shared publicly.

```powershell
python manage.py migrate
```

## Create an administrator

Create a Django superuser, then set the application role to `ADMIN`:

```powershell
python manage.py createsuperuser
python manage.py shell -c "from accounts.models import User; User.objects.filter(is_superuser=True).update(role='ADMIN')"
```

An authenticated Admin can create Auditor or Technician accounts through
`POST /api/auth/register/`. The endpoint does not allow creating another Admin.
Account listing, updating, deletion APIs, and demo-account seeding are not
included.

## Authentication endpoints

| Method | Path | Access |
| --- | --- | --- |
| `GET` | `/api/auth/csrf/` | Public |
| `POST` | `/api/auth/register/` | Admin |
| `POST` | `/api/auth/login/` | Public |
| `POST` | `/api/auth/token/refresh/` | Refresh cookie required |
| `POST` | `/api/auth/logout/` | Public |
| `GET` | `/api/auth/me/` | Authenticated |

Login sets `access_token` and `refresh_token` as HttpOnly cookies and does not
return token values in the response body. Call `/api/auth/csrf/` first and
send its token in the `X-CSRFToken` header for cookie-authenticated requests
that change data. Bearer-token authentication is also supported.

`AUTH_COOKIE_SECURE` follows `DJANGO_DEBUG` by default. For production, set
`DJANGO_DEBUG=False`, configure `DJANGO_ALLOWED_HOSTS`, and serve the API over
HTTPS.
