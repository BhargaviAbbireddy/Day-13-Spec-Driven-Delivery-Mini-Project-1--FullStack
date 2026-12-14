# SupportPulse — Employee Support Ticket & SLA Tracking (Day 13 Mini-Project 1)

Full-stack FastAPI + SQLAlchemy 2.0 + Alembic + React/TypeScript application implementing **Spec-Driven Delivery (`001-sla-tracking`)** and **Repository Context Engineering**.

- **Repository**: https://github.com/BhargaviAbbireddy/Day-13-Spec-Driven-Delivery-Mini-Project-1--FullStack

## Quick Start (Local Development)

```bash
git clone https://github.com/BhargaviAbbireddy/Day-13-Spec-Driven-Delivery-Mini-Project-1--FullStack.git
cd Day-13-Spec-Driven-Delivery-Mini-Project-1--FullStack
```

### 1. Backend Setup (FastAPI + SQLite + Alembic)
```bash
cd backend
uv sync --extra dev          # or: pip install -e ".[dev]"
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup (React + TypeScript + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173`.

### 3. Synthetic Demo Credentials (No Real PII)
- **Support Agent** (`agent@example.com` / `Agent123!`): Sees all tickets, SLA summary across the org, and status transitions.
- **Employee 1** (`employee@example.com` / `Employee123!`): Sees and tracks only own submitted tickets.
- **Employee 2** (`employee2@example.com` / `Employee123!`): Used to verify RBAC isolation (`403` on cross-user ticket access).

## Verification Commands
```bash
# Backend unit + integration tests with coverage
cd backend
pytest -v --cov=app --cov-report=term-missing

# Frontend TypeScript check + production bundle
cd frontend
npm run build

# Playwright E2E test (with backend & frontend running)
cd e2e
npm install
npx playwright test
```

## Spec Kit & Context Engineering Artifacts
- `.specify/memory/constitution.md` — Project principles & security guardrails
- `.specify/specs/001-sla-tracking/{spec.md, plan.md, tasks.md, review-notes.md}` — Spec-first pipeline
- `AGENTS.md` — Concise (< 60 lines) repository onboarding guide
- `.cursor/rules/*.mdc` — Scoped Always, Auto-Attached (`backend/**/*.py`, `frontend/**/*.tsx`), and Agent-Requested rules
- `docs/architecture.md`, `docs/CONTEXT_EXPERIMENTS.md`, `docs/PR_DESCRIPTION.md`, `docs/QA_WALKTHROUGH.md`
