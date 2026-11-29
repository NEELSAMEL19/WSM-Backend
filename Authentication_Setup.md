# Authentication Setup

This guide walks through the authentication implementation in this project,
step by step. It covers the custom user model, role-based account creation,
JWT authentication, and the HttpOnly-cookie flow now used for login and token
refresh.

## Step 1 – Create a virtual environment

From the project directory (the directory containing `manage.py`), run:

```powershell
py -m venv venv
```

This creates an isolated Python environment so the project's packages do not
interfere with other Python projects on the computer.

## Step 2 – Activate the virtual environment

In PowerShell, run:

```powershell
.\venv\Scripts\Activate.ps1
```

When activation succeeds, the prompt normally shows `(venv)`. If PowerShell
does not allow activation, use `.\venv\Scripts\python.exe` instead of `python`
in the commands below.

## Step 3 – Install the project packages

```powershell
python -m pip install Django djangorestframework djangorestframework-simplejwt django-cors-headers
```

These packages provide:

- **Django** – the web framework, user model, password hashing, and CSRF
  protection.
- **Django REST Framework** – API views, serializers, and permissions.
- **SimpleJWT** – JWT creation and validation.
- **django-cors-headers** – CORS support if a browser frontend is hosted on a
  different origin.

## Step 4 – Create the Django project

For a new project, run this from the project directory:

```powershell
django-admin startproject config .
```

`config` is the project configuration package. The final `.` tells Django to
create it in the current directory rather than making another nested
directory. This repository already has the `config` package, so do not rerun
this command in the existing project.

## Step 5 – Create the accounts app

For a new project, run:

```powershell
python manage.py startapp accounts
```

The `accounts` app contains the custom user model, serializers, permissions,
authentication class, views, and API routes. It is already present in this
repository.

## Step 6 – Register the required Django apps

In `config/settings.py`, ensure the relevant apps are in `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    # Django apps ...
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'accounts',
]
```

`rest_framework` enables the API framework, `rest_framework_simplejwt`
provides JWT support, `corsheaders` provides CORS middleware, and `accounts`
registers this project's authentication app with Django.

## Step 7 – Configure the custom user model

In `config/settings.py`, set:

```python
AUTH_USER_MODEL = 'accounts.User'
```

This tells Django to use the project's custom `User` model instead of the
built-in user model. Configure this before applying migrations to a new
database, because changing the user model after migrations can be difficult.

## Step 8 – Define the custom user and roles

The custom model lives in `accounts/models.py`. Its role field provides the
application roles:

```python
from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):

    ROLE_CHOICES = (
        ('ADMIN', 'Admin'),
        ('AUDITOR', 'Auditor'),
        ('TECHNICIAN', 'Technician'),
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='TECHNICIAN'
    )

    def __str__(self):
        return self.username
```

`AbstractUser` supplies Django's built-in user fields and authentication
behavior. `ROLE_CHOICES` limits the application role to `ADMIN`, `AUDITOR`, or
`TECHNICIAN`; new users default to `TECHNICIAN`. Django hashes passwords when
users are created with `create_user()`. The `__str__` method displays the
username in the Django admin and other model representations.

## Step 9 – Configure REST Framework and cookie-aware JWT authentication

In `config/settings.py`, configure DRF to use the project's authentication
class:

```python
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'accounts.authentication.CookieJWTAuthentication',
    ),
}

AUTH_COOKIE_SECURE = not DEBUG
AUTH_COOKIE_SAMESITE = 'Lax'
```

`CookieJWTAuthentication` is defined in `accounts/authentication.py`. It
accepts JWTs from the `access_token` cookie and also continues to accept the
`Authorization: Bearer <token>` header for existing clients. If it authenticates
from the cookie, it enforces Django CSRF validation for unsafe methods such as
POST, PUT, PATCH, and DELETE.

The `Secure` cookie flag follows `DEBUG`: it is enabled when `DEBUG=False` and
disabled for local HTTP development. `SameSite=Lax` is the default cookie
policy.

## Step 10 – Create or update database migrations

From the project directory, run:

```powershell
python manage.py makemigrations accounts
```

Migrations describe database changes made to models. This repository already
contains the initial `accounts` migration, so Django may report that there are
no new model changes. Create a new migration whenever you later change a
model.

## Step 11 – Apply database migrations

```powershell
python manage.py migrate
```

This applies pending migrations and creates the tables needed by Django,
including the custom `accounts.User` table, authentication and permissions
tables, and session tables.

## Step 12 – Create the serializers

Serializers validate incoming API data and convert model objects to JSON.
`accounts/serializers.py` defines:

- **RegisterSerializer** – accepts username, email, password, and role.
  Password is write-only, and `create_user()` hashes it before saving.
- **UserSerializer** – returns the current user's id, username, email, and
  application role without exposing the password.

The registration serializer is:

```python
from rest_framework import serializers
from .models import User


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'role']

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)
```

`write_only=True` prevents the submitted password from appearing in responses.
Using `create_user()` ensures Django hashes the password before saving it.

## Step 13 – Create the registration API view

`RegisterView` in `accounts/views.py` uses `RegisterSerializer` to create
accounts. It requires an authenticated user and the `IsAdminRole` permission.
This ensures registration is not available to anonymous users.

The role-specific permission is added in Step 22. It checks the custom
application role rather than Django's `is_staff` flag.

The relevant view configuration is:

```python
class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]
```

`CreateAPIView` handles the create operation, `queryset` identifies the model,
and `serializer_class` validates and saves the submitted account details.

## Step 14 – Create the accounts URL routes

`accounts/urls.py` connects the views to the API paths. The current routes
include:

```python
from django.urls import path
from .views import (
    CSRFTokenView,
    CurrentUserView,
    LoginView,
    LogoutView,
    RefreshTokenView,
    RegisterView,
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('csrf/', CSRFTokenView.as_view(), name='csrf'),
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', RefreshTokenView.as_view(), name='token_refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('me/', CurrentUserView.as_view(), name='current_user'),
]
```

The cookie-based login and refresh views replace SimpleJWT's default views in
these routes; the default views return JWTs in the response body.

## Step 15 – Connect the accounts routes to the project

In `config/urls.py`, include the accounts URL configuration:

```python
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('accounts.urls')),
]
```

The `api/auth/` prefix is added to each route in `accounts/urls.py`. For
example, the login endpoint is `POST /api/auth/login/`.

## Step 16 – Implement cookie-based login and refresh

`LoginView` and `RefreshTokenView` are implemented in `accounts/views.py`.
They use SimpleJWT to verify credentials and validate refresh tokens, then
place the resulting JWTs in cookies:

| Cookie | Purpose |
| --- | --- |
| `access_token` | Authenticates normal API requests |
| `refresh_token` | Obtains a new access token after the access token expires |

Both cookies are HttpOnly, use `Path=/`, and have max ages based on the
configured SimpleJWT token lifetimes. Login returns a success message in JSON,
not the JWT values. Refresh reads the refresh token from its cookie and returns
a message while setting a new access cookie.

The login and refresh endpoints are CSRF-protected because they issue or
renew browser authentication cookies. The current SimpleJWT defaults do not
rotate the refresh token.

## Step 17 – Create the current-user serializer

`UserSerializer` in `accounts/serializers.py` defines the safe user details
returned to the client:

```python
from rest_framework import serializers
from .models import User


class UserSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'role']
```

It intentionally does not include the password.

## Step 18 – Create the current-user API view

`CurrentUserView` in `accounts/views.py` requires authentication and serializes
`request.user`:

```python
class CurrentUserView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
```

When the request uses the access cookie, `CookieJWTAuthentication` validates
it and supplies the authenticated user. Existing Bearer-token clients are also
supported.

## Step 19 – Add the CSRF and current-user routes

The route list in Step 14 includes `csrf/` and `me/`:

- `GET /api/auth/csrf/` returns a CSRF token for the client and causes Django
  to set the CSRF cookie.
- `GET /api/auth/me/` returns information about the authenticated user.

The CSRF token must be sent in the `X-CSRFToken` header with cookie-based
requests that change data.

## Step 20 – Create the first administrator account

Create a Django superuser:

```powershell
python manage.py createsuperuser
```

This creates a user that can access Django's administration site. The
application's registration permission checks the separate custom `role`
field, so the role also needs to be set to `ADMIN`.

## Step 21 – Assign the `ADMIN` application role

Run:

```powershell
python manage.py shell -c "from accounts.models import User; User.objects.filter(is_superuser=True).update(role='ADMIN')"
```

`createsuperuser` makes the account a Django superuser but does not change the
custom role field. This command updates the role so the account can create
users through `/api/auth/register/`.

## Step 22 – Add the Admin-role permission

`accounts/permissions.py` defines `IsAdminRole`. Its permission check
requires an authenticated user with `request.user.role == 'ADMIN'`.

This is different from `permissions.IsAdminUser`, which checks Django's
`is_staff` flag. The custom permission matches this project's application
roles and prevents `AUDITOR` and `TECHNICIAN` users from registering accounts.

The permission is implemented as:

```python
from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'ADMIN'
        )
```

## Step 23 – Protect the registration view

`RegisterView` uses both authentication and the custom role permission:

```python
permission_classes = [permissions.IsAuthenticated, IsAdminRole]
```

Both checks must pass before Django creates the account. The registration
endpoint is:

```text
POST /api/auth/register/
```

The related imports and complete registration view are:

```python
from rest_framework import generics, permissions
from .models import User
from .serializers import RegisterSerializer
from .permissions import IsAdminRole


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]
```

## Step 24 – Start the development server

```powershell
python manage.py runserver
```

By default, the server is available at `http://127.0.0.1:8000/`. The auth API
base path is `http://127.0.0.1:8000/api/auth/`.

## Step 25 – Test login and cookies with Postman

1. Send `GET http://127.0.0.1:8000/api/auth/csrf/`.
2. Read the `csrfToken` value from the JSON response.
3. Send `POST http://127.0.0.1:8000/api/auth/login/` with JSON credentials:

   ```json
   {
     "username": "admin1",
     "password": "<your-password>"
   }
   ```

4. Add the `X-CSRFToken` request header with the token from Step 2.
5. Keep the cookies returned by the login response. The response body contains
   a success message; the access and refresh JWTs are in the HttpOnly cookies.
6. Send `GET http://127.0.0.1:8000/api/auth/me/`. Postman should send the
   access cookie and receive the current user's details.
7. When needed, send `POST http://127.0.0.1:8000/api/auth/token/refresh/` with
   the refresh cookie and an `X-CSRFToken` header.
8. To log out, send `POST http://127.0.0.1:8000/api/auth/logout/` with an
   `X-CSRFToken` header. The response expires both cookies.

During local development, `DEBUG=True`, so the auth cookies are not marked
`Secure`; this allows them to work over local HTTP.

## Step 26 – Create Auditor and Technician accounts

After signing in as an `ADMIN`, create accounts with requests to
`POST /api/users/`. For example:

```json
{
  "username": "technician1",
  "email": "technician@example.com",
  "password": "<choose-a-strong-password>",
  "role": "TECHNICIAN"
}
```

```json
{
  "username": "auditor1",
  "email": "auditor@example.com",
  "password": "<choose-a-strong-password>",
  "role": "AUDITOR"
}
```

Send the access cookie with these requests. Since registration is a POST
request authenticated by a cookie, include the CSRF token in
`X-CSRFToken` as well.

Registration creates `AUDITOR` and `TECHNICIAN` accounts; an Admin role cannot
be assigned through this endpoint. Passwords must be at least eight characters
and pass the configured Django password validators. The older
`POST /api/auth/register/` route remains available for compatibility.

## Admin account management API

The following endpoints require an authenticated user whose application role
is `ADMIN`. Browser clients using the authentication cookie must also send the
CSRF token on each write request.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/users/` | List accounts. Optional `role`, `status=active\|inactive`, and `search` query parameters filter by role, account status, or username/email. |
| `POST` | `/api/users/` | Create an account with username, email, password, and optional role. |
| `GET` | `/api/users/<id>/` | Read one account's safe profile. |
| `PATCH` | `/api/users/<id>/` | Update username, email, role (`AUDITOR` or `TECHNICIAN`), and/or `is_active`. |
| `POST` | `/api/users/<id>/reset-password/` | Set a new account password using `{"password":"..."}`. |
| `DELETE` | `/api/users/<id>/` | Remove login access by deactivating the account; its records are retained. |

For example, deactivate an account while changing its role:

```json
{
  "role": "AUDITOR",
  "is_active": false
}
```

Deactivation removes login access without deleting the account or its related
records. The password reset endpoint hashes the new password and applies the
configured password validators; passwords are never returned by the API. The
last active Admin account cannot be deactivated, preventing administrative
lockout. The earlier `/api/auth/admin/users/` management routes remain
available for compatibility.

## Step 27 – Use the cookie flow from a browser frontend

For browser requests, include `credentials: 'include'` so cookies are stored
and sent. Fetch a CSRF token before login, then send it in the header:

```javascript
const csrfResponse = await fetch('/api/auth/csrf/', {
  credentials: 'include',
});
const { csrfToken } = await csrfResponse.json();

const loginResponse = await fetch('/api/auth/login/', {
  method: 'POST',
  credentials: 'include',
  headers: {
    'Content-Type': 'application/json',
    'X-CSRFToken': csrfToken,
  },
  body: JSON.stringify({ username, password }),
});
```

Continue using `credentials: 'include'` for authenticated browser calls.
JavaScript cannot read the JWT values because the auth cookies are HttpOnly;
the browser sends them automatically. Include the CSRF header on POST, PUT,
PATCH, and DELETE requests.

## Step 28 – Production configuration notes

Before deploying:

1. Set `DEBUG=False` and configure `ALLOWED_HOSTS`. Auth cookies then use the
   `Secure` flag and require HTTPS.
2. The default auth cookie policy is `SameSite=Lax`, suitable when the frontend
   and API are same-site.
3. For a cross-site frontend, configure `AUTH_COOKIE_SAMESITE = 'None'` and
   keep auth cookies `Secure`. Also configure
   `CSRF_COOKIE_SAMESITE = 'None'` and `CSRF_COOKIE_SECURE = True`.
4. For a cross-origin frontend, configure an explicit `CORS_ALLOWED_ORIGINS`,
   `CORS_ALLOW_CREDENTIALS = True`, and the frontend origin in
   `CSRF_TRUSTED_ORIGINS`. Do not allow arbitrary origins when credentials are
   enabled.
5. Keep `SECRET_KEY` out of source control and use a production-grade database
   and deployment configuration.

The current logout endpoint clears the browser's cookies but does not
blacklist JWTs on the server. A copied refresh token remains valid until it
expires.

## Step 29 – Run the tests and Django checks

```powershell
python manage.py test accounts
python manage.py check
```

The authentication tests cover setting cookies at login, authenticating with
the access cookie, refreshing from the refresh cookie, rejecting missing
refresh cookies, clearing cookies on logout, and enforcing CSRF for refresh.
