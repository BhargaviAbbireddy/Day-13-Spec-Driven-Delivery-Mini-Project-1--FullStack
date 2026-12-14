# Implementation Plan: SLA Tracking (001-sla-tracking)

- **Spec Reference**: `.specify/specs/001-sla-tracking/spec.md`
- **Constitution Reference**: `.specify/memory/constitution.md`

## 1. Architecture Overview
We will extend the existing FastAPI + SQLAlchemy 2.0 + React/Vite ticket application cleanly across four layers without breaking existing auth, RBAC, or RFC 9457 Problem Details error contracts:

1. **Database & Migration Layer (`backend/alembic/versions/002_add_sla_tracking.py`, `backend/app/models.py`)**:
   - Add `sla_hours: Mapped[int]`, `sla_due_at: Mapped[datetime]`, and `resolved_at: Mapped[datetime | None]` columns to the `tickets` table.
   - Index `sla_due_at` for efficient summary and overdue queries.
   - Backfill existing tickets in migration `002` using deterministic priority rules so no rows have null `sla_due_at`.

2. **Pure Domain Service (`backend/app/services/sla.py`)**:
   - Define `SLA_POLICY_HOURS = {"critical": 4, "high": 24, "medium": 72, "low": 120}`.
   - Implement `calculate_sla_due_at(created_at: datetime, priority: str) -> tuple[int, datetime]` using hour-stepped or span-based weekday arithmetic skipping Saturday (`5`) and Sunday (`6`), normalized to UTC.
   - Implement `evaluate_ticket_sla(status, created_at, sla_hours, sla_due_at, resolved_at, now=None) -> SlaEvaluation` returning `is_overdue`, `sla_status`, `remaining_minutes`.
   - Keep this module 100% pure Python (no DB or HTTP coupling) for fast, deterministic unit testing.

3. **Application Service & API Layer (`backend/app/services/tickets.py`, `backend/app/schemas.py`, `backend/app/routers/tickets.py`)**:
   - Compute `sla_hours` and `sla_due_at` on ticket creation in `tickets.py`.
   - Set `resolved_at` when status transitions to `resolved` or `closed`.
   - Enrich `TicketResponse` with computed fields: `sla_hours`, `sla_due_at`, `resolved_at`, `is_overdue`, `sla_status`, `remaining_minutes`.
   - Add `overdue: bool | None = Query(default=None)` filter to `GET /api/v1/tickets`.
   - Add `GET /api/v1/tickets/sla-summary` returning `SlaSummaryResponse` scoped by current user's RBAC (`employee` = own, `agent` = all).
   - Update `backend/app/seed.py` with synthetic demo tickets including deliberately backdated `open`/`in_progress` overdue tickets, `at_risk` tickets, `on_track` tickets, and `resolved` (`met` and `missed`) tickets so UI & tests showcase all states immediately.

4. **Frontend UI Layer (`frontend/src/`)**:
   - Update `types/ticket.ts` and `api/client.ts` with SLA fields and `fetchSlaSummary()`.
   - Create `components/SlaDashboard.tsx` displaying Total Active, Overdue (clickable filter), At Risk, On Track, SLA Compliance %, and Priority Breakdown pills.
   - Create `components/SlaBadge.tsx` rendering accessible status pills with clear iconography/labels.
   - Update `TicketFilters.tsx` with an `Overdue Only` toggle button/checkbox.
   - Update `CreateTicketForm.tsx` with a live SLA policy preview based on selected priority.
   - Update `TicketList.tsx` and `TicketDetail.tsx` to display SLA due date, relative countdown/overdue time, and resolution SLA outcome.

## 2. Verification & Testing Strategy
- **Unit Tests (`backend/tests/test_sla_service.py`)**: Test all 4 priorities, weekday boundary, Friday evening -> Monday rollover, Saturday/Sunday creation, exact deadline equality (`now == sla_due_at` is not overdue; `+1s` is overdue), `at_risk` window, and `resolved`/`closed` SLA `met` vs `missed`.
- **Integration Tests (`backend/tests/test_api_tickets_sla.py`)**: Test `POST /tickets` SLA fields, `GET /tickets?overdue=true|false`, `GET /tickets/sla-summary` RBAC isolation (employee vs agent), status transition setting `resolved_at` and clearing `is_overdue`, and invalid priority returning `422` Problem Details.
- **E2E Test (`e2e/tests/sla_tracking.spec.ts`)**: End-to-end Playwright test starting from login, checking dashboard SLA cards, creating a `critical` ticket, filtering by Overdue, opening a ticket, and posting a comment.

## 3. Risks & Mitigations
- **Timezone ambiguity**: Naive vs aware datetimes in SQLite vs Python. *Mitigation*: Always store and normalize UTC (`timezone.utc`) inside `sla.py` and DB helpers.
- **Route ordering in FastAPI**: `/api/v1/tickets/sla-summary` could collide with `/api/v1/tickets/{ticket_id}` if declared afterward. *Mitigation*: Register `/sla-summary` route BEFORE `/{ticket_id}` in `routers/tickets.py`.
