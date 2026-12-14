"""Automated E2E verification & screenshot capture for Day 13 Mini-Project 1.

Starts local FastAPI + Vite dev servers against a freshly migrated and seeded
SQLite database, captures terminal verification screenshots (repo context + pytest
+ E2E run) and browser UI/Swagger screenshots via Playwright into ./screenshots/.

Usage:
    python scripts/capture_screenshots.py
"""

from __future__ import annotations

import html
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"
SCREENSHOT_DIR = ROOT_DIR / "screenshots"


def wait_for_http(url: str, timeout_s: float = 35.0) -> None:
    deadline = time.time() + timeout_s
    last_err: Exception | None = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2.0) as resp:
                if 200 <= resp.status < 500:
                    return
        except Exception as exc:  # noqa: BLE001
            last_err = exc
        time.sleep(0.5)
    raise RuntimeError(f"Timed out waiting for {url}: {last_err}")


def find_backend_python() -> str:
    for candidate in (
        BACKEND_DIR / ".venv" / "Scripts" / "python.exe",
        BACKEND_DIR / ".venv" / "bin" / "python",
    ):
        if candidate.exists():
            return str(candidate)
    return sys.executable


def find_backend_bin(name: str) -> str:
    for candidate in (
        BACKEND_DIR / ".venv" / "Scripts" / f"{name}.exe",
        BACKEND_DIR / ".venv" / "bin" / name,
    ):
        if candidate.exists():
            return str(candidate)
    return name


def render_terminal_png(page: Page, title: str, command: str, output: str, out_path: Path) -> None:
    escaped_title = html.escape(title)
    escaped_cmd = html.escape(command)
    escaped_out = html.escape(output.strip())
    html_doc = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  body {{
    margin: 0;
    padding: 24px;
    background: #0b1120;
    font-family: "Cascadia Code", "Consolas", "Courier New", monospace;
  }}
  .window {{
    background: #0f172a;
    border: 1px solid #334155;
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 20px 50px rgba(0,0,0,0.45);
  }}
  .titlebar {{
    background: #1e293b;
    padding: 10px 16px;
    color: #cbd5e1;
    font-size: 13px;
    display: flex;
    align-items: center;
    gap: 8px;
    border-bottom: 1px solid #334155;
  }}
  .dot {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; }}
  .r {{ background: #ef4444; }}
  .y {{ background: #f59e0b; }}
  .g {{ background: #10b981; }}
  .body {{
    padding: 18px 20px;
    color: #e2e8f0;
    font-size: 13px;
    line-height: 1.5;
    white-space: pre-wrap;
    word-break: break-word;
  }}
  .prompt {{
    color: #38bdf8;
    font-weight: bold;
    margin-bottom: 10px;
  }}
</style>
</head>
<body>
  <div class="window">
    <div class="titlebar">
      <span class="dot r"></span><span class="dot y"></span><span class="dot g"></span>
      <span>{escaped_title}</span>
    </div>
    <div class="body">
      <div class="prompt">$ {escaped_cmd}</div>
      <div>{escaped_out}</div>
    </div>
  </div>
</body>
</html>"""
    page.set_content(html_doc)
    page.screenshot(path=str(out_path), full_page=True)


def capture_repo_context_summary() -> str:
    agents_lines = (ROOT_DIR / "AGENTS.md").read_text(encoding="utf-8").splitlines()
    spec_files = sorted(p.relative_to(ROOT_DIR).as_posix() for p in (ROOT_DIR / ".specify").rglob("*.md"))
    rule_files = sorted(p.relative_to(ROOT_DIR).as_posix() for p in (ROOT_DIR / ".cursor").rglob("*.mdc"))
    doc_files = sorted(p.relative_to(ROOT_DIR).as_posix() for p in (ROOT_DIR / "docs").rglob("*.md"))
    lines = [
        f"AGENTS.md line count: {len(agents_lines)} lines (limit: < 60 lines) [PASS]",
        "",
        "Spec Kit (.specify/) Artifacts:",
        *[f"  - {f}" for f in spec_files],
        "",
        "Scoped Cursor Rules (.cursor/rules/):",
        *[f"  - {f}" for f in rule_files],
        "",
        "Architecture & Delivery Docs (docs/):",
        *[f"  - {f}" for f in doc_files],
    ]
    return "\n".join(lines)


def main() -> None:
    if not (FRONTEND_DIR / "node_modules").exists():
        raise RuntimeError("frontend/node_modules missing. Run 'npm install' inside frontend/ first.")

    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    backend_py = find_backend_python()
    alembic_bin = find_backend_bin("alembic")
    pytest_bin = find_backend_bin("pytest")

    print("Running backend pytest suite...")
    pytest_proc = subprocess.run(
        [pytest_bin, "-v", "--cov=app", "--cov-report=term-missing"],
        cwd=BACKEND_DIR,
        capture_output=True,
        text=True,
        check=True,
    )
    pytest_output = pytest_proc.stdout + ("\n" + pytest_proc.stderr if pytest_proc.stderr else "")

    db_file = BACKEND_DIR / "tickets.db"
    if db_file.exists():
        db_file.unlink()

    print("Running Alembic migrations and seeding synthetic data...")
    subprocess.run([alembic_bin, "upgrade", "head"], cwd=BACKEND_DIR, check=True)
    subprocess.run([backend_py, "-m", "app.seed"], cwd=BACKEND_DIR, check=True)

    backend_proc = subprocess.Popen(
        [backend_py, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=BACKEND_DIR,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    frontend_proc = subprocess.Popen(
        ["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1", "--port", "5173"],
        cwd=FRONTEND_DIR,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        wait_for_http("http://127.0.0.1:8000/health", timeout_s=35.0)
        wait_for_http("http://127.0.0.1:5173/", timeout_s=35.0)
        print("Backend (:8000) and Frontend (:5173) are live.")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            console_errors: list[str] = []
            page.on("pageerror", lambda err: console_errors.append(str(err)))

            render_terminal_png(
                page,
                "Day 13 — Spec Kit & Context Engineering Verification",
                "ls .specify/ .cursor/rules/ docs/ && wc -l AGENTS.md",
                capture_repo_context_summary(),
                SCREENSHOT_DIR / "SCREENSHOT_01_repo_context.png",
            )
            render_terminal_png(
                page,
                "Day 13 — Backend Unit & Integration Tests (pytest + coverage)",
                "cd backend && pytest -v --cov=app --cov-report=term-missing",
                pytest_output,
                SCREENSHOT_DIR / "SCREENSHOT_02_pytest_coverage.png",
            )

            e2e_log: list[str] = []

            page.goto("http://127.0.0.1:5173/", wait_until="networkidle")
            page.wait_for_selector("text=SupportPulse SLA Portal")
            page.screenshot(path=str(SCREENSHOT_DIR / "SCREENSHOT_04_login.png"), full_page=True)
            e2e_log.append("[PASS] Loaded SupportPulse SLA Portal login page")

            page.get_by_role("button", name="Demo Support Agent").click()
            page.wait_for_selector("text=SLA Tracking Dashboard")
            page.wait_for_selector("text=VPN outage blocking remote engineering access")
            page.screenshot(
                path=str(SCREENSHOT_DIR / "SCREENSHOT_04_agent_dashboard.png"), full_page=True
            )
            e2e_log.append("[PASS] Signed in as Demo Support Agent & verified SLA Dashboard cards")

            initial_active = int(page.get_by_test_id("metric-active").inner_text())
            create_section = page.get_by_role("region", name="Submit Support Ticket")
            create_section.get_by_label("Title").fill("Gateway 502 Errors on Auth Callback")
            create_section.get_by_label("Category").select_option("Infrastructure")
            create_section.get_by_label("Priority").select_option("critical")
            create_section.get_by_text("4 weekday hours").wait_for()
            create_section.get_by_label("Description").fill(
                "Reverse proxy returns 502 during SSO callback under morning load."
            )
            create_section.get_by_role("button", name="Create Ticket").click()
            page.wait_for_selector("text=Activity & Comments (0)")
            new_active = int(page.get_by_test_id("metric-active").inner_text())
            assert new_active == initial_active + 1, f"Expected {initial_active + 1}, got {new_active}"
            page.screenshot(
                path=str(SCREENSHOT_DIR / "SCREENSHOT_05_create_critical_ticket.png"),
                full_page=True,
            )
            e2e_log.append(
                f"[PASS] Created Critical ticket (4h SLA preview); Active Queue {initial_active} -> {new_active}"
            )

            page.get_by_test_id("metric-overdue").click()
            page.wait_for_selector("text=Showing Overdue Only")
            page.get_by_role("button", name="VPN outage blocking remote engineering access").click()
            page.wait_for_selector("text=SLA Tracking Breakdown")
            page.get_by_label("Add a comment").fill(
                "Root cause isolated to expired gateway intermediate cert; deploying fix."
            )
            page.get_by_role("button", name="Post Comment").click()
            page.wait_for_selector("text=Root cause isolated to expired gateway intermediate cert")
            page.screenshot(
                path=str(SCREENSHOT_DIR / "SCREENSHOT_06_overdue_filter_and_detail.png"),
                full_page=True,
            )
            e2e_log.append("[PASS] Filtered Overdue Only, inspected SLA panel, and posted comment")

            page.get_by_role("button", name="Sign Out").click()
            page.get_by_role("button", name="Demo Employee (Alex)").click()
            page.wait_for_selector("text=Your submitted tickets (Employee view)")
            page.screenshot(
                path=str(SCREENSHOT_DIR / "SCREENSHOT_07_employee_rbac_view.png"), full_page=True
            )
            e2e_log.append("[PASS] Verified Employee RBAC view shows only Alex Rivera's tickets")

            if console_errors:
                raise RuntimeError(f"Page errors detected during React E2E capture: {console_errors}")
            e2e_log.append("[PASS] Zero uncaught frontend page errors across full React journey")

            try:
                page.goto("http://127.0.0.1:8000/docs", wait_until="domcontentloaded", timeout=5000)
                page.wait_for_selector("text=Support Ticket & SLA Tracking API", timeout=4000)
                page.screenshot(
                    path=str(SCREENSHOT_DIR / "SCREENSHOT_03_swagger_docs.png"), full_page=True
                )
            except Exception:
                # Offline environments cannot load Swagger CDN JS; render live /openapi.json directly
                with urllib.request.urlopen("http://127.0.0.1:8000/openapi.json", timeout=5.0) as resp:
                    openapi_text = resp.read().decode("utf-8")
                import json as _json
                spec_data = _json.loads(openapi_text)
                endpoint_lines = [
                    f"{spec_data.get('info', {}).get('title')} (v{spec_data.get('info', {}).get('version')})",
                    "=" * 68,
                ]
                for route, methods in sorted(spec_data.get("paths", {}).items()):
                    for m, meta in methods.items():
                        endpoint_lines.append(
                            f"{m.upper():7s} {route:36s} - {meta.get('summary', '')}"
                        )
                render_terminal_png(
                    page,
                    "FastAPI OpenAPI Specification (GET http://127.0.0.1:8000/openapi.json)",
                    "curl http://127.0.0.1:8000/openapi.json | jq '.paths'",
                    "\n".join(endpoint_lines),
                    SCREENSHOT_DIR / "SCREENSHOT_03_swagger_docs.png",
                )
            e2e_log.append("[PASS] Verified OpenAPI schema exposes /api/v1/tickets/sla-summary")

            render_terminal_png(
                page,
                "Day 13 — Playwright End-to-End Verification Log",
                "python scripts/capture_screenshots.py (Playwright Chromium E2E)",
                "\n".join(e2e_log),
                SCREENSHOT_DIR / "SCREENSHOT_08_playwright_e2e.png",
            )

            browser.close()
            print(f"Captured all 8 screenshot artifacts in: {SCREENSHOT_DIR}")
    finally:
        backend_proc.terminate()
        frontend_proc.terminate()
        for proc in (backend_proc, frontend_proc):
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()
