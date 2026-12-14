# System Architecture (`docs/architecture.md`)

## 1. High-Level Overview
The Employee Support Ticket & SLA Tracking System is a full-stack web application built with a **FastAPI** REST backend, **SQLAlchemy 2.0 + Alembic** persistence (SQLite for local dev/testing, PostgreSQL-compatible), and a **React + TypeScript + Vite** frontend.

```
+---------------------------+       HTTP / JSON + JWT       +-------------------------------+
|  React + Vite Frontend    | ----------------------------> |  FastAPI Backend (:8000)      |
|  - LoginForm              |                               |  - routers/auth.py            |
|  - SlaDashboard           | <---------------------------- |  - routers/tickets.py         |
|  - TicketFilters          |    RFC 9457 Problem Details   |  - services/tickets.py (RBAC) |
|  - TicketList & Detail    |                               |  - services/sla.py (pure)     |
+---------------------------+                               +---------------+---------------+
                                                                            |
                                                              SQLAlchemy 2.0 + Alembic
                                                                            v
                                                            +-------------------------------+
                                                            |  SQLite / Relational DB       |
                                                            |  - users                      |
                                                            |  - tickets (sla_hours,        |
                                                            |             sla_due_at,       |
                                                            |             resolved_at)      |
                                                            |  - comments                   |
                                                            +-------------------------------+
```

## 2. Authentication & Authorization (`where is auth handled?`)
- **Password Hashing & JWT Issuance**: `backend/app/security.py` implements `hash_password()` / `verify_password()` using `bcrypt` and `create_access_token()` / `decode_access_token()` using `PyJWT` (`HS256`, secret loaded via `JWT_SECRET_KEY` in `backend/app/config.py`).
- **Auth Endpoints**: `backend/app/routers/auth.py` exposes `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, and `GET /api/v1/auth/me`.
- **Route Protection**: Protected routes inject `current_user: User = Depends(get_current_user)` from `backend/app/security.py`, returning `401 Unauthorized` (Problem Details) on missing/invalid tokens.
- **Role-Based Access Control (RBAC)**: Enforced in `backend/app/services/tickets.py`:
  - `employee`: Can list, read, comment on, and inspect SLA summary ONLY for tickets where `created_by_id == current_user.id`. Accessing another user's ticket returns `403 Forbidden`.
  - `agent`: Can list, read, comment on, transition status (`open -> in_progress -> resolved -> closed`), and inspect organization-wide SLA summary counts across all tickets.

## 3. Data Model & Migrations
- Defined in `backend/app/models.py` using SQLAlchemy 2.0 `Mapped` types:
  - `users`: `id`, `email` (unique), `full_name`, `role` (`employee` | `agent`), `hashed_password`, `created_at`
  - `tickets`: `id`, `title`, `description`, `category`, `priority` (`critical` | `high` | `medium` | `low`), `status`, `created_by_id`, `assigned_to_id`, `sla_hours`, `sla_due_at`, `resolved_at`, `created_at`, `updated_at`
  - `comments`: `id`, `ticket_id`, `author_id`, `body`, `created_at`
- Managed via Alembic (`backend/alembic/versions/001_initial_schema.py` and `002_add_sla_tracking.py`).

## 4. SLA Calculation Pipeline
- Pure domain logic resides in `backend/app/services/sla.py`:
  - `calculate_sla_due_at(created_at, priority)` computes weekday hours (`critical=4`, `high=24`, `medium=72`, `low=120`) while pausing the SLA clock on Saturday and Sunday (UTC).
  - `evaluate_ticket_sla(status, created_at, sla_hours, sla_due_at, resolved_at, now)` derives `is_overdue`, `sla_status` (`on_track`, `at_risk`, `overdue`, `met`, `missed`), and `remaining_minutes` dynamically at read time.
- Status transitions to `resolved` or `closed` set `resolved_at` in `backend/app/services/tickets.py`, freezing SLA evaluation against resolution time.

## 5. Error Handling & Observability
- `backend/app/exceptions.py` + `backend/app/main.py` register global FastAPI exception handlers returning `application/problem+json` (RFC 9457) for domain errors, HTTP errors, and `422` validation errors, with structured request latency logging (`X-Request-ID`) and zero stack trace leakage.

## 6. Frontend Structure
- `frontend/src/api/client.ts`: Typed fetch wrapper attaching JWT `Authorization: Bearer <token>` headers and parsing Problem Details error messages.
- `frontend/src/components/SlaDashboard.tsx`: Top-level SLA metrics cards (`Active`, `Overdue`, `At Risk`, `On Track`, `Compliance %`) plus clickable quick filtering.
- `frontend/src/components/TicketList.tsx` & `TicketDetail.tsx`: Status/priority/overdue filters, `SlaBadge` indicators, countdown/overdue text, role-gated status transitions, and comments.
