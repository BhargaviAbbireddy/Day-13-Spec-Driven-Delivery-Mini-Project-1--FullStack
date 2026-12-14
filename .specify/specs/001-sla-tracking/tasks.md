# Implementation Tasks: SLA Tracking (001-sla-tracking)

All tasks trace explicitly to `.specify/specs/001-sla-tracking/spec.md` and `.specify/specs/001-sla-tracking/plan.md`.

| Task ID | Title | Traces To | Acceptance Check | Status |
|---|---|---|---|---|
| `T001` | Add SLA columns (`sla_hours`, `sla_due_at`, `resolved_at`) to `Ticket` model & create Alembic migration `002_add_sla_tracking` with backfill | `FR-1`, `FR-4` | Migration applies cleanly on fresh & existing DB; `alembic upgrade head` succeeds; columns non-null for `sla_hours`/`sla_due_at` | Done |
| `T002` | Implement pure weekend-aware SLA service (`calculate_sla_due_at`, `evaluate_ticket_sla`) in `backend/app/services/sla.py` | `FR-1`, `FR-2`, `FR-3`, `AC-1.1`, `AC-1.2` | Pure functions handle all 4 priorities, weekend skipping, `at_risk` window, and `met`/`missed` states | Done |
| `T003` | Write comprehensive unit tests in `backend/tests/test_sla_service.py` (incl. Friday-evening & weekend rollovers) | `FR-1`, `FR-2`, `FR-3`, `NFR-4` | All unit tests pass (`pytest tests/test_sla_service.py`) with >= 90% coverage on `sla.py` | Done |
| `T004` | Integrate SLA calculation, `resolved_at` tracking, and `SlaEvaluation` serialization into `schemas.py` & `services/tickets.py` | `FR-1`, `FR-3`, `FR-4`, `AC-2.1`, `AC-2.3` | `POST /api/v1/tickets` returns `sla_hours`, `sla_due_at`, `is_overdue`, `sla_status` | Done |
| `T005` | Implement `GET /api/v1/tickets?overdue=true|false` filter and `GET /api/v1/tickets/sla-summary` endpoint with RBAC scoping | `FR-5`, `AC-2.2`, `AC-3.1`, `AC-3.2` | Employee sees own summary counts; Agent sees system-wide counts; route placed before `/{ticket_id}` | Done |
| `T006` | Update `backend/app/seed.py` with synthetic demo tickets across `on_track`, `at_risk`, `overdue`, `met`, and `missed` states | `US-2`, `US-3`, `FR-6` | Running seed produces realistic visible SLA counts and overdue tickets | Done |
| `T007` | Write API integration tests in `backend/tests/test_api_tickets_sla.py` covering RBAC, overdue filter, summary counts, transitions, and 422 Problem Details | `AC-1.1`..`AC-3.2`, `NFR-2` | `pytest` passes all API integration tests without real secrets or network calls | Done |
| `T008` | Update frontend types & API client (`types/ticket.ts`, `api/client.ts`) for SLA fields and summary endpoint | `FR-5`, `FR-6` | TypeScript compiles cleanly (`tsc --noEmit`) | Done |
| `T009` | Build `SlaDashboard.tsx` and `SlaBadge.tsx` components with accessible markup and clickable overdue filter | `FR-6`, `AC-4.1`, `NFR-3` | Dashboard displays Total Active, Overdue, At Risk, On Track, Compliance %, and priority breakdown | Done |
| `T010` | Update `TicketFilters.tsx`, `CreateTicketForm.tsx`, `TicketList.tsx`, and `TicketDetail.tsx` with SLA preview, overdue toggle, and detail card | `FR-6`, `AC-4.1`, `NFR-3` | Users see live SLA hint before creating, due dates in list, and SLA outcome in detail view | Done |
| `T011` | Write and run Playwright E2E test (`e2e/tests/sla_tracking.spec.ts`) covering login, dashboard, ticket creation, overdue filter, and comments | `AC-4.1`, `NFR-4` | Playwright E2E passes cleanly across consecutive runs | Done |
| `T012` | Perform security/code quality check and document PR description + AI-usage & verification evidence | `Constitution §3-4`, `Row 125` | `PR_DESCRIPTION.md`, `QA_WALKTHROUGH.md`, and `CONTEXT_EXPERIMENTS.md` completed and verified | Done |
