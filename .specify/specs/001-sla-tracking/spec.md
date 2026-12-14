# Feature Specification: SLA Tracking (001-sla-tracking)

- **Feature ID**: `001-sla-tracking`
- **Status**: Approved for Planning
- **Module**: `FS05 – Spec-Driven Delivery & Mini-Project 1 (Day 13)`
- **Author**: Full-Stack Engineering Cohort (Spec-First Delivery)

## 1. Problem Statement
Employees submit support tickets across four priority levels (`critical`, `high`, `medium`, `low`), and support agents work them through `open -> in_progress -> resolved -> closed`. Currently, tickets record only `created_at` and `priority`, with no Service Level Agreement (SLA) deadline, no overdue visibility, and no summary dashboard counts. High-priority incidents risk silently breaching target response/resolution times.

## 2. Scope & Out of Scope
### In Scope
- Deterministic SLA due date (`sla_due_at`) and target duration (`sla_hours`) computed at ticket creation based on priority.
- Weekend-aware SLA clock calculation (Saturday and Sunday are excluded from elapsed SLA hours).
- Real-time overdue evaluation (`is_overdue`) and granular SLA state (`on_track`, `at_risk`, `overdue`, `met`, `missed`).
- Role-scoped SLA dashboard counts (`GET /api/v1/tickets/sla-summary`) and ticket list filtering (`?overdue=true|false`).
- React SLA Dashboard summary cards, ticket table/list SLA badges, live SLA target preview on ticket creation, and SLA metadata panel in ticket detail view.
- Unit tests (including weekend rollover), API integration tests (including RBAC), and Playwright E2E test.

### Out of Scope
- Email/Slack notifications or background cron escalations (scheduled for future notification service).
- Custom per-holiday calendars beyond standard Saturday/Sunday weekends.
- Recomputing historical SLA due dates automatically when priority is edited post-creation (priority is immutable after creation in v1, or if changed by agent, recalculates from `created_at`).

## 3. Actors & Permissions (RBAC)
- **Employee (`employee`)**:
  - Can create tickets and see calculated `sla_due_at`, `is_overdue`, and `sla_status` on their own tickets.
  - SLA dashboard summary counts reflect **only their own tickets**.
- **Support Agent (`agent`)**:
  - Can view all tickets, transition ticket statuses (`open -> in_progress -> resolved -> closed`), filter by `overdue=true`, and view SLA dashboard summary counts across **all organization tickets**.

## 4. Functional Requirements & SLA Business Rules
### FR-1: Priority-to-SLA Target Policy
At ticket creation (`created_at` in UTC), the system MUST assign `sla_hours` and compute `sla_due_at` using the following weekday (Monday–Friday) SLA clock:
- `critical`: **4 weekday hours**
- `high`: **24 weekday hours** (1 weekday)
- `medium`: **72 weekday hours** (3 weekdays)
- `low`: **120 weekday hours** (5 weekdays)

### FR-2: Weekend Exclusion Rules (Business-Day Clock)
- Saturday (`weekday() == 5`) and Sunday (`weekday() == 6`) pause the SLA clock (0 SLA hours accrue).
- If a ticket is created on a Friday evening (e.g., `2026-12-11 22:00 UTC`) with `critical` priority (4h), 2 hours accrue on Friday (`22:00 -> 24:00`), Saturday and Sunday are skipped, and the remaining 2 hours accrue Monday `00:00 -> 02:00 UTC`, producing `sla_due_at = 2026-12-14 02:00 UTC`.
- If a ticket is created on Saturday or Sunday, the SLA clock starts at the next Monday `00:00:00 UTC`.

### FR-3: Overdue Flag & SLA Status Derivation
Given evaluation timestamp `now` (UTC):
- For active tickets (`status` in `open`, `in_progress`):
  - `is_overdue = now > sla_due_at`
  - `sla_status = "overdue"` if `is_overdue` is `True`
  - `sla_status = "at_risk"` if `not is_overdue` AND remaining time `<= 25%` of `sla_hours` (or `<= 2 hours` for critical/short SLAs)
  - `sla_status = "on_track"` otherwise
- For completed tickets (`status` in `resolved`, `closed`):
  - `is_overdue = False` (no longer actively breaching the queue)
  - Compare `resolved_at` (or `updated_at` fallback) against `sla_due_at`:
    - `sla_status = "met"` if `resolved_at <= sla_due_at`
    - `sla_status = "missed"` if `resolved_at > sla_due_at`

### FR-4: Resolution Timestamp Tracking
- Transitioning a ticket to `resolved` or `closed` MUST persist `resolved_at` (if not already set).

### FR-5: Filtering & SLA Summary Endpoint
- `GET /api/v1/tickets` MUST accept optional query parameter `overdue: bool` (alongside `status`, `priority`, `page`, `page_size`).
  - `overdue=true` returns only active tickets where `now > sla_due_at`.
  - `overdue=false` returns tickets where `is_overdue` is `False`.
- `GET /api/v1/tickets/sla-summary` MUST return:
  - `total_tickets`, `active_tickets`, `overdue_count`, `at_risk_count`, `on_track_count`, `met_count`, `missed_count`, `compliance_rate_pct`
  - `by_priority`: breakdown (`critical`, `high`, `medium`, `low`) with `total`, `active`, `overdue` counts.
  - All counts MUST respect RBAC (`employee` = own tickets, `agent` = all tickets).

### FR-6: Frontend Dashboard & UI Integration
- Render an **SLA Summary Dashboard** showing Total Active, Overdue (clickable quick-filter), At Risk, On Track, and SLA Compliance %.
- Show SLA due timestamp and accessible `SlaBadge` (`OVERDUE`, `AT RISK`, `ON TRACK`, `MET SLA`, `MISSED SLA`) on every ticket row and detail page.
- Show an SLA target hint on the Create Ticket form matching the selected priority (`4h`, `24h`, `72h`, `120h` excluding weekends).
- Include accessible labels, keyboard navigation, loading/empty/error states.

## 5. User Stories & Given/When/Then Acceptance Criteria

### US-1: Automatic SLA Due Date Calculation on Ticket Creation
- **AC-1.1**: **Given** an authenticated employee submits a ticket with priority `critical` on a weekday at `10:00 UTC`, **When** `POST /api/v1/tickets` succeeds (`201 Created`), **Then** the response includes `sla_hours = 4`, `sla_due_at = 14:00 UTC` same day, `is_overdue = false`, and `sla_status = "on_track"`.
- **AC-1.2**: **Given** a ticket is created on Friday `22:00 UTC` with priority `critical`, **When** SLA due date is calculated, **Then** weekend hours (Sat/Sun) are skipped and `sla_due_at` equals Monday `02:00 UTC`.

### US-2: Overdue Flag & Filtering
- **AC-2.1**: **Given** an `open` or `in_progress` ticket whose `sla_due_at` is in the past, **When** `GET /api/v1/tickets` is called, **Then** `is_overdue` is `true` and `sla_status` is `"overdue"`.
- **AC-2.2**: **Given** multiple tickets with mixed SLA states, **When** `GET /api/v1/tickets?overdue=true` is requested, **Then** only active overdue tickets are returned.
- **AC-2.3**: **Given** an overdue ticket is transitioned to `resolved`, **When** fetched again, **Then** `is_overdue` becomes `false`, `resolved_at` is set, and `sla_status` is `"missed"`.

### US-3: Role-Scoped SLA Dashboard Counts
- **AC-3.1**: **Given** an authenticated `agent`, **When** viewing the dashboard (`GET /api/v1/tickets/sla-summary`), **Then** counts aggregate all tickets across the system.
- **AC-3.2**: **Given** an authenticated `employee`, **When** viewing the dashboard, **Then** counts aggregate only tickets created by that employee (never leaking other users' ticket counts).

### US-4: Interactive Frontend SLA Workflow
- **AC-4.1**: **Given** a logged-in user on the dashboard, **When** clicking the **Overdue** summary card or toggling **Overdue Only**, **Then** the ticket list filters immediately to overdue tickets.

## 6. Non-Functional Requirements (NFRs)
- **NFR-1 Performance**: `GET /api/v1/tickets/sla-summary` p95 response time `< 150 ms` for up to 1,000 tickets.
- **NFR-2 Security**: All ticket and SLA endpoints require valid JWT (`401` if unauthenticated, `403` on cross-tenant employee access). Zero hardcoded production secrets.
- **NFR-3 Accessibility**: Dashboard cards, filter controls, badges, and forms use semantic elements, `aria-label`/associated `<label>`, and WCAG AA contrast.
- **NFR-4 Testability**: Unit test suite achieves `>= 85%` coverage on `app/services/sla.py`; Playwright E2E test passes deterministically across consecutive runs.
