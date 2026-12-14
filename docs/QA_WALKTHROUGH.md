# Mini-Project 1 Demo & Technical Q&A Guide (Day 13)

## 3–5 Minute Demo Walkthrough Script
1. **Spec & Context Engineering (45 sec)**:
   - Open `.specify/specs/001-sla-tracking/spec.md`, `plan.md`, `tasks.md` and show task-to-requirement traceability (`T001`–`T012`).
   - Show `AGENTS.md` (< 60 lines), `.cursor/rules/*.mdc` (Always + backend/frontend Auto Attached + SLA Agent Requested), and `docs/architecture.md`.
2. **Database, Seed & Backend Tests (60 sec)**:
   - Show `backend/alembic/versions/002_add_sla_tracking.py` and `backend/app/services/sla.py`.
   - Run `pytest -v --cov=app` showing unit tests (including Friday-evening weekend rollover) and API integration tests passing green.
3. **Live Full-Stack UI Demo (90 sec)**:
   - Sign in as **Demo Support Agent** (`agent@example.com`): show SLA Dashboard summary cards (`Overdue Now`, `At Risk`, `On Track`, `Compliance %`, Priority breakdown).
   - Click **Overdue Now** card to filter overdue tickets immediately.
   - Create a new `Critical` ticket -> watch live `4 weekday hours` preview, verify new ticket's `sla_due_at`, and confirm Active Queue count increments.
   - Inspect an overdue ticket, post a comment, and transition its status to `Resolved` -> watch `is_overdue` clear and SLA status update to `MISSED SLA` / `MET SLA`.
   - Sign out and sign in as **Demo Employee (Alex)** (`employee@example.com`) -> confirm RBAC scopes dashboard counts and ticket list strictly to Alex's own tickets.

---

## Anticipated Reviewer Technical Q&A (Answer Without AI Help)
1. **Q: How does your SLA calculation handle a Critical ticket opened on Friday at 22:30 UTC?**  
   **A**: In `backend/app/services/sla.py`, `calculate_sla_due_at` iterates remaining SLA hours (`4h` for critical) against weekday segments. Only `1.5h` remain on Friday (`22:30` to `24:00`). When `cursor.weekday() >= 5` (Saturday or Sunday), the loop advances `cursor` directly to Monday `00:00:00 UTC` without subtracting SLA time, then consumes the remaining `2.5h` on Monday, returning `Monday 02:30:00 UTC`.
2. **Q: Where is authorization enforced so an employee cannot read another employee's ticket or resolve their own overdue ticket?**  
   **A**: In two places: router dependencies (`require_agent` on `PATCH /api/v1/tickets/{id}/status` in `backend/app/routers/tickets.py`) and service-layer RBAC (`_get_accessible_ticket`, `list_tickets`, and `get_sla_summary` in `backend/app/services/tickets.py`), which check `current_user.role != "agent"` and filter by `created_by_id == current_user.id` or raise `403 Forbidden`.
