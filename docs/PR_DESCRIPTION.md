# Pull Request: feat(sla): End-to-End Weekend-Aware SLA Tracking (Spec-First)

## Summary
Implements **SLA Tracking (`001-sla-tracking`)** end-to-end across database migrations, pure SLA domain logic, FastAPI endpoints, React SLA Dashboard UI, and automated unit/integration/E2E tests following the Spec Kit pipeline (`constitution -> specify -> plan -> tasks -> implement`).

## Spec Traceability
- Constitution: `.specify/memory/constitution.md`
- Feature Spec: `.specify/specs/001-sla-tracking/spec.md`
- Technical Plan: `.specify/specs/001-sla-tracking/plan.md`
- Traceable Tasks (`T001`–`T012`): `.specify/specs/001-sla-tracking/tasks.md`
- Peer Review Checklist: `.specify/specs/001-sla-tracking/review-notes.md`

## Key Changes
1. **Database & Migrations (`backend/alembic/versions/002_add_sla_tracking.py`, `backend/app/models.py`)**:
   - Added `sla_hours`, `sla_due_at` (indexed), and `resolved_at` columns to `tickets` with migration backfill.
2. **Pure SLA Service (`backend/app/services/sla.py`)**:
   - Implemented weekday SLA policy (`critical=4h`, `high=24h`, `medium=72h`, `low=120h`) with Saturday/Sunday clock pause in UTC.
   - Implemented `evaluate_ticket_sla()` returning `is_overdue`, `sla_status` (`on_track`, `at_risk`, `overdue`, `met`, `missed`), and `remaining_minutes`.
3. **API & RBAC (`backend/app/routers/tickets.py`, `backend/app/services/tickets.py`)**:
   - Added `?overdue=true|false` filter to `GET /api/v1/tickets`.
   - Added `GET /api/v1/tickets/sla-summary` (registered before `/{ticket_id}`) with strict RBAC scoping (`employee`=own, `agent`=all).
   - Recorded `resolved_at` on `resolved`/`closed` status transitions.
4. **Frontend SLA Dashboard (`frontend/src/components/`)**:
   - Built `SlaDashboard.tsx` (Active, clickable Overdue, At Risk, On Track, Compliance %, priority breakdown) and accessible `SlaBadge.tsx`.
   - Updated `TicketFilters.tsx`, `CreateTicketForm.tsx` (live SLA target preview), `TicketList.tsx`, and `TicketDetail.tsx`.
5. **Tests**:
   - Unit tests (`backend/tests/test_sla_service.py`) covering priorities, Friday-evening rollover, weekend creation, `at_risk`, and `resolved` outcomes.
   - API integration tests (`backend/tests/test_api_tickets_sla.py`) covering auth/RBAC, overdue filters, summary counts, transitions, and 422 Problem Details.
   - Playwright E2E test (`e2e/tests/sla_tracking.spec.ts`).

---

## AI-Usage & Human Verification Note
- **What AI Assisted With**: Scaffolding FastAPI schemas, SQLAlchemy 2.0 models, React components, CSS styling, and initial test templates from the approved `.specify/specs/001-sla-tracking/` artifacts.
- **What the Human Verified & Adjusted**:
  1. Enforced UTC normalization (`ensure_utc`) in `sla.py` after checking SQLite naive-datetime behavior.
  2. Verified FastAPI route ordering (`/sla-summary` before `/{ticket_id}`) during plan peer review.
  3. Reviewed RBAC enforcement (`employee` vs `agent` in `get_sla_summary` and `update_ticket_status`) and verified negative `401`/`403` tests fail/pass properly.
  4. Confirmed zero hardcoded production secrets, synthetic-only seed data, and accessible form labels (`<label htmlFor>`) across all components.
  5. Ran `pytest -v --cov=app`, `npm run build`, and Playwright E2E verification end-to-end.
