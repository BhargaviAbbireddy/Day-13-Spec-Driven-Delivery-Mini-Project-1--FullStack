# Project Constitution: Employee Support Ticket System

## 1. Core Delivery Philosophy (Spec-First)
- **Spec Before Code**: Every non-trivial feature MUST follow the Spec Kit pipeline:
  `Constitution -> Specify -> Plan -> Tasks -> Implement -> Verify`.
- **Traceability**: Every implementation task (`T-xxx`) MUST map to at least one functional requirement (`FR-x`) or acceptance criterion (`AC-x`) in `spec.md`.
- **Human Accountability**: AI tools assist drafting and implementation, but the human author is accountable for every line merged, every test assertion, and every security boundary.

## 2. Technology Stack & Architecture Standards
- **Backend**: Python 3.12+, FastAPI, SQLAlchemy 2.0 (`Mapped`/`mapped_column`), Alembic migrations, Pydantic v2, SQLite (local/test) or PostgreSQL (prod).
- **Frontend**: React 18/19 + TypeScript + Vite, semantic HTML, WCAG-compliant accessible UI (labels, keyboard focus, contrast).
- **Testing**: `pytest` + `httpx` (unit + integration, >= 80% backend coverage), Playwright E2E for critical user journeys.
- **Error Format**: Machine-readable RFC 9457 / RFC 7807 Problem Details JSON (`type`, `title`, `status`, `detail`) with zero leaked stack traces.

## 3. Security & Privacy Guardrails
- **Authentication & Authorization**:
  - Passwords hashed with adaptive slow hashing (`bcrypt`), never plaintext or fast digests (MD5/SHA256).
  - Signed JWT bearer tokens; signing secret read from environment variable (`JWT_SECRET_KEY`), never hardcoded production secrets.
  - Strict RBAC enforced in backend dependencies/services (`employee`: own tickets only; `agent`: all tickets and status transitions).
- **Data Hygiene**: Only synthetic demo data in seeds and tests; no real PII or credentials in repo or prompts.
- **Input Validation**: Validate all request payloads on both client (UX) and server (integrity). Never interpolate raw user input into SQL.

## 4. Context & Review Discipline
- Keep `AGENTS.md` concise (< 60 lines) with exact build/test commands and architecture boundaries.
- Scope `.cursor/rules/*.mdc` by directory/glob so AI agents load only relevant rules.
- Every PR includes a human verification summary detailing AI vs. human contributions and exact test commands run.
