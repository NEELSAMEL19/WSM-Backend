# WSM Backend API Guide

Base URL for local development: `http://localhost:8000`

All API paths are case-sensitive and use JSON unless noted. The endpoints below
reflect the routes currently registered by the backend.

## Authentication and request requirements

Login uses JWTs in `HttpOnly` cookies named `access_token` and `refresh_token`.
The API also accepts a JWT in `Authorization: Bearer <access-token>`. Login does
not return either token in its JSON response.

For cookie-authenticated `POST`, `PATCH`, `PUT`, and `DELETE` requests, first
call `GET /api/auth/csrf/` and send the returned value as `X-CSRFToken`.
Browsers should retain the CSRF cookie and auth cookies. Bearer-token requests
do not need a CSRF header.

| Role | Access |
|---|---|
| Admin | User management, all warehouse reads and operations, audit logs, reports, shuttle |
| Auditor | Warehouse reads, dashboard, audit logs and reports, shuttle; cannot load/unload pallets or manage users |
| Technician | Warehouse reads and dashboard, load/unload pallets, shuttle; cannot manage users, audit logs, or reports |
| Unauthenticated | Health check and CSRF token; may log in |

`401 Unauthorized` means authentication is missing or invalid. `403 Forbidden`
means the authenticated role is not permitted, or a cookie-authenticated
state-changing request failed CSRF validation.

## Health

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/health/` | Public | Check that the service and database respond |

Example response:

```json
{"status": "ok"}
```

## Authentication

| Method | Path | Access | Request |
|---|---|---|---|
| GET | `/api/auth/csrf/` | Public | No body |
| POST | `/api/auth/login/` | Public | `username`, `password` |
| POST | `/api/auth/token/refresh/` | Valid refresh cookie | No body; refresh cookie required |
| POST | `/api/auth/logout/` | Public | No body; clears auth cookies |
| GET | `/api/auth/me/` | Authenticated | No body |
| POST | `/api/auth/register/` | Admin | `username`, `password`; optional `email`, `role` |

`POST /api/auth/register/` creates an Auditor or Technician. The default role is
`TECHNICIAN`; an Admin cannot be created through this endpoint.

Login request:

```http
POST /api/auth/login/
Content-Type: application/json

{
  "username": "warehouse-admin",
  "password": "<the password configured for this account>"
}
```

Successful login returns `200`, sets the two auth cookies, and returns:

```json
{"detail": "Login successful"}
```

Get the CSRF value before cookie-authenticated unsafe requests:

```http
GET /api/auth/csrf/
```

```json
{"csrfToken": "<csrf-token>"}
```

Current-user response example:

```json
{
  "id": 1,
  "username": "warehouse-admin",
  "email": "admin@example.com",
  "role": "ADMIN",
  "status": "Active",
  "date_joined": "2026-01-15T10:30:00Z"
}
```

## Admin user management

All routes in this section require an authenticated Admin. `DELETE` removes
access by setting the account inactive; it does not erase the user record.
The final active Admin cannot be deactivated.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/users/` | List users |
| POST | `/api/users/` | Create an Auditor or Technician |
| GET | `/api/users/<id>/` | View user details |
| PUT, PATCH | `/api/users/<id>/` | Update user fields |
| DELETE | `/api/users/<id>/` | Deactivate user access |
| POST | `/api/users/<id>/reset-password/` | Set a new password |

The list supports optional query parameters:

* `role=ADMIN`, `AUDITOR`, or `TECHNICIAN`
* `status=active` or `status=inactive`
* `search=<text>` matches username or email

Create-user example:

```http
POST /api/users/
Content-Type: application/json
Authorization: Bearer <access-token>

{
  "username": "new-technician",
  "email": "technician@example.com",
  "password": "<a strong password>",
  "role": "TECHNICIAN"
}
```

The `role` may be `AUDITOR` or `TECHNICIAN`; if omitted it defaults to
`TECHNICIAN`. Passwords must satisfy the configured Django password validators.
The response contains the created user without the password:

```json
{
  "id": 8,
  "username": "new-technician",
  "email": "technician@example.com",
  "role": "TECHNICIAN"
}
```

Update example (all fields are optional for `PATCH`):

```json
{
  "email": "updated@example.com",
  "role": "AUDITOR",
  "is_active": true
}
```

Reset-password request:

```json
{"password": "<a new strong password>"}
```

The reset response is `200` with `{"detail": "Password updated successfully."}`.
Successful deactivation returns `204` with no response body.

The equivalent Admin-only routes are also registered under `/api/auth/`:

| Method | Path |
|---|---|
| POST | `/api/auth/register/` |
| GET, POST | `/api/auth/admin/users/` |
| GET, PUT, PATCH, DELETE | `/api/auth/admin/users/<id>/` |
| POST | `/api/auth/admin/users/<id>/password/` |

## Warehouse

All warehouse reads require authentication. Pallet load/unload requires an
Admin or Technician. Audit logs and reports require an Admin or Auditor.

### Locations and pallets

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/api/warehouse/locations/` | Any authenticated role | List locations and occupancy counts |
| GET | `/api/warehouse/locations/<id>/` | Any authenticated role | View one location |
| GET | `/api/warehouse/pallets/` | Any authenticated role | List pallets |
| GET | `/api/warehouse/pallets/<id>/` | Any authenticated role | View one pallet |
| GET | `/api/warehouse/pallets/search/?q=<text>` | Any authenticated role | Search pallet number, barcode, or product |
| GET | `/api/warehouse/pallets/barcode/?barcode=<value>` | Any authenticated role | Look up exact barcode |

Location-list response example:

```json
{
  "total_locations": 25,
  "total_storage": 24,
  "occupied_locations": 3,
  "free_locations": 21,
  "locations": [
    {
      "id": 1,
      "location_code": "A1",
      "row_number": 1,
      "column_letter": "A",
      "location_type": "TRANSFER",
      "is_occupied": false,
      "pallet": null
    }
  ]
}
```

Pallet response example:

```json
{
  "id": 1,
  "pallet_number": "DEMO-PALLET-001",
  "barcode": "DEMO-BARCODE-001",
  "product_name": "Demo Widget",
  "quantity": 12,
  "location_code": "B1",
  "created_at": "2026-01-15T10:30:00Z",
  "updated_at": "2026-01-15T10:30:00Z"
}
```

The search query `q` and barcode query `barcode` are required. Search is a
case-insensitive partial match; barcode lookup is exact. Missing values return
`400`; an unknown exact barcode returns `404`.

### Load and unload pallets

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/api/warehouse/load/` | Admin, Technician | Put a pallet in a free storage location |
| POST | `/api/warehouse/unload/` | Admin, Technician | Remove the pallet from its location |

Load request:

```json
{
  "pallet_number": "PALLET-100",
  "barcode": "BARCODE-100",
  "product_name": "Example Component",
  "quantity": 10,
  "location": 2
}
```

`location` is the storage location's numeric database ID, not its location
code. The location must be empty; the transfer point cannot store pallets.
`pallet_number` and `barcode` must be unique, and `quantity` must be positive.

Successful load returns `201`:

```json
{
  "message": "Pallet loaded successfully.",
  "pallet": {
    "id": 12,
    "pallet_number": "PALLET-100",
    "barcode": "BARCODE-100",
    "product_name": "Example Component",
    "quantity": 10,
    "location_code": "B1",
    "created_at": "2026-01-15T10:30:00Z",
    "updated_at": "2026-01-15T10:30:00Z"
  },
  "location": "B1"
}
```

Unload request:

```json
{"location": 2}
```

`location` is the occupied storage location's numeric database ID. A successful
unload returns `200`:

```json
{
  "message": "Pallet unloaded successfully.",
  "pallet_number": "PALLET-100",
  "location": "B1",
  "status": "AVAILABLE"
}
```

Loading an occupied/invalid location or unloading an empty/transfer location
returns `400`.

### Dashboard, audit log, and reports

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/api/warehouse/dashboard/` | Any authenticated role | Warehouse summary, pallets, occupancy history |
| GET | `/api/warehouse/audit-logs/` | Admin, Auditor | Pallet load/unload activity, newest first |
| GET | `/api/warehouse/reports/inventory/` | Admin, Auditor | Current inventory and product totals |
| GET | `/api/warehouse/reports/activity/` | Admin, Auditor | Load/unload totals grouped by date |

Dashboard returns live warehouse counts and pallet records. `occupancy_history`
contains the previous seven days for Admins and Auditors; Technicians receive an
empty history list.

Audit-log item example:

```json
{
  "id": 1,
  "action": "LOAD",
  "actor_username": "new-technician",
  "pallet_number": "PALLET-100",
  "barcode": "BARCODE-100",
  "product_name": "Example Component",
  "quantity": 10,
  "location_code": "B1",
  "occurred_at": "2026-01-15T10:30:00Z"
}
```

Inventory report example:

```json
{
  "summary": {
    "total_storage_locations": 24,
    "occupied_locations": 1,
    "free_locations": 23,
    "pallet_count": 1,
    "total_quantity": 10
  },
  "products": [
    {
      "product_name": "Example Component",
      "pallet_count": 1,
      "total_quantity": 10
    }
  ]
}
```

Activity report example:

```json
{
  "summary": {
    "total_events": 2,
    "loads": 1,
    "unloads": 1
  },
  "activity_by_day": [
    {"day": "2026-01-15", "loads": 1, "unloads": 1}
  ]
}
```

## Shuttle

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/api/shuttle/` | Any authenticated role | View the first registered shuttle |

Example response:

```json
{
  "id": 1,
  "identifier": "SHUTTLE-001",
  "status": "AVAILABLE",
  "battery_percentage": 100
}
```

If no shuttle is registered, the response is `404` with
`{"message": "No shuttle found."}`. There are currently no shuttle create,
update, or control endpoints.

## Demo data

The `seed_demo` management command creates demo accounts and sample warehouse
data from environment variables. Set `EVAL_ADMIN_USERNAME` /
`EVAL_ADMIN_PASSWORD`, `EVAL_AUDITOR_USERNAME` / `EVAL_AUDITOR_PASSWORD`, and
`EVAL_TECHNICIAN_USERNAME` / `EVAL_TECHNICIAN_PASSWORD`, then run:

```text
python manage.py seed_demo
```

Passwords must be distinct per account, 12-128 characters, and contain no
whitespace. The command does not assign default passwords. Its sample pallet
barcodes are `DEMO-BARCODE-001`, `DEMO-BARCODE-002`, and `DEMO-BARCODE-003`.
Location IDs can vary; query `/api/warehouse/locations/` and choose a free
`STORAGE` location before loading a pallet.
