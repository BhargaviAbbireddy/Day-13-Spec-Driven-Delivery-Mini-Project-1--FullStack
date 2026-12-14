# AGENTS.md

Employee Support Ticket & SLA Tracking App (FastAPI + React/TS).

## Architecture Map
- `backend/app/main.py` — FastAPI app, CORS, RFC 9457 error handlers
- `backend/app/security.py` — JWT auth (`get_current_user`) & password hashing (`bcrypt`)
- `backend/app/models.py` — SQLAlchemy 2.0 ORM (`User`, `Ticket`, `Comment`)
- `backend/app/services/sla.py` — Pure weekend-aware SLA due date & overdue logic
- `backend/app/services/tickets.py` — Ticket CRUD, RBAC (`employee`=own, `agent`=all), SLA summary
- `backend/app/routers/` — `auth.py`, `tickets.py`, `health.py`
- `backend/alembic/versions/` — Versioned DB schema migrations (`001`, `002`)
- `frontend/src/` — React + Vite TS UI (`api/client.ts`, `components/`, `types/`)
- `.specify/` — Spec Kit (`constitution.md`, `001-sla-tracking/{spec,plan,tasks}.md`)

## Commands
- **Backend migrate & seed**: `cd backend && alembic upgrade head && python -m app.seed`
- **Backend run**: `cd backend && uvicorn app.main:app --reload --port 8000`
- **Backend tests**: `cd backend && pytest -v --cov=app`
- **Frontend run**: `cd frontend && npm run dev`
- **Frontend build/check**: `cd frontend && npm run build`
- **E2E tests**: `cd e2e && npx playwright test`

## Conventions & Guardrails
- Follow `.specify/` spec-first workflow and scoped `.cursor/rules/*.mdc` rules.
- Never hardcode production secrets; read `JWT_SECRET_KEY` from environment.
- Register `/tickets/sla-summary` BEFORE `/tickets/{ticket_id}` in `routers/tickets.py`.
- Enforce RBAC in backend services; never trust client-supplied user IDs or roles.
- Keep `AGENTS.md` concise (< 60 lines). Do not edit `alembic/versions/001_*` retroactively.
