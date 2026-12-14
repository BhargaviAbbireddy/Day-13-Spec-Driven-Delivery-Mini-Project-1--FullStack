"""Insert captured screenshots into Day13_SpecDriven_MiniProject1.docx.

Replaces [[INSERT_SCREENSHOT: <KEY>]] markers in the Word document with the
matching PNG files from ./screenshots/ (or custom paths passed via CLI).

Usage:
    uv run --with python-docx python scripts/insert_screenshots_into_docx.py
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DOCX = ROOT_DIR.parent / "Day13_SpecDriven_MiniProject1.docx"
DEFAULT_SCREENSHOT_DIR = ROOT_DIR / "screenshots"

MARKER_PATTERN = re.compile(r"\[\[INSERT_SCREENSHOT:\s*([A-Za-z0-9_.-]+)\s*\]\]")

IMAGE_MAP: dict[str, tuple[str, str]] = {
    "SCREENSHOT_01": (
        "SCREENSHOT_01_repo_context.png",
        "Figure 1. Rows 121–124 verification: AGENTS.md (29 lines), Spec Kit artifacts (.specify/), scoped .cursor/rules/*.mdc, and docs/.",
    ),
    "SCREENSHOT_02": (
        "SCREENSHOT_02_pytest_coverage.png",
        "Figure 8. Backend pytest run (14 passed in 4.95s) and coverage breakdown (100% on sla.py, routers, models, schemas, exceptions; 85% overall).",
    ),
    "SCREENSHOT_03": (
        "SCREENSHOT_03_swagger_docs.png",
        "Figure 2. Row 125 FastAPI OpenAPI specification exposing /api/v1/tickets/sla-summary, /api/v1/tickets, auth, and health routes.",
    ),
    "SCREENSHOT_04_LOGIN": (
        "SCREENSHOT_04_login.png",
        "Figure 3. Row 125 SupportPulse SLA Portal sign-in screen with one-click synthetic demo accounts (Agent & Employee).",
    ),
    "SCREENSHOT_04": (
        "SCREENSHOT_04_agent_dashboard.png",
        "Figure 4. Row 125 Support Agent SLA Tracking Dashboard with Active, Overdue Now, At Risk, On Track, Compliance %, and priority chips.",
    ),
    "SCREENSHOT_05": (
        "SCREENSHOT_05_create_critical_ticket.png",
        "Figure 5. Row 125 Creating a Critical ticket showing the live 4-weekday-hour SLA preview and Active Queue count incrementing from 5 to 6.",
    ),
    "SCREENSHOT_06": (
        "SCREENSHOT_06_overdue_filter_and_detail.png",
        "Figure 6. Row 125 Filtering Overdue Only tickets, inspecting the Ticket #1 SLA Tracking Breakdown panel, and posting a triage comment.",
    ),
    "SCREENSHOT_07": (
        "SCREENSHOT_07_employee_rbac_view.png",
        "Figure 7. Row 125 Employee RBAC verification (Alex Rivera): dashboard counts and queue strictly scoped to own tickets.",
    ),
    "SCREENSHOT_08": (
        "SCREENSHOT_08_playwright_e2e.png",
        "Figure 9. Playwright end-to-end Chromium verification log confirming full SLA dashboard, ticket creation, overdue filtering, comments, and RBAC.",
    ),
}


def find_image(screenshot_dir: Path, key: str, default_filename: str) -> Path | None:
    direct = screenshot_dir / default_filename
    if direct.exists():
        return direct
    for ext in (".png", ".jpg", ".jpeg"):
        alt = screenshot_dir / f"{key}{ext}"
        if alt.exists():
            return alt
        matches = sorted(screenshot_dir.glob(f"{key}*{ext}"))
        if matches:
            return matches[0]
    return None


def insert_images(doc_path: Path, screenshot_dir: Path) -> int:
    doc = Document(str(doc_path))
    replaced = 0

    def process_paragraphs(paragraphs) -> None:
        nonlocal replaced
        for para in paragraphs:
            match = MARKER_PATTERN.search(para.text)
            if not match:
                continue
            key = match.group(1)
            default_file, caption = IMAGE_MAP.get(key, (f"{key}.png", key))
            img_path = find_image(screenshot_dir, key, default_file)
            if img_path is None:
                print(f"[SKIP] Missing image for {key} (expected {screenshot_dir / default_file})")
                continue

            para.text = ""
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = para.add_run()
            run.add_picture(str(img_path), width=Inches(6.2))
            cap_run = para.add_run(f"\n{caption}")
            cap_run.italic = True
            cap_run.font.size = Pt(9)
            cap_run.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
            replaced += 1
            print(f"[OK] Inserted {img_path.name} for {key}")

    process_paragraphs(doc.paragraphs)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                process_paragraphs(cell.paragraphs)

    doc.save(str(doc_path))
    return replaced


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--doc", type=Path, default=DEFAULT_DOCX)
    parser.add_argument("--screenshots", type=Path, default=DEFAULT_SCREENSHOT_DIR)
    args = parser.parse_args()

    doc_path = args.doc
    if not doc_path.exists():
        local_fallback = ROOT_DIR / "Day13_SpecDriven_MiniProject1.docx"
        if local_fallback.exists():
            doc_path = local_fallback
        else:
            raise FileNotFoundError(f"DOCX not found at {args.doc}")

    count = insert_images(doc_path, args.screenshots)
    print(f"Updated {doc_path} with {count} screenshot(s).")


if __name__ == "__main__":
    main()
