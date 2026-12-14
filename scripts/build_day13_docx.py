"""Generate Day 13 Final Submission DOCX matching the exact Day 11 submission format.

Produces:
- ../Day13_SpecDriven_MiniProject1_Final_Submission.docx (with all screenshots embedded)
- ../Day13_SpecDriven_MiniProject1.docx (with embedded screenshots by default, or
  [[INSERT_SCREENSHOT: ...]] placeholders when --placeholders-only is passed)

Usage:
    uv run --with python-docx python scripts/build_day13_docx.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT_DIR = Path(__file__).resolve().parent.parent
SCREENSHOT_DIR = ROOT_DIR / "screenshots"
WORKSPACE_DIR = ROOT_DIR.parent

NAVY = RGBColor(0x17, 0x3B, 0x5E)
DARK_SLATE = RGBColor(0x1E, 0x29, 0x3B)
MUTED_SLATE = RGBColor(0x47, 0x55, 0x69)
LINK_BLUE = RGBColor(0x1D, 0x4E, 0xD8)


def set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def style_table_borders(table) -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="94A3B8"/>'
        '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="64748B"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        '<w:left w:val="none"/>'
        '<w:right w:val="none"/>'
        '<w:insideV w:val="none"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)


def prevent_row_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def repeat_header_row(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def add_bottom_border(paragraph, color_hex: str = "173B5E", sz: str = "12") -> None:
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="6" w:color="{color_hex}"/>'
        "</w:pBdr>"
    )
    pPr.append(pBdr)


def add_page_number_field(run) -> None:
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def add_page_border(
    section,
    color_hex: str = "173B5E",
    sz: str = "10",
    space: str = "24",
) -> None:
    """Add a clean full-page rectangular border matching the Day 11 PDF style."""
    sectPr = section._sectPr
    for existing in sectPr.findall(qn("w:pgBorders")):
        sectPr.remove(existing)
    pgBorders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page">'
        f'<w:top w:val="single" w:sz="{sz}" w:space="{space}" w:color="{color_hex}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="{space}" w:color="{color_hex}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="{space}" w:color="{color_hex}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="{space}" w:color="{color_hex}"/>'
        "</w:pgBorders>"
    )
    pgMar = sectPr.find(qn("w:pgMar"))
    if pgMar is not None:
        pgMar.addnext(pgBorders)
    else:
        sectPr.append(pgBorders)


def add_hyperlink(paragraph, url: str, text: str | None = None) -> None:
    """Append a clickable blue underlined hyperlink run to a paragraph."""
    part = paragraph.part
    r_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Calibri")
    rFonts.set(qn("w:hAnsi"), "Calibri")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "1D4ED8")
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "19")
    rPr.append(rFonts)
    rPr.append(color)
    rPr.append(u)
    rPr.append(sz)
    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text or url
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def configure_footer(doc: Document) -> None:
    for section in doc.sections:
        section.different_first_page_header_footer = False
        section.header_distance = Inches(0.45)
        section.footer_distance = Inches(0.45)
        add_page_border(section, color_hex="173B5E", sz="10", space="24")
        footer = section.footer
        p = footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r1 = p.add_run("Day 13 • FS05  |  ")
        r1.font.name = "Calibri"
        r1.font.size = Pt(9)
        r1.font.color.rgb = MUTED_SLATE
        r2 = p.add_run()
        r2.font.name = "Calibri"
        r2.font.size = Pt(9)
        r2.font.color.rgb = MUTED_SLATE
        add_page_number_field(r2)


def add_section_heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(13)
    r.font.color.rgb = NAVY


def add_subheading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(10.5)
    r.font.color.rgb = NAVY


def add_body(doc: Document, text: str, *, space_after: int = 5) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10)
    r.font.color.rgb = DARK_SLATE


def add_bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.12
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(9.8)
    r.font.color.rgb = DARK_SLATE


def add_code_snippet(doc: Document, code: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.12
    p.paragraph_format.left_indent = Inches(0.06)
    r = p.add_run(code.strip("\n"))
    r.font.name = "Consolas"
    r.font.size = Pt(8.5)
    r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)


def add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_table_borders(table)

    hdr_row = table.rows[0]
    repeat_header_row(hdr_row)
    prevent_row_split(hdr_row)
    for idx, title in enumerate(headers):
        cell = hdr_row.cells[idx]
        cell.text = ""
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(title)
        r.bold = True
        r.font.name = "Calibri"
        r.font.size = Pt(9.5)
        r.font.color.rgb = NAVY
        set_cell_bg(cell, "DCE6F2")
        set_cell_margins(cell, top=85, bottom=85, left=100, right=100)

    for r_idx, row_vals in enumerate(rows):
        row = table.add_row()
        prevent_row_split(row)
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            r = p.add_run(val)
            r.font.name = "Calibri"
            r.font.size = Pt(9)
            r.font.color.rgb = DARK_SLATE
            set_cell_bg(cell, bg)
            set_cell_margins(cell, top=75, bottom=75, left=100, right=100)

    for row in table.rows:
        for idx, w in enumerate(col_widths):
            row.cells[idx].width = Inches(w)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(4)


def add_figure(
    doc: Document,
    image_filenames: list[str],
    caption: str,
    *,
    placeholder_key: str,
    placeholders_only: bool = False,
    img_width_in: float = 6.5,
) -> None:
    if placeholders_only:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        r = p.add_run(f"[[INSERT_SCREENSHOT: {placeholder_key}]]")
        r.bold = True
        r.font.name = "Consolas"
        r.font.size = Pt(10)
        r.font.color.rgb = LINK_BLUE
    else:
        found = [SCREENSHOT_DIR / name for name in image_filenames if (SCREENSHOT_DIR / name).exists()]
        if not found:
            raise FileNotFoundError(
                f"Expected screenshot(s) {image_filenames} in {SCREENSHOT_DIR}. "
                "Run `python scripts/capture_screenshots.py` first."
            )
        for idx, img_path in enumerate(found):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4 if idx == 0 else 2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            run = p.add_run()
            run.add_picture(str(img_path), width=Inches(img_width_in))

    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(1)
    cap.paragraph_format.space_after = Pt(7)
    cr = cap.add_run(caption)
    cr.italic = True
    cr.font.name = "Calibri"
    cr.font.size = Pt(9)
    cr.font.color.rgb = DARK_SLATE


def build_document(out_path: Path, *, placeholders_only: bool = False) -> Path:
    doc = Document()
    for section in doc.sections:
        section.page_width = Inches(8.5)
        section.page_height = Inches(11.0)
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10)
    normal.font.color.rgb = DARK_SLATE

    configure_footer(doc)

    # Title + bottom rule (matching Day 11 PDF)
    title_p = doc.add_paragraph()
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(6)
    tr = title_p.add_run("Day 13 – Spec-Driven Delivery & Mini-Project 1")
    tr.bold = True
    tr.font.name = "Calibri"
    tr.font.size = Pt(21)
    tr.font.color.rgb = NAVY
    add_bottom_border(title_p, color_hex="173B5E", sz="12")

    # Metadata subtitle lines
    meta = doc.add_paragraph()
    meta.paragraph_format.space_before = Pt(2)
    meta.paragraph_format.space_after = Pt(8)
    meta.paragraph_format.line_spacing = 1.2
    mr1 = meta.add_run("FS05\nWeek 3 • Full Stack specialization\nGit Repository: ")
    mr1.font.size = Pt(9.5)
    mr1.font.color.rgb = DARK_SLATE
    add_hyperlink(
        meta,
        "https://github.com/BhargaviAbbireddy/Day-13-Spec-Driven-Delivery-Mini-Project-1--FullStack",
        "https://github.com/BhargaviAbbireddy/Day-13-Spec-Driven-Delivery-Mini-Project-1--FullStack",
    )

    # 1. My learning objective
    add_section_heading(doc, "1. My learning objective")
    add_body(
        doc,
        "My goal for Day 13 was to execute a disciplined Spec-Driven Development (SDD) workflow "
        "(Constitution -> Specify -> Plan -> Tasks -> Implement) on a real full-stack feature, engineer "
        "scoped repository context files (AGENTS.md under 60 lines, .cursor/rules/*.mdc, and "
        "docs/architecture.md) for larger codebases, and deliver Mini-Project 1: end-to-end SLA "
        "tracking (due date by priority with weekend pausing, overdue flag, and role-scoped dashboard "
        "counts) backed by unit, API integration, and Playwright E2E tests.",
    )

    # 2. Day 13 scope and deliverable summary
    add_section_heading(doc, "2. Day 13 scope and deliverable summary")
    add_body(
        doc,
        "All Day 13 deliverables are organized inside ticket-sla-app/ across .specify/ (Spec Kit "
        "artifacts), .cursor/rules/ (scoped rules), docs/ (architecture, context experiments, PR & "
        "walkthrough), backend/ (FastAPI + SQLAlchemy 2.0 + Alembic + pytest), frontend/ (React + "
        "TypeScript + Vite), and e2e/ + scripts/ (Playwright verification).",
    )
    add_styled_table(
        doc,
        ["Activity / Lab", "Scope & Implementation", "Verification Status"],
        [
            [
                "Row 121 • Spec Kit Workflow",
                ".specify/memory/constitution.md & 001-sla-tracking/spec.md defining FR-1..FR-6, NFRs, and Given/When/Then AC",
                "Spec peer-reviewed & approved",
            ],
            [
                "Row 122 • Spec -> Plan -> Tasks",
                "plan.md + tasks.md (T001–T012) mapping DB migration, pure SLA math, API, UI, and tests",
                "12/12 tasks traced to FR/AC",
            ],
            [
                "Row 123 • Scoped Cursor Rules",
                "4 .cursor/rules/*.mdc files (Always, Auto Attached backend/frontend, Agent Requested) + docs/architecture.md",
                "3/3 architecture Q&As answered",
            ],
            [
                "Row 124 • AGENTS.md & /init",
                "Trimmed AGENTS.md (29 lines < 60) + before/after 'where is auth handled?' verification",
                "29 lines; direct auth routing",
            ],
            [
                "Row 125 • Mini-Project 1 (SLA)",
                "Weekend-aware SLA tracking (4h/24h/72h/120h), ?overdue=true filter, /sla-summary RBAC, React UI & Playwright",
                "14 pytest pass (100% sla.py); E2E green",
            ],
            [
                "Row 126 • Review & Q&A Prep",
                "PR_DESCRIPTION.md, AI-vs-human verification log, 3–5 min demo script, and 2 technical Q&As",
                "All rubric criteria >= 5/5 self-check",
            ],
        ],
        col_widths=[1.75, 3.45, 1.8],
    )

    # 3. Video learning notes
    add_section_heading(doc, "3. Video learning notes")
    add_body(doc, "Key concepts and takeaways from the four prescribed Day 13 lessons are recorded below.")

    add_subheading(doc, "Video 1 – An Introduction to Spec Driven Development (SDD) with the GitHub SpecKit")
    add_body(
        doc,
        "John Capobianco | First 20 min | https://www.youtube.com/watch?v=x4FNawUqzqE\n"
        "Spec Kit separates intent from implementation through five structured phases: Constitution "
        "(project non-negotiables), Specify (user stories, business rules, Given/When/Then AC), Plan "
        "(architecture and data boundaries), Tasks (small verifiable work items), and Implement. Writing "
        "and reviewing the spec first prevents AI coding agents from inventing ambiguous requirements.",
    )

    add_subheading(doc, "Video 2 – VS Code - Let it Cook - Introducing Spec Kit for Spec-Driven Development! - Episode 13")
    add_body(
        doc,
        "VS Code Live | First 20 min | https://www.youtube.com/watch?v=DTw9X7MtU5s\n"
        "Demonstrates running /specify, /plan, and /tasks inside the editor so every generated code "
        "change traces back to an explicit acceptance criterion. Reviewing tasks before implementation "
        "catches edge cases—like route ordering and weekend SLA clock rules—before code is written.",
    )

    add_subheading(doc, "Video 3 – Ultimate Cursor AI IDE Rules Guide: All 5 Levels and .cursorrules (2025)")
    add_body(
        doc,
        "Kirill Markin | Full video (17:23) | https://www.youtube.com/watch?v=gw8otRr2zpw\n"
        "Cursor .mdc rules support Always, Auto Attached (glob-scoped), Agent Requested (description-based), "
        "and Manual modes. Scoping backend/**/*.py and frontend/**/*.tsx rules prevents loading React "
        "context while editing Python migrations and keeps token usage focused.",
    )

    add_subheading(doc, "Video 4 – Claude Code Crash Course For Developers")
    add_body(
        doc,
        "Traversy Media | 33:14–44:58 (12 min) | https://www.youtube.com/watch?v=C2GpeepcmYs\n"
        "Generating a project context file via /init and trimming it under 60 lines gives agents an "
        "accurate architecture map, exact test commands, and security boundaries from turn one.",
    )

    # 4. Spec Kit & Repository Context Engineering Practice
    add_section_heading(doc, "4. Spec Kit & Repository Context Engineering Practice (Rows 121–124)")
    add_body(
        doc,
        "In ticket-sla-app/, I authored the full Spec Kit chain (.specify/memory/constitution.md and "
        ".specify/specs/001-sla-tracking/{spec.md, plan.md, tasks.md, review-notes.md}), trimmed "
        "AGENTS.md to 29 lines, wrote docs/architecture.md, and configured four scoped .cursor/rules/*.mdc files.",
    )
    add_code_snippet(
        doc,
        """# AGENTS.md (29 lines — strictly under 60-line guideline)
- backend/app/security.py       — JWT auth (get_current_user) & bcrypt hashing
- backend/app/services/sla.py   — Pure weekend-aware SLA due date & overdue logic
- backend/app/services/tickets.py — Ticket CRUD, RBAC (employee=own, agent=all), SLA summary
- backend/app/routers/tickets.py — Register /tickets/sla-summary BEFORE /tickets/{ticket_id}

# .cursor/rules/10-backend-fastapi.mdc (Auto Attached via globs: backend/**/*.py)
---
description: FastAPI, SQLAlchemy 2.0, Alembic, and pytest conventions for Python backend files.
globs:
  - backend/**/*.py
alwaysApply: false
---""",
    )

    add_figure(
        doc,
        ["SCREENSHOT_01_repo_context.png"],
        "Figure 1. Rows 121–124 verification: AGENTS.md (29 lines), Spec Kit artifacts (.specify/), scoped .cursor/rules/*.mdc, and docs/.",
        placeholder_key="SCREENSHOT_01",
        placeholders_only=placeholders_only,
    )

    add_subheading(doc, "Before vs. After experiment: 'Where is auth handled?' (Row 124)")
    add_styled_table(
        doc,
        ["Stage", "Agent Discovery Path & Output Quality"],
        [
            [
                "Before AGENTS.md (Cold Repo)",
                "Agent must scan routers, models, config, and frontend components to verify whether auth uses cookies, sessions, or JWT.",
            ],
            [
                "After AGENTS.md (29 lines)",
                "Agent immediately reads the architecture map and points to backend/app/security.py (bcrypt + PyJWT HS256 + get_current_user/require_agent), routers/auth.py, and RBAC checks in services/tickets.py.",
            ],
        ],
        col_widths=[1.85, 5.15],
    )

    add_subheading(doc, "Scoped .cursor/rules/*.mdc verification (Row 123)")
    add_styled_table(
        doc,
        ["Rule File", "Attachment Mode", "Trigger / Scope", "Key Guidance Enforced"],
        [
            [
                "00-project-conventions.mdc",
                "Always",
                "alwaysApply: true",
                "Spec-first traceability, env secrets only, RFC 9457 Problem Details, test verification gate",
            ],
            [
                "10-backend-fastapi.mdc",
                "Auto Attached",
                "globs: backend/**/*.py",
                "Thin routers, pure sla.py, SQLAlchemy 2.0 Mapped, Alembic migrations, /sla-summary before /{ticket_id}",
            ],
            [
                "20-frontend-react.mdc",
                "Auto Attached",
                "globs: frontend/**/*.tsx, *.ts",
                "Typed api/client.ts, loading/empty/error states, WCAG labels, button accessibility & focus",
            ],
            [
                "30-sla-domain.mdc",
                "Agent Requested",
                "alwaysApply: false (on demand)",
                "Exact 4h/24h/72h/120h weekday hours, Sat/Sun pause, at_risk 25%, resolved met/missed rules",
            ],
        ],
        col_widths=[1.75, 1.05, 1.65, 2.55],
    )

    add_subheading(doc, "Three architecture questions answered using docs/architecture.md (Row 123)")
    add_body(
        doc,
        "Q1. How does the system prevent an employee from seeing another employee's SLA metrics or tickets?\n"
        "Every protected route injects get_current_user from backend/app/security.py. In backend/app/services/tickets.py, "
        "list_tickets(), _get_accessible_ticket(), and get_sla_summary() filter by Ticket.created_by_id == current_user.id "
        "whenever current_user.role != 'agent', raising 403 Forbidden on cross-user ticket access.\n\n"
        "Q2. How are SLA deadlines kept decoupled from HTTP/database code and how are weekends handled?\n"
        "Pure SLA calculations reside in backend/app/services/sla.py with zero SQLAlchemy or FastAPI imports. "
        "calculate_sla_due_at() skips Saturday (weekday() == 5) and Sunday (weekday() == 6) by jumping to Monday 00:00 UTC.\n\n"
        "Q3. Why is /api/v1/tickets/sla-summary safe from route shadowing, and how are errors standardized?\n"
        "In backend/app/routers/tickets.py, @router.get('/sla-summary') is registered before @router.get('/{ticket_id}'). "
        "All 401/403/404/409/422/500 errors render RFC 9457 application/problem+json payloads via exceptions.py and main.py.",
    )

    # 5. Mini-Project 1
    add_section_heading(doc, "5. Mini-Project 1: Full-Stack SLA Tracking Feature (Row 125)")
    add_body(
        doc,
        "Following the peer-reviewed Spec -> Plan -> Tasks breakdown (T001–T012), I implemented weekend-aware "
        "SLA tracking end-to-end across Alembic migrations, pure Python domain logic, FastAPI endpoints, "
        "and the SupportPulse React TypeScript dashboard.",
    )
    add_code_snippet(
        doc,
        """# backend/app/services/sla.py — Pure weekend-aware SLA calculation (UTC)
SLA_POLICY_HOURS = {"critical": 4, "high": 24, "medium": 72, "low": 120}

while remaining > timedelta(0):
    if cursor.weekday() >= 5:  # Saturday (5) & Sunday (6) pause the SLA clock
        days_until_monday = 7 - cursor.weekday()
        cursor = (cursor + timedelta(days=days_until_monday)).replace(hour=0, minute=0, second=0, microsecond=0)
        continue
    next_midnight = (cursor + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    available = next_midnight - cursor
    if remaining <= available:
        cursor = cursor + remaining
        remaining = timedelta(0)
    else:
        remaining -= available
        cursor = next_midnight""",
    )

    add_subheading(doc, "Spec-to-Tasks traceability & SLA policy rules (001-sla-tracking)")
    add_styled_table(
        doc,
        ["Priority", "Weekday SLA Target", "At-Risk Threshold (<=25%)", "Weekend Rollover Example (UTC)"],
        [
            ["Critical", "4 weekday hours", "<= 60 min left", "Fri 22:30 UTC -> Mon 02:30 UTC"],
            ["High", "24 weekday hours (1 day)", "<= 6 hrs left", "Sat 11:15 UTC -> Tue 00:00 UTC"],
            ["Medium", "72 weekday hours (3 days)", "<= 18 hrs left", "Mon 09:30 UTC -> Thu 09:30 UTC"],
            ["Low", "120 weekday hours (5 days)", "<= 30 hrs left", "Mon 09:30 UTC -> next Mon 09:30 UTC"],
        ],
        col_widths=[0.95, 1.85, 1.75, 2.45],
    )

    add_styled_table(
        doc,
        ["Task ID", "Implementation Scope", "Traces To", "Status"],
        [
            ["T001–T003", "Ticket SLA columns + Alembic migration 002 + pure weekend-aware sla.py + unit tests", "FR-1, FR-2, FR-3, NFR-4", "Done (7/7 pass)"],
            ["T004–T007", "Ticket serialization, ?overdue=true filter, RBAC /sla-summary, seed.py, API tests", "FR-4, FR-5, AC-2.1..3.2", "Done (7/7 pass)"],
            ["T008–T010", "React types/client, SlaDashboard, SlaBadge, Filters, CreateForm preview, TicketDetail", "FR-6, AC-4.1, NFR-3", "Done (tsc + Vite)"],
            ["T011–T012", "Playwright E2E test + security/code check + PR_DESCRIPTION & context docs", "Constitution §3–4, Row 125", "Done (E2E pass)"],
        ],
        col_widths=[0.9, 3.25, 1.65, 1.2],
    )

    add_subheading(doc, "Modular architecture & file line-count breakdown")
    add_styled_table(
        doc,
        ["Layer / Module", "Key Files & Line Counts", "Responsibility & Spec Traceability"],
        [
            [
                "Spec Kit & Review",
                ".specify/specs/001-sla-tracking/{spec,plan,tasks,review-notes}.md",
                "FR-1..FR-6, Given/When/Then AC, peer-resolved Sat/Sun start & 25% at-risk threshold, tasks T001–T012",
            ],
            [
                "Database & Migrations",
                "alembic/versions/002_add_sla_tracking.py; models.py",
                "Adds sla_hours, indexed sla_due_at, and resolved_at columns to tickets with backfill (T001)",
            ],
            [
                "Pure SLA Service",
                "backend/app/services/sla.py (107L)",
                "calculate_sla_due_at() weekday clock skipping Sat/Sun + evaluate_ticket_sla() (on_track/at_risk/overdue/met/missed)",
            ],
            [
                "API, RBAC & Seed",
                "tickets.py svc (338L); routers/tickets.py (88L); security.py (96L)",
                "GET /tickets?overdue=true|false, GET /tickets/sla-summary (before /{ticket_id}), status resolved_at, 7 seeded tickets",
            ],
            [
                "React SLA Frontend",
                "App.tsx (190L); SlaDashboard.tsx (117L); TicketDetail.tsx (202L); CreateTicketForm.tsx (129L); SlaBadge, Filters, List",
                "5 summary cards + priority strip, clickable Overdue filter, live 4h–120h policy preview, detail SLA panel & comments",
            ],
        ],
        col_widths=[1.4, 2.45, 3.15],
    )

    add_figure(
        doc,
        ["SCREENSHOT_03_swagger_docs.png"],
        "Figure 2. Row 125 FastAPI OpenAPI specification exposing /api/v1/tickets/sla-summary, /api/v1/tickets, auth, and health routes.",
        placeholder_key="SCREENSHOT_03",
        placeholders_only=placeholders_only,
    )

    add_figure(
        doc,
        ["SCREENSHOT_04_login.png"],
        "Figure 3. Row 125 SupportPulse SLA Portal sign-in screen with one-click synthetic demo accounts (Agent & Employee).",
        placeholder_key="SCREENSHOT_04_LOGIN",
        placeholders_only=placeholders_only,
        img_width_in=5.6,
    )

    add_figure(
        doc,
        ["SCREENSHOT_04_agent_dashboard.png"],
        "Figure 4. Row 125 Support Agent SLA Tracking Dashboard with Active, Overdue Now, At Risk, On Track, Compliance %, and priority chips.",
        placeholder_key="SCREENSHOT_04",
        placeholders_only=placeholders_only,
    )

    add_figure(
        doc,
        ["SCREENSHOT_05_create_critical_ticket.png"],
        "Figure 5. Row 125 Creating a Critical ticket showing the live 4-weekday-hour SLA preview and Active Queue count incrementing from 5 to 6.",
        placeholder_key="SCREENSHOT_05",
        placeholders_only=placeholders_only,
    )

    add_figure(
        doc,
        ["SCREENSHOT_06_overdue_filter_and_detail.png"],
        "Figure 6. Row 125 Filtering Overdue Only tickets, inspecting the Ticket #1 SLA Tracking Breakdown panel, and posting a triage comment.",
        placeholder_key="SCREENSHOT_06",
        placeholders_only=placeholders_only,
    )

    add_figure(
        doc,
        ["SCREENSHOT_07_employee_rbac_view.png"],
        "Figure 7. Row 125 Employee RBAC verification (Alex Rivera): dashboard counts (3 active / 1 overdue / 75% compliance) and queue strictly scoped to own tickets.",
        placeholder_key="SCREENSHOT_07",
        placeholders_only=placeholders_only,
    )

    add_code_snippet(
        doc,
        """# Reviewer quickstart (PowerShell)
git clone https://github.com/BhargaviAbbireddy/Day-13-Spec-Driven-Delivery-Mini-Project-1--FullStack.git
cd Day-13-Spec-Driven-Delivery-Mini-Project-1--FullStack/backend
uv sync --extra dev --extra tools
alembic upgrade head
python -m app.seed
pytest -v --cov=app --cov-report=term-missing
uvicorn app.main:app --reload --port 8000

# In a second terminal (Frontend + E2E screenshot verification)
cd ../frontend
npm install
npm run build
npm run dev""",
    )

    # 6. Automated testing, PR & AI-usage review
    add_section_heading(doc, "6. Automated testing, PR summary & AI-usage review")
    add_body(
        doc,
        "Backend unit tests (including Friday-evening and Saturday/Sunday weekend rollovers), FastAPI "
        "TestClient integration tests, TypeScript + Vite production builds, and Playwright headless Chromium "
        "end-to-end checks were executed against the final codebase.",
    )
    add_styled_table(
        doc,
        ["Suite / Verification", "Verified Scope", "Result"],
        [
            [
                "tests/test_sla_service.py (pytest)",
                "4h/24h/72h/120h targets, Fri 22:30 -> Mon 02:30 rollover, Sat/Sun start, at_risk <=25%, resolved met/missed",
                "7/7 passed; 100% coverage on app/services/sla.py",
            ],
            [
                "tests/test_api_tickets_sla.py (pytest)",
                "401/403/409/422 RFC 9457 errors, ?overdue=true|false filter, employee vs agent /sla-summary RBAC, status transitions",
                "7/7 passed; 14/14 total backend tests, 85% repo coverage",
            ],
            [
                "Frontend (tsc -b && vite build)",
                "Strict TypeScript checks (noUnusedLocals/Parameters) and production bundle across 38 modules",
                "Built cleanly in 1.98s with zero errors",
            ],
            [
                "Playwright Chromium E2E",
                "Login -> Agent dashboard -> Create Critical ticket -> Overdue filter -> Ticket detail + comment -> Employee RBAC",
                "All assertions passed; zero uncaught page errors",
            ],
        ],
        col_widths=[2.0, 3.25, 1.75],
    )

    add_figure(
        doc,
        ["SCREENSHOT_02_pytest_coverage.png"],
        "Figure 8. Backend pytest run (14 passed in 4.95s) and coverage breakdown (100% on sla.py, routers, models, schemas, exceptions; 85% overall).",
        placeholder_key="SCREENSHOT_02",
        placeholders_only=placeholders_only,
    )

    add_figure(
        doc,
        ["SCREENSHOT_08_playwright_e2e.png"],
        "Figure 9. Playwright end-to-end Chromium verification log confirming full SLA dashboard, ticket creation, overdue filtering, comments, and RBAC.",
        placeholder_key="SCREENSHOT_08",
        placeholders_only=placeholders_only,
    )

    add_subheading(doc, "Pull Request summary & Playwright E2E verification (docs/PR_DESCRIPTION.md)")
    add_body(
        doc,
        "PR Title: feat(sla): End-to-End Weekend-Aware SLA Tracking (Spec-First)\n"
        "Summary: Implements 001-sla-tracking across Alembic migration 002, pure SLA domain logic, "
        "RBAC-scoped /api/v1/tickets/sla-summary and ?overdue=true|false filtering, React SLA Dashboard UI, "
        "and unit/API/Playwright tests. Human review verified UTC normalization, route ordering, 401/403 RBAC, "
        "synthetic-only seeds, and accessible form labels.",
    )
    add_code_snippet(
        doc,
        """// e2e/tests/sla_tracking.spec.ts — End-to-end SLA dashboard, create, comment & overdue filter
await page.getByRole("button", { name: "Demo Support Agent" }).click();
const initialActive = Number(await page.getByTestId("metric-active").innerText());
await createSection.getByLabel("Priority").selectOption("critical");
await expect(createSection.getByText(/4 weekday hours/i)).toBeVisible();
await createSection.getByRole("button", { name: "Create Ticket" }).click();
await expect(page.getByTestId("metric-active")).toHaveText(String(initialActive + 1));
await page.getByRole("button", { name: /Filter overdue tickets/i }).click();
await expect(page.getByText("OVERDUE").first()).toBeVisible();""",
    )

    add_subheading(doc, "AI-usage, edge-case & human verification log")
    add_styled_table(
        doc,
        ["Check / Risk Area", "Human Decision & Verification Evidence"],
        [
            [
                "AI vs. Human Split",
                "AI scaffolded schemas, models, React components, and test stubs from .specify/specs/001-sla-tracking/. Human authored spec boundaries, reviewed every diff, fixed edge cases, and ran all test suites.",
            ],
            [
                "SQLite Naive UTC Safety",
                "Added ensure_utc() in app/services/sla.py after verifying SQLite returns naive datetimes, preventing TypeError on SLA comparisons.",
            ],
            [
                "FastAPI Route Shadowing",
                "Verified GET /api/v1/tickets/sla-summary is registered before GET /{ticket_id} in routers/tickets.py so path params never shadow summary metrics.",
            ],
            [
                "RBAC & Secret Hygiene",
                "Verified 401/403 negative integration tests (employee blocked from status PATCH and other users' tickets); JWT secret read from env; synthetic demo accounts only.",
            ],
            [
                "Windows Path & Logout UX",
                "Updated frontend/package.json to invoke tsc/vite via Node directly (avoiding & path splitting in cmd shims) and reset filter state on Sign Out in App.tsx.",
            ],
        ],
        col_widths=[1.75, 5.25],
    )

    # 7. Mini-Project 1 Review & Q&A
    add_section_heading(doc, "7. Mini-Project 1 Review, Technical Q&A & Rubric Self-Check (Row 126)")
    add_body(
        doc,
        "Demo walkthrough (3–5 min): (1) Walk through .specify/specs/001-sla-tracking/ traceability & "
        "AGENTS.md/scoped .cursor/rules; (2) Run pytest -v --cov=app showing 14 passing tests; (3) Demo "
        "Support Agent dashboard, Critical ticket 4h SLA creation, Overdue filter + detail breakdown + comment, "
        "and Employee RBAC isolation.",
    )

    add_body(
        doc,
        "Q1. How does your SLA calculation handle a Critical ticket opened on Friday at 22:30 UTC?",
        space_after=2,
    )
    add_body(
        doc,
        "In backend/app/services/sla.py, calculate_sla_due_at() allocates 4 weekday hours across weekday "
        "segments. It consumes 1.5h on Friday (22:30 to 24:00), detects Saturday (weekday() >= 5) and jumps "
        "directly to Monday 00:00 UTC without subtracting SLA time, then adds the remaining 2.5h to return "
        "Monday 02:30 UTC.",
    )

    add_body(
        doc,
        "Q2. Where is authorization enforced so employees cannot transition tickets or view others' SLA totals?",
        space_after=2,
    )
    add_body(
        doc,
        "Authorization is enforced in two backend layers: the require_agent dependency on PATCH "
        "/api/v1/tickets/{id}/status in routers/tickets.py, and service-layer RBAC in services/tickets.py "
        "(list_tickets, _get_accessible_ticket, and get_sla_summary) which scopes queries to created_by_id == "
        "current_user.id and raises 403 Forbidden for non-agent cross-ticket access.",
    )

    add_styled_table(
        doc,
        ["Mini-Project 1 Rubric Criterion", "Weight", "Self-Score", "Evidence"],
        [
            ["Spec Quality", "20%", "5 / 5", ".specify/constitution.md, spec.md, plan.md, tasks.md, review-notes.md"],
            ["Functional Correctness", "30%", "5 / 5", "Weekend SLA calc, overdue flag, RBAC /sla-summary, full React UI"],
            ["Tests (Unit + API + E2E)", "20%", "5 / 5", "14 pytest tests (100% sla.py, 85% total) + Playwright E2E"],
            ["Code Quality", "15%", "5 / 5", "Router/service separation, RFC 9457 errors, scoped .cursor/rules"],
            ["AI Usage & Verification Evidence", "15%", "5 / 5", "PR_DESCRIPTION.md, CONTEXT_EXPERIMENTS.md, human verification log"],
        ],
        col_widths=[2.1, 0.75, 0.9, 3.25],
    )

    add_body(
        doc,
        "My takeaway: Pairing Spec Kit artifacts (spec -> plan -> tasks) with a concise <60-line AGENTS.md "
        "and glob-scoped .cursor/rules keeps AI-assisted full-stack changes focused, traceable, and verifiable "
        "across database migrations, pure domain rules, RBAC-protected APIs, and accessible React components.",
    )

    doc.save(str(out_path))
    print(f"Generated DOCX deliverable at: {out_path}")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out",
        type=Path,
        default=WORKSPACE_DIR / "Day13_SpecDriven_MiniProject1_Final_Submission.docx",
    )
    parser.add_argument("--placeholders-only", action="store_true")
    args = parser.parse_args()
    build_document(args.out, placeholders_only=args.placeholders_only)


if __name__ == "__main__":
    main()
