# Repository Context Engineering Evidence (Day 13)

## 1. `AGENTS.md` Verification (< 60 Lines)
`AGENTS.md` was generated for the repository and trimmed down to **30 lines** (well under the 60-line guideline), covering stack, architecture map, exact run/test commands, and key guardrails.

### Before vs. After Experiment: *"Where is auth handled?"*
- **Before `AGENTS.md` (Cold Discovery)**:
  An AI agent has to scan multiple files (`backend/app/main.py`, `routers/`, `models.py`, `frontend/src/App.tsx`, `LoginForm.tsx`) before locating token signing and RBAC checks, risking stale assumptions (e.g., guessing session cookies or FastAPI-Users).
- **After `AGENTS.md` (Guided Onboarding)**:
  The agent reads `AGENTS.md` first and immediately locates:
  1. `backend/app/security.py` — `bcrypt` password hashing, `PyJWT` (`HS256`) token creation/verification, and `get_current_user` / `require_agent` FastAPI dependencies.
  2. `backend/app/routers/auth.py` — `/api/v1/auth/register`, `/login`, `/me`.
  3. `backend/app/services/tickets.py` — RBAC boundary (`employee` sees own tickets; `agent` sees all tickets & transitions status).

---

## 2. Scoped `.cursor/rules/*.mdc` Verification
| Rule File | Rule Type | Scope / Trigger | Purpose |
|---|---|---|---|
| `.cursor/rules/00-project-conventions.mdc` | **Always** (`alwaysApply: true`) | Every prompt in repo | Spec-first traceability, no hardcoded secrets, RFC 9457 Problem Details, verification gate |
| `.cursor/rules/10-backend-fastapi.mdc` | **Auto Attached** (`globs: backend/**/*.py`) | Attached automatically when editing/reading Python backend files | Thin routers, pure services, SQLAlchemy 2.0 `Mapped`, Alembic migrations, route ordering before `/{ticket_id}` |
| `.cursor/rules/20-frontend-react.mdc` | **Auto Attached** (`globs: frontend/**/*.tsx, *.ts`) | Attached automatically when editing/reading React TypeScript files | Typed `api/client.ts`, env base URL, WCAG `<label>`/contrast/focus, loading/empty/error states |
| `.cursor/rules/30-sla-domain.mdc` | **Agent Requested** (`alwaysApply: false`, descriptive metadata) | Agent pulls in on demand when working on SLA logic/tests | Exact priority targets (`4h`/`24h`/`72h`/`120h`), Sat/Sun pause, `at_risk`/`overdue`/`met`/`missed` rules |

*(Note: Cursor's 4th rule type, **Manual**, is invoked explicitly via `@rule-name` in chat when running one-off checklists such as release/security audits.)*

### Rule Attachment Confirmation Check
- **Editing `backend/app/services/sla.py`**: Loads `00-project-conventions.mdc` (Always) + `10-backend-fastapi.mdc` (Auto Attached via `backend/**/*.py`) + `30-sla-domain.mdc` (Agent Requested). Does **not** load `20-frontend-react.mdc`, preventing React context clutter.
- **Editing `frontend/src/components/SlaDashboard.tsx`**: Loads `00-project-conventions.mdc` (Always) + `20-frontend-react.mdc` (Auto Attached). Does **not** load backend SQLAlchemy/Alembic rules.

---

## 3. Three Architecture Questions Answered Using `docs/architecture.md`
1. **Q1: How does the system prevent an employee from seeing another employee's SLA metrics or tickets?**  
   **A**: Every protected endpoint injects `current_user = Depends(get_current_user)` from `backend/app/security.py`. In `backend/app/services/tickets.py`, both `list_tickets()`, `_get_accessible_ticket()`, and `get_sla_summary()` apply `Ticket.created_by_id == current_user.id` whenever `current_user.role != "agent"`. Direct access to another user's ticket ID raises `AppProblemError(403, "Forbidden")`.
2. **Q2: How are SLA deadlines kept decoupled from HTTP/database code and how are weekends handled?**  
   **A**: Pure SLA calculations live in `backend/app/services/sla.py` (`calculate_sla_due_at` and `evaluate_ticket_sla`) with zero SQLAlchemy or FastAPI imports. When iterating target hours (`critical=4h`, `high=24h`, `medium=72h`, `low=120h`), Saturday (`weekday() == 5`) and Sunday (`weekday() == 6`) are skipped by jumping to Monday `00:00:00 UTC`.
3. **Q3: Why is `/api/v1/tickets/sla-summary` safe from route collision in FastAPI, and how are validation errors formatted?**  
   **A**: In `backend/app/routers/tickets.py`, `@router.get("/sla-summary")` is declared **before** `@router.get("/{ticket_id}")` so FastAPI matches the literal path before integer path parsing. All errors (401, 403, 404, 422, 500) are normalized in `backend/app/exceptions.py` and `backend/app/main.py` into RFC 9457 `application/problem+json` payloads without stack traces.
