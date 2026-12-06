"""Build the concise SafeSight runtime guide as a formatted DOCX."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "SafeSight_System_Quick_Guide.md"
OUTPUT = ROOT / "docs" / "SafeSight_System_Quick_Guide.docx"
NAVY = "17324D"
TEAL = "0E7490"
PALE = "E8F1F5"
LIGHT = "F5F8FA"
GRAY = RGBColor(82, 96, 107)


def shade(cell, fill: str) -> None:
    properties = cell._tc.get_or_add_tcPr()
    element = properties.find(qn("w:shd"))
    if element is None:
        element = OxmlElement("w:shd")
        properties.append(element)
    element.set(qn("w:fill"), fill)


def set_cell_text(cell, text: str, *, bold: bool = False, color: RGBColor | None = None) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    run = paragraph.add_run(text)
    run.bold = bold
    run.font.size = Pt(8.5)
    if color:
        run.font.color.rgb = color
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(document: Document, headers: list[str], rows: list[list[str]], widths: list[float]) -> None:
    table = document.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        shade(cell, NAVY)
        set_cell_text(cell, header, bold=True, color=RGBColor(255, 255, 255))
        cell.width = Inches(widths[index])
    for row_number, row in enumerate(rows):
        cells = table.add_row().cells
        for index, value in enumerate(row):
            shade(cells[index], PALE if row_number % 2 == 0 else "FFFFFF")
            set_cell_text(cells[index], value)
            cells[index].width = Inches(widths[index])
    document.add_paragraph().paragraph_format.space_after = Pt(0)


def add_bullet(document: Document, text: str) -> None:
    paragraph = document.add_paragraph(style="List Bullet")
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.add_run(text)


def add_number(document: Document, text: str) -> None:
    paragraph = document.add_paragraph(style="List Number")
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.add_run(text)


def build() -> None:
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.55)
    section.bottom_margin = Inches(0.55)
    section.left_margin = Inches(0.65)
    section.right_margin = Inches(0.65)

    styles = document.styles
    styles["Normal"].font.name = "Aptos"
    styles["Normal"].font.size = Pt(9.5)
    styles["Normal"].font.color.rgb = RGBColor(40, 52, 61)
    for name, size, color in (("Title", 24, NAVY), ("Heading 1", 15, TEAL), ("Heading 2", 11, NAVY)):
        style = styles[name]
        style.font.name = "Aptos Display"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(8)
        style.paragraph_format.space_after = Pt(4)

    title = document.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    title.add_run("SafeSight System Quick Guide")
    subtitle = document.add_paragraph()
    subtitle.paragraph_format.space_after = Pt(10)
    run = subtitle.add_run("Main APIs, processing flow, jobs, worker, and database")
    run.italic = True
    run.font.color.rgb = GRAY

    document.add_heading("1. System at a glance", level=1)
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(5)
    paragraph.add_run("Browser webcam / USB / RTSP / upload  →  Flask API  →  PostgreSQL + media spool  →  worker  →  independent model adapters  →  temporal/fusion rules  →  incidents/evidence  →  dashboard").bold = True
    document.add_paragraph("Each use case has its own model adapter. Runtime model selection is configuration-driven, so changing a model version does not require pipeline code changes.")

    document.add_heading("2. API map", level=1)
    add_table(document, ["API group", "What it does", "Why it is needed"], [
        ["/api/v1/auth/*", "Logs a reviewer in, logs out, and returns the current user.", "Protects uploads, incidents, and evidence and ties actions to a user."],
        ["/api/v1/uploads", "Validates and stores an image/video, then creates a job with selected models and settings.", "Keeps long decoding/inference out of the HTTP request and returns quickly."],
        ["/api/v1/jobs, /jobs/{id}", "Lists jobs and returns state, progress, errors, and processing details.", "Preserves history across refreshes/restarts and gives the dashboard one status source."],
        ["/jobs/{id}/cancel", "Requests cancellation and records the cancelled state.", "Stops long tests safely without stopping the whole backend."],
        ["/jobs/{id}/video", "Streams the original upload with authenticated seeking.", "Lets reviewers compare an alert with the exact source frame."],
        ["/jobs/{id}/results, /predictions", "Returns frame results, incidents, unknown periods, and optional metrics.", "Supports incremental timelines; metrics appear only with compatible ground truth."],
        ["/api/v1/sources/*", "Configures sources, starts/stops capture, and accepts ordered browser frames.", "Stores camera identity, enabled models, sequence state, and health."],
        ["/api/v1/incidents/*, /evidence/*", "Filters incidents, serves evidence, and records review decisions.", "Separates detector output from human confirmation and preserves an audit trail."],
        ["/api/v1/models/*, /health/*", "Reports model readiness, liveness, and worker/database health.", "Shows degraded/unavailable states instead of presenting them as safe results."],
    ], [1.45, 2.35, 2.60])

    document.add_heading("3. How a clip reaches a model", level=1)
    steps = [
        "The upload endpoint validates the file, stores it outside the database, and creates a processing_jobs row.",
        "The job snapshots selected model versions, thresholds, preprocessing, and temporal settings, so later model changes cannot alter this test.",
        "The single worker claims the job and opens the media with a bounded decoder.",
        "Frames are read in timestamp order and sampled at the configured rate (normally 5 FPS). Original offsets are retained; an image becomes a one-frame video job.",
        "Bounded frame batches go to the selected independent adapters. Each returns detections/classifications with score, timestamp, and unknown reasons.",
        "Association, context rules, and temporal smoothing combine ordered outputs (for example, persistence for smoking or spread for fire/smoke).",
        "The worker writes per-frame predictions, deduplicated incidents, and evidence. The dashboard reads progress/results and can seek the original video.",
    ]
    for step in steps:
        add_number(document, step)
    document.add_paragraph("Missing frames, missing models, occlusion, and uncertain context are recorded as unknown/degraded states—not as safe detections.")

    document.add_heading("4. Why jobs?", level=1)
    for item in ("Video processing can outlive an HTTP request, so the API returns quickly with a job ID.", "Jobs provide durable progress, restart/recovery, cancellation, history, and one place to attach results.", "Heavy decoding and inference stay outside request handlers, keeping dashboard and review APIs responsive."):
        add_bullet(document, item)

    document.add_heading("5. Why one worker?", level=1)
    document.add_paragraph("The current deployment uses one inference worker to serialize GPU/CPU-heavy work, prevent duplicate processing, and keep lease/idempotency behavior simple. PostgreSQL records the job lease and progress. Multiple workers can be added later with explicit capacity and model-ownership coordination.")

    document.add_heading("6. Database tables", level=1)
    add_table(document, ["Table", "What it stores", "Why it is needed"], [
        ["users", "Reviewer identity, Supabase subject, role, active status.", "Provides local permissions and review ownership."],
        ["auth_sessions", "Server-side tokens and expiry.", "Supports logout, expiry, and revocation without exposing tokens to every handler."],
        ["locations", "Site name, timezone, and policies.", "Allows location-specific safety rules and correct timestamp display."],
        ["sources", "Input configuration, enabled models, sequence state, and health.", "Remembers how a source runs and exposes dropped/disconnected capture."],
        ["processing_jobs", "Media, state, snapshot, lease, progress, errors, and cancellation.", "Provides durable ownership, recovery, and visible long-running status."],
        ["job_frames", "Timestamped predictions and unknown states.", "Builds a seekable testing timeline and explains gaps."],
        ["frame_packets", "Ordered browser frames waiting for processing.", "Detects duplicate, late, or dropped live frames."],
        ["model_versions", "Artifact/card hashes, quality, and activation metadata.", "Makes each result traceable to exact weights and thresholds."],
        ["incidents", "Deduplicated alert interval, score, uncertainty, and review status.", "Turns many frame alerts into one reviewable dashboard record."],
        ["incident_predictions", "Contributing model versions and decision evidence.", "Explains multi-model fusion and preserves auditability."],
        ["evidence", "Frame/clip path, checksum, readiness, and errors.", "Links external media safely and records storage failures."],
        ["incident_reviews", "Reviewer, decision, notes, and timestamp.", "Keeps human accountability separate from the original prediction."],
    ], [1.25, 2.55, 2.60])
    document.add_paragraph("Supporting tables: login_attempts (rate limits), system_state (health/heartbeats), and runtime_snapshots (recoverable temporal state).")

    document.add_heading("7. One request lifecycle", level=1)
    document.add_paragraph("POST /uploads  →  job + media file  →  worker claim  →  decode/sample  →  adapters  →  temporal decisions  →  frames/incidents/evidence  →  GET /jobs/{id}/results  →  dashboard timeline and review.")
    note = document.add_paragraph()
    note.paragraph_format.space_before = Pt(5)
    note_run = note.add_run("Important: runtime scores are detection confidence, not accuracy. Precision/recall are available only when a frozen model is evaluated against compatible labeled data.")
    note_run.bold = True
    note_run.font.color.rgb = RGBColor.from_string(NAVY)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_run = footer.add_run("SafeSight  •  System Quick Guide  •  06 December 2026")
    footer_run.font.size = Pt(8)
    footer_run.font.color.rgb = GRAY

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUTPUT)
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    build()
