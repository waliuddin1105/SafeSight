"""Build the SafeSight FYP-I final report from the supplied FAST template.

Reads the report template from Downloads, reuses the approved diagrams under
docs/fyp1/diagrams, and writes docs/SafeSight_FYP-I_Final_Report.docx.
Only document output is produced; project code and datasets are untouched.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(r"C:\Users\Eshop\Downloads\FYP-I_Final_Report_Template.docx")
OUT = ROOT / "docs" / "SafeSight_FYP-I_Final_Report.docx"
DIAGRAMS = ROOT / "docs" / "fyp1" / "diagrams"
GANTT = DIAGRAMS / "figure_gantt.png"
LOGO = ROOT / "docs" / "fyp1" / "assets" / "fast_logo.png"

TEAM = [
    ("Syed Sajjad Ahmed Rizvi", "23K-0754"),
    ("Muhammad Waliuddin Ahmed", "23K-0719"),
    ("Saad Zaidi", "23K-0874"),
]
SUPERVISOR = "Dr Usama Antuley"
TITLE = "SafeSight — AI-Powered Industrial Safety Monitoring"
DATE_TEXT = "December 2026"

DARK = RGBColor(23, 50, 79)
GREY = RGBColor(90, 100, 110)

# Front-matter listings. Keeping them in one place lets the builder look up the
# rendered page for each entry instead of relying on Word to refresh a field.
TOC_ENTRIES = [
    ("1.  Introduction", 0),
    ("1.1  Background and Motivation", 1),
    ("1.2  Problem Statement", 1),
    ("1.3  Objectives", 1),
    ("1.4  Scope", 1),
    ("1.5  Report Organization", 1),
    ("2.  Related Work", 0),
    ("2.1  Review of Literature", 1),
    ("2.2  Comparison of Existing Systems", 1),
    ("2.3  Research Gap", 1),
    ("3.  Proposed Solution and Methodology", 0),
    ("3.1  Solution Overview", 1),
    ("3.2  Methodology and Development Process", 1),
    ("3.3  Tools and Technologies", 1),
    ("3.4  Feasibility Study", 1),
    ("4.  Requirements", 0),
    ("4.1  Functional Requirements (Summary)", 1),
    ("4.2  Non-Functional Requirements (Summary)", 1),
    ("4.3  Use Case Diagram", 1),
    ("5.  Design", 0),
    ("5.1  System Architecture", 1),
    ("5.2  Database Design", 1),
    ("5.3  Key Design Diagrams", 1),
    ("5.4  User Interface Design", 1),
    ("6.  Preliminary Implementation and Test Plan", 0),
    ("6.1  Work Completed in FYP-I", 1),
    ("6.2  Proof of Concept / Preliminary Results", 1),
    ("6.3  Test Plan", 1),
    ("7.  Project Plan", 0),
    ("7.1  Work Breakdown and Timeline", 1),
    ("7.2  Team Roles and Responsibilities", 1),
    ("7.3  Risk Management", 1),
    ("7.4  Plan for FYP-II", 1),
    ("8.  Conclusion and Future Work", 0),
    ("8.1  Conclusion", 1),
    ("8.2  Future Work", 1),
    ("References", 0),
    ("Appendices", 0),
]

FIG_LIST = [
    "Figure 1: High-level system architecture",
    "Figure 2: Use case diagram of the system",
    "Figure 3: Layered software architecture",
    "Figure 4: Entity-relationship diagram",
    "Figure 5: Sequence diagram — upload and test footage",
    "Figure 6: State transition diagram — processing job",
    "Figure 7: Screen navigation flow",
    "Figure 8: Wireframes of the main screens",
    "Figure 9: Project timeline (Gantt chart)",
]

TABLE_LIST = [
    "Table 1: Comparison of existing systems and approaches",
    "Table 2: Technology stack",
    "Table 3: Feasibility study summary",
    "Table 4: Functional requirements summary",
    "Table 5: Non-functional requirements summary",
    "Table 6: Core data entities",
    "Table 7: FYP-I modules and implementation status",
    "Table 8: Preliminary software verification results",
    "Table 9: Test plan for FYP-II",
    "Table 10: Team roles and responsibilities",
    "Table 11: Risk register",
    "Table 12: FYP-II deliverables and milestones",
    "Table 13: Candidate model status at the end of FYP-I",
]


# --------------------------------------------------------------------------- #
# Gantt chart
# --------------------------------------------------------------------------- #
def build_gantt() -> None:
    months = ["Sep\n2026", "Oct", "Nov", "Dec", "Jan\n2027", "Feb", "Mar", "Apr", "May", "Jun"]
    tasks = [
        ("Literature review and requirements", 0.0, 1.0, 1, "fyp1"),
        ("Dataset sourcing: smoking + fire/smoke", 0.4, 3.0, 1, "fyp1"),
        ("Cigarette smoking model development", 1.0, 3.0, 0, "fyp1"),
        ("Fire and smoke corpus curation", 1.6, 3.0, 0, "fyp1"),
        ("Fire and smoke model development", 2.0, 1.3, 0, "fyp1"),
        ("Platform: backend, worker, dashboard", 0.5, 3.2, 2, "fyp1"),
        ("Integration and software testing", 2.6, 1.4, 2, "fyp1"),
        ("FYP-I report and presentation", 3.2, 0.9, 1, "fyp1"),
        ("Phone usage model", 4.5, 1.2, 0, "fyp2"),
        ("Entrance guard sequence model", 4.9, 1.2, 0, "fyp2"),
        ("Body state recognition", 5.3, 1.2, 0, "fyp2"),
        ("Full integration and temporal fusion", 6.0, 2.2, 2, "fyp2"),
        ("Real-data qualification and tuning", 7.0, 1.0, 0, "fyp2"),
        ("System, acceptance and deployment tests", 7.9, 1.0, 2, "fyp2"),
        ("FYP-II report and final demonstration", 8.0, 1.0, 1, "fyp2"),
    ]
    colors = {"fyp1": (13, 148, 136), "fyp2": (234, 88, 12)}
    type_colors = {0: (15, 118, 110), 1: (45, 120, 190), 2: (100, 116, 139)}
    width, top, left, right = 1700, 120, 520, 50
    row_h = 44
    height = top + row_h * len(tasks) + 90
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)

    def font(size: int, bold: bool = False):
        for name in ("arialbd.ttf" if bold else "arial.ttf", "calibrib.ttf" if bold else "calibri.ttf"):
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
        return ImageFont.load_default()

    draw.text((left, 18), "SafeSight FYP-I (completed) and FYP-II (planned) timeline",
              fill=(23, 50, 79), font=font(30, True))
    draw.text((left, 58), "Two FYP-I use cases: cigarette smoking and fire/smoke. "
              "Remaining three: phone usage, entrance guard, body state.",
              fill=(90, 100, 110), font=font(17))

    grid_w = width - left - right
    col_w = grid_w / len(months)
    header_y = top - 34
    for i, label in enumerate(months):
        x = left + i * col_w
        draw.line([(x, header_y), (x, top + row_h * len(tasks))], fill=(226, 232, 240), width=1)
        for j, part in enumerate(label.split("\n")):
            tw = draw.textlength(part, font=font(15, True))
            draw.text((x + (col_w - tw) / 2, header_y + 4 + j * 17), part,
                      fill=(71, 85, 105), font=font(15, True))

    draw.line([(left, header_y + 34), (width - right, header_y + 34)], fill=(148, 163, 184), width=2)
    for i, (name, start, length, kind, phase) in enumerate(tasks):
        y = top + i * row_h
        if i % 2 == 0:
            draw.rectangle([(left, y), (width - right, y + row_h)], fill=(248, 250, 252))
        draw.text((24, y + 12), name, fill=(30, 41, 59), font=font(16))
        x1 = left + start * col_w
        x2 = left + (start + length) * col_w
        draw.rounded_rectangle([(x1, y + 12), (x2, y + 32)], radius=7,
                               fill=type_colors[kind], outline=(255, 255, 255))
        draw.line([(left, y + row_h), (width - right, y + row_h)], fill=(241, 245, 249), width=1)

    # Milestones
    for mx, label in ((3.9, "FYP-I submission"), (8.9, "FYP-II demo")):
        x = left + mx * col_w
        draw.polygon([(x, top - 44), (x + 9, top - 35), (x, top - 26), (x - 9, top - 35)],
                     fill=(220, 38, 38))
    legend_y = height - 46
    draw.rectangle([(left, legend_y + 5), (left + 26, legend_y + 20)], fill=(15, 118, 110))
    draw.text((left + 34, legend_y), "Model work", fill=(51, 65, 85), font=font(15))
    draw.rectangle([(left + 170, legend_y + 5), (left + 196, legend_y + 20)], fill=(45, 120, 190))
    draw.text((left + 204, legend_y), "Design / documentation", fill=(51, 65, 85), font=font(15))
    draw.rectangle([(left + 420, legend_y + 5), (left + 446, legend_y + 20)], fill=(100, 116, 139))
    draw.text((left + 454, legend_y), "Integration / testing", fill=(51, 65, 85), font=font(15))
    img.save(GANTT)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def shade(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def add_table(doc: Document, headers, data, widths=None, font_size=9.5):
    table = doc.add_table(rows=1, cols=len(headers))
    if "Table Grid" in doc.styles:
        table.style = "Table Grid"
    else:
        table.style = doc.styles["Normal Table"]
        borders = OxmlElement("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            edge = OxmlElement(f"w:{side}")
            edge.set(qn("w:val"), "single")
            edge.set(qn("w:sz"), "4")
            edge.set(qn("w:color"), "A8B3BD")
            borders.append(edge)
        table._tbl.tblPr.append(borders)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    hdr = table.rows[0]
    for i, text in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(font_size)
        shade(cell, "E7F0F5")
    # Repeat header row across pages.
    tr_pr = hdr._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))
    for values in data:
        row = table.add_row()
        for i, value in enumerate(values):
            cell = row.cells[i]
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(str(value))
            run.font.size = Pt(font_size)
            p.paragraph_format.space_after = Pt(1)
    if widths:
        for row in table.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Inches(width)
    for row in table.rows:
        tr_pr = row._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))
    return table


def caption(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run(text)
    run.font.size = Pt(9.5)
    run.font.italic = True
    run.font.color.rgb = GREY


def figure(doc: Document, path: Path, text: str, width=6.1) -> None:
    if not path.is_file():
        raise FileNotFoundError(path)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Inches(width))
    caption(doc, text)


def para(doc: Document, text: str, style="Normal", bold_lead: str | None = None):
    p = doc.add_paragraph(style=style)
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
    p.add_run(text)
    return p


def bullet(doc: Document, text: str, bold_lead: str | None = None):
    p = doc.add_paragraph(style="List Paragraph" if "List Paragraph" in doc.styles else None)
    p.paragraph_format.left_indent = Inches(0.3)
    p.paragraph_format.first_line_indent = Inches(-0.18)
    p.paragraph_format.space_after = Pt(3)
    p.add_run("•  ")
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
    p.add_run(text)
    return p


def heading(doc: Document, text: str, level: int):
    p = doc.add_heading(text, level=level)
    return p


def front_heading(doc: Document, text: str):
    p = doc.add_paragraph(text, style="Front Matter Heading")
    return p


def add_listing(doc: Document, text: str, page: int | None = None, level: int = 0) -> None:
    """Emit one dotted-leader listing line with a right-aligned page number."""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_after = Pt(2)
    pf.left_indent = Inches(0.35 * level)
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.tab_stops.add_tab_stop(
        Inches(6.4), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
    )
    run = p.add_run(text)
    run.font.size = Pt(11)
    run.bold = level == 0
    number = p.add_run("\t" + ("" if page is None else str(page)))
    number.font.size = Pt(11)
    number.bold = level == 0


def find_soffice() -> Path | None:
    candidates = [
        shutil.which("soffice"),
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        os.path.join(os.environ.get("TEMP", ""), "LO26", "program", "soffice.exe"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "LibreOffice",
                     "program", "soffice.exe"),
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate)
    return None


def render_pdf(docx_path: Path) -> Path | None:
    """Render the document with LibreOffice so real page positions can be read."""
    soffice = find_soffice()
    if soffice is None:
        return None
    outdir = Path(tempfile.gettempdir()) / "safesight_report_render"
    outdir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [str(soffice), "--headless", "--norestore", "--convert-to", "pdf",
         "--outdir", str(outdir), str(docx_path)],
        check=True, timeout=600,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    pdf_path = outdir / (docx_path.stem + ".pdf")
    return pdf_path if pdf_path.is_file() else None


def _norm(value: str) -> str:
    return "".join(str(value).split()).lower()


def map_listing_pages(pdf_path: Path) -> tuple[dict[str, int], list[str]]:
    """Return body page numbers for every TOC, figure and table listing line."""
    import pymupdf

    pages: list[dict[str, object]] = []
    with pymupdf.open(pdf_path) as pdf:
        for page in pdf:
            lines: set[str] = set()
            headings: set[str] = set()
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    spans = line.get("spans", [])
                    text = "".join(span.get("text", "") for span in spans).strip()
                    token = _norm(text)
                    if not token:
                        continue
                    lines.add(token)
                    bold = any(
                        span.get("flags", 0) & 16 or "bold" in span.get("font", "").lower()
                        for span in spans
                    )
                    size = max((span.get("size", 0) for span in spans), default=0)
                    if bold and size >= 11.5:
                        headings.add(token)
            pages.append({"lines": lines, "headings": headings})

    body_start = None
    for index, page in enumerate(pages):
        if _norm(TOC_ENTRIES[0][0]) in page["headings"]:
            body_start = index
            break
    if body_start is None:
        return {}, ["body start not found"]

    def locate(needle: str, kind: str) -> int | None:
        for index in range(body_start, len(pages)):
            if needle in pages[index]["headings" if kind == "heading" else "lines"]:
                return index - body_start + 1
        return None

    result: dict[str, int] = {}
    missing: list[str] = []
    for text, _level in TOC_ENTRIES:
        page = locate(_norm(text), "heading")
        if page is None:
            missing.append(text)
        else:
            result[text] = page
    for text in FIG_LIST + TABLE_LIST:
        page = locate(_norm(text), "caption")
        if page is None:
            missing.append(text)
        else:
            result[text] = page
    return result, missing


def page_break(doc: Document) -> None:
    doc.add_page_break()


def add_page_field(paragraph) -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(end)


def set_numbering(section, fmt: str, start: int = 1) -> None:
    sect_pr = section._sectPr
    pg = sect_pr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        sect_pr.append(pg)
    pg.set(qn("w:fmt"), fmt)
    pg.set(qn("w:start"), str(start))


def footer(section, text: str, roman: bool = False) -> None:
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.text = ""
    r = p.add_run(text + "    |    ")
    r.font.size = Pt(8)
    r.font.color.rgb = GREY
    add_page_field(p)
    for run in p.runs:
        run.font.size = Pt(8)
        run.font.color.rgb = GREY


def header(section, text: str) -> None:
    section.header.is_linked_to_previous = False
    p = section.header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.text = ""
    r = p.add_run(text)
    r.font.size = Pt(8)
    r.font.color.rgb = GREY


def clear_header_footer(section) -> None:
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False
    for part in (section.header, section.footer):
        for p in part.paragraphs:
            p.text = ""


# --------------------------------------------------------------------------- #
# Document
# --------------------------------------------------------------------------- #
def build(pages: dict[str, int] | None = None) -> None:
    pages = pages or {}
    if not TEMPLATE.is_file():
        raise SystemExit(f"Template not found: {TEMPLATE}")
    build_gantt()

    doc = Document(TEMPLATE)
    cover = doc.paragraphs[:15]

    # Restore the FAST-NUCES mark above the title on the cover page.
    if not LOGO.is_file():
        raise FileNotFoundError(LOGO)
    logo_paragraph = cover[0].insert_paragraph_before()
    logo_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    logo_paragraph.paragraph_format.space_after = Pt(14)
    logo_paragraph.add_run().add_picture(str(LOGO), width=Inches(1.35))

    cover_text = [
        ("SafeSight — AI-Powered Industrial Safety Monitoring", 20, True),
        ("FYP-I FINAL REPORT", 16, True),
        ("PROJECT SUPERVISOR", 11, True),
        (SUPERVISOR, 13, False),
        ("PROJECT CO-SUPERVISOR (if any)", 11, True),
        ("N/A", 13, False),
        ("PROJECT TEAM", 11, True),
        (f"Syed Sajjad Ahmed Rizvi    {TEAM[0][1]}", 12, False),
        (f"Muhammad Waliuddin Ahmed    {TEAM[1][1]}", 12, False),
        (f"Saad Zaidi    {TEAM[2][1]}", 12, False),
        ("Submitted in partial fulfillment of the requirements for the degree of "
         "Bachelor of Science in Computer Science.", 11, False),
        ("FAST SCHOOL OF COMPUTING", 12, True),
        ("NATIONAL UNIVERSITY OF COMPUTER AND EMERGING SCIENCES", 12, True),
        ("KARACHI CAMPUS", 12, True),
        (DATE_TEXT, 12, False),
    ]
    for p, (text, size, bold) in zip(cover, cover_text):
        p.text = ""
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(size)
        run.bold = bold
        if text == TITLE or text == "FYP-I FINAL REPORT":
            run.font.color.rgb = DARK

    # Remove every template body element after the cover, keeping the final sectPr.
    body = doc.element.body
    children = list(body.iterchildren())
    seen_paragraphs = 0
    for child in children:
        if child.tag == qn("w:p"):
            seen_paragraphs += 1
            if seen_paragraphs <= 16:
                continue
        if child.tag == qn("w:sectPr"):
            continue
        body.remove(child)

    # Base styles.
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for level, size in ((1, 14), (2, 12), (3, 11)):
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = DARK
        style.paragraph_format.space_before = Pt(12 if level == 1 else 10)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # Front-matter headings use a separate style so the body TOC field excludes them.
    fm = doc.styles.add_style("Front Matter Heading", WD_STYLE_TYPE.PARAGRAPH)
    fm.base_style = doc.styles["Normal"]
    fm.font.name = "Calibri"
    fm.font.size = Pt(14)
    fm.font.bold = True
    fm.font.color.rgb = DARK
    fm.paragraph_format.space_before = Pt(12)
    fm.paragraph_format.space_after = Pt(6)
    fm.paragraph_format.keep_with_next = True
    fm.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    # ------------------------------------------------------------------ #
    # Front matter
    # ------------------------------------------------------------------ #
    doc.add_section(WD_SECTION.NEW_PAGE)
    front_heading(doc, "Approval Page")
    para(doc, f'The undersigned certify that the Final Year Project (FYP-I) titled "{TITLE}", '
              "carried out by the students listed below, has been examined and found satisfactory "
              "for FYP-I.")
    add_table(doc, ["Field", "Detail"], [
        ("Project Title", TITLE),
        ("Project Supervisor", SUPERVISOR),
        ("Project Co-Supervisor", "N/A"),
        ("Project Team", "; ".join(f"{n} – {i}" for n, i in TEAM)),
        ("Submission Date", "December 2026"),
    ], widths=[1.7, 4.3], font_size=10)
    doc.add_paragraph()
    add_table(doc, ["Supervisor", "Co-Supervisor (if any)"], [
        ("Name: Dr Usama Antuley", "Name: N/A"),
        ("Signature: ____________________", "Signature: ____________________"),
        ("Date: ____________________", "Date: ____________________"),
    ], widths=[3.0, 3.0], font_size=10)
    page_break(doc)

    front_heading(doc, "Declaration")
    para(doc, "We declare that this report is our own original work, prepared under the guidance of "
              "our supervisor. All sources, ideas, figures and code taken from other works have been "
              "properly cited and acknowledged. This work has not been submitted previously, in whole "
              "or in part, for any other degree, course or publication.")
    add_table(doc, ["Student Name", "Signature", "Date"],
              [(f"{n} – {i}", "", "") for n, i in TEAM],
              widths=[3.4, 1.7, 1.2], font_size=10)
    page_break(doc)

    front_heading(doc, "Acknowledgements")
    para(doc, "We thank our supervisor, Dr Usama Antuley, for guidance on the project scope, the "
              "requirement baseline and the quality gates applied to the machine-learning components. "
              "We are grateful to the faculty of the FAST School of Computing for feedback during the "
              "proposal and design reviews, and to the FYP evaluation committee for the template and "
              "review process that shaped this report. We also acknowledge the maintainers of the open "
              "datasets, pretrained models and open-source libraries used in the prototype, whose "
              "licences and documentation made the work possible.")
    page_break(doc)

    front_heading(doc, "Abstract")
    para(doc, "Industrial workplaces still depend on manual supervision to detect unsafe behaviour, "
              "which is inconsistent across long shifts and large facilities. SafeSight is a "
              "modular, video-based safety monitoring system that combines independent computer-vision "
              "models with temporal reasoning and human review. Each unsafe behaviour is handled by a "
              "model chosen for that behaviour, so small or sequential cues are not forced into one "
              "shared detector. FYP-I delivered the complete software platform — media ingestion, a "
              "durable inference worker, versioned model adapters, temporal fusion, a Flask REST API, "
              "a PostgreSQL schema, authenticated review and a React dashboard — together with the "
              "cigarette smoking and fire/smoke use cases. The smoking branch is built on YOLO26; the "
              "fire/smoke detector is an independent YOLO11 model. The platform validates "
              "and splits datasets "
              "by source group, trains and qualifies models independently, preserves evidence, and "
              "reports unqualified models honestly. Preliminary verification covers 91 automated "
              "software tests and a synthetic execution benchmark; it does not establish real-world "
              "accuracy. The remaining three use cases — phone usage, entrance guard verification and "
              "body state recognition — are designed and scaffolded and will be trained, qualified and "
              "integrated in FYP-II. The expected contribution is a replaceable, review-centred safety "
              "monitor that can be extended without redesigning the pipeline.")
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.add_run("Keywords: ").bold = True
    p.add_run("industrial safety, computer vision, YOLO26, smoking detection, fire and smoke "
              "detection, human activity recognition")
    page_break(doc)

    front_heading(doc, "Table of Contents")
    for text, level in TOC_ENTRIES:
        add_listing(doc, text, pages.get(text), level)
    page_break(doc)

    front_heading(doc, "List of Figures")
    for text in FIG_LIST:
        add_listing(doc, text, pages.get(text))
    page_break(doc)

    front_heading(doc, "List of Tables")
    for text in TABLE_LIST:
        add_listing(doc, text, pages.get(text))
    page_break(doc)

    front_heading(doc, "List of Abbreviations")
    add_table(doc, ["Abbreviation", "Full Form"], [
        ("API", "Application Programming Interface"),
        ("AP50", "Average Precision at Intersection-over-Union 0.50"),
        ("CPU / GPU", "Central Processing Unit / Graphics Processing Unit"),
        ("CSRF", "Cross-Site Request Forgery"),
        ("CUDA", "Compute Unified Device Architecture"),
        ("DFD", "Data Flow Diagram"),
        ("ER", "Entity–Relationship"),
        ("FPS", "Frames Per Second"),
        ("FYP", "Final Year Project"),
        ("HAR", "Human Activity Recognition"),
        ("HTTPS", "Hypertext Transfer Protocol Secure"),
        ("IoU", "Intersection over Union"),
        ("JPEG / PNG", "Common still-image file formats"),
        ("LSTM", "Long Short-Term Memory network"),
        ("MLP", "Multilayer Perceptron"),
        ("NMS", "Non-Maximum Suppression"),
        ("PPE", "Personal Protective Equipment"),
        ("REST", "Representational State Transfer"),
        ("RTSP", "Real Time Streaming Protocol"),
        ("SDS", "Software Design Specification"),
        ("SRS", "Software Requirements Specification"),
        ("UAT", "User Acceptance Testing"),
        ("UTC", "Coordinated Universal Time"),
        ("YOLO", "You Only Look Once object detector"),
    ], widths=[1.5, 4.5], font_size=9.5)

    # Section break: body starts here with Arabic page numbers.
    body_section = doc.add_section(WD_SECTION.NEW_PAGE)
    cover_section, front_section = doc.sections[0], doc.sections[1]
    clear_header_footer(cover_section)
    set_numbering(front_section, "lowerRoman", 1)
    set_numbering(body_section, "decimal", 1)
    for section in (front_section, body_section):
        header(section, TITLE)
        footer(section, "SafeSight — FYP-I Final Report")

    # ------------------------------------------------------------------ #
    # Chapter 1
    # ------------------------------------------------------------------ #
    heading(doc, "1.  Introduction", 1)
    para(doc, "Industrial safety monitoring is moving from periodic human inspection toward "
              "continuous computer-vision assistance. This chapter introduces the domain, states the "
              "problem that SafeSight addresses, defines measurable objectives and scope, and explains "
              "how the rest of the report is organised.")

    heading(doc, "1.1  Background and Motivation", 2)
    para(doc, "Industrial safety remains a persistent challenge for manufacturing, logistics and "
              "production facilities. Unsafe behaviour — smoking in hazardous zones, misusing a mobile "
              "phone during an active task, bypassing entrance checks, or adopting an unsafe posture — "
              "contributes to accidents and losses [1]. Training, inspections and regulations reduce "
              "risk, but enforcement still depends heavily on manual supervision. A human observer "
              "cannot continuously watch every worker at every entry point, and attention degrades over "
              "long shifts [2].")
    para(doc, "Computer vision has become practical for this problem because object detectors such as "
              "YOLO can recognise task-specific cues in real time. Recent work applies enhanced YOLO "
              "networks to smoking detection in oilfield areas [3], YOLOv7-based detection to industrial "
              "fire safety [4], and deep-learning detection to unauthorised phone usage in restricted "
              "manufacturing zones [5]. Pose-based posture classification has been used to assess "
              "ergonomic risk directly from factory footage [6]. Hybrid detectors with temporal models "
              "have also shown that sequence information improves the stability of unsafe-behaviour "
              "decisions [1].")
    para(doc, "SafeSight builds on this evidence with a modular design: each unsafe behaviour is "
              "handled by a model family suited to it, and a shared temporal layer turns per-frame "
              "evidence into reviewable incidents. The motivation is not to replace safety officers but "
              "to give them consistent, centralised and timely evidence across a facility.")

    heading(doc, "1.2  Problem Statement", 2)
    para(doc, "Existing vision-based safety systems largely classify each frame in isolation. The same "
              "ongoing behaviour can therefore flicker between detected and not detected because of "
              "viewpoint changes, occlusion or motion blur, producing false alarms and missed events "
              "instead of a coherent judgment over time [7]. The problem is worse for behaviours that "
              "are inherently sequential, such as verifying that a guard actually checked a person at "
              "an entrance: a single frame cannot show whether the multi-step procedure took place.")
    para(doc, "A second gap is architectural. A single detector trained across several visually "
              "different categories suffers feature competition: small or subtle classes are detected "
              "inconsistently because model capacity is shared across unrelated behaviours [8]. Safety "
              "systems need behaviour-specific models, but most deployed systems are not structured "
              "that way.")
    para(doc, "A third gap concerns concealable, small-scale actions such as cigarette smoking. "
              "Cigarettes are small, often occluded and sometimes hidden by the hand or body, so "
              "reliable detection cannot depend on one visible object in one frame [3], [9]. The "
              "specific issues are summarised below:")
    bullet(doc, "Frame-level decisions are temporally unstable and generate avoidable false alerts.")
    bullet(doc, "A single general detector competes across unrelated classes and weakens small classes.")
    bullet(doc, "Small or concealed cues such as cigarettes are missed under occlusion and scale change.")
    bullet(doc, "Sequential procedures cannot be judged from an isolated frame.")
    bullet(doc, "Unqualified model output is often presented without an honest uncertainty state.")

    heading(doc, "1.3  Objectives", 2)
    para(doc, "The project aims to deliver a real-time, video-based monitoring system that reduces "
              "dependence on manual supervision while keeping a human reviewer in control. The "
              "objectives, derived from the approved proposal [10], are:")
    bullet(doc, "Detect and flag five categories of unsafe or non-compliant behaviour: body state, "
                "phone usage, cigarette smoking, entrance guard verification, and fire and smoke.")
    bullet(doc, "Build a separate, independently trainable model for each use case instead of forcing "
                "one generalised detector to serve all behaviours.")
    bullet(doc, "Process live or recorded video and produce timely, evidence-backed alerts through a "
                "temporal decision layer rather than isolated frame labels.")
    bullet(doc, "Provide an authenticated dashboard that lets safety personnel test footage, filter "
                "incidents, inspect evidence and confirm or dismiss findings.")
    bullet(doc, "Keep the system deployable on ordinary CPU hardware with optional CUDA acceleration, "
                "without site-specific hardware installation or enterprise integration.")
    para(doc, "FYP-I covers two of these use cases — cigarette smoking and fire/smoke — and the "
              "platform they require. The remaining three objectives are carried into FYP-II, as "
              "explained in Section 1.4 and Chapter 7.")

    heading(doc, "1.4  Scope", 2)
    para(doc, "In scope for FYP-I: the end-to-end software platform (ingestion, worker, model registry, "
              "temporal fusion, Flask API, PostgreSQL schema, authentication, evidence storage and React "
              "dashboard); dataset contracts, validation and source-group splitting; independent "
              "training and qualification entrypoints; and the cigarette smoking and fire/smoke use "
              "cases with candidate checkpoints and integration into the pipeline.")
    para(doc, "Planned for FYP-II: the phone usage, entrance guard verification and body state "
              "recognition use cases; real-data collection and annotation for all five behaviours; "
              "real-data qualification and threshold calibration; full fusion evaluation; and "
              "system-level and user-acceptance testing.")
    para(doc, "Out of scope: PPE detection, physical camera or network installation at a site, "
              "access-control enforcement, integration with enterprise safety-management software, "
              "automatic disciplinary action, and any guarantee that fully hidden activity can be "
              "inferred. The prototype is software only; it does not certify a real facility.")

    heading(doc, "1.5  Report Organization", 2)
    para(doc, "Chapter 2 reviews related work and states the research gap. Chapter 3 presents the "
              "proposed solution, development methodology, technology stack and feasibility. Chapter 4 "
              "summarises the functional and non-functional requirements and the use cases. Chapter 5 "
              "presents the architecture, database, key design diagrams and interface design. Chapter 6 "
              "records what was implemented and verified in FYP-I and the test plan for FYP-II. Chapter "
              "7 gives the work breakdown, team roles, risks and FYP-II plan. Chapter 8 concludes and "
              "outlines future work. References and appendices follow.")

    # ------------------------------------------------------------------ #
    # Chapter 2
    # ------------------------------------------------------------------ #
    heading(doc, "2.  Related Work", 1)
    para(doc, "Literature was selected from IEEE Xplore, Springer, Frontiers and arXiv using the "
              "keywords industrial safety, unsafe behaviour detection, smoking detection, fire and smoke "
              "detection, phone usage detection, posture recognition and video anomaly detection. The "
              "review prioritised peer-reviewed work from 2024–2026 and included one industry white "
              "paper for deployment context. Nine primary sources are discussed below and compared in "
              "Table 1.")

    heading(doc, "2.1  Review of Literature", 2)
    para(doc, "End-to-end unsafe-behaviour detection. Önal and Dandıl propose Unsafe-Net, which "
              "combines YOLOv4 object detection with a ConvLSTM temporal model to recognise unsafe "
              "workplace behaviour in video [1]. The combination of spatial detection and sequence "
              "modelling is directly relevant to SafeSight's temporal layer. The system is trained for a "
              "defined behaviour set and does not address model replacement or operator review, which "
              "are central to our design.")
    para(doc, "Temporal and interpretable safety monitoring. Park et al. use video–text retrieval to "
              "make real-time construction-safety decisions more interpretable [7]. Their work supports "
              "the argument that frame-level predictions alone are insufficient and that evidence "
              "should be traceable. SafeSight adopts the same principle by storing contributing "
              "predictions and evidence with each incident.")
    para(doc, "Smoking detection. Liu et al. present GCEA-YOLO, an enhanced YOLOv11 network for smoking "
              "behaviour in oilfield operation areas [3]. It improves small-object detection but still "
              "depends on visible cues. He and Li describe a CCTV system for automatic smoking detection "
              "in fire-exit zones and report the difficulty of occlusion and false triggers [9]. "
              "SafeSight addresses this by combining cigarette, lighter and smoke cues with person "
              "context and by keeping hidden-cue cases explicitly uncertain rather than guessing.")
    para(doc, "Fire and smoke detection. Thumar et al. apply YOLOv7 with advanced image processing to "
              "industrial fire safety, targeting both visible and concealed fires [4]. The work "
              "demonstrates the value of a dedicated fire/smoke detector but does not separate fire "
              "from tobacco smoke. SafeSight keeps fire/smoke and smoking as independent models and "
              "uses flame, growth and persistence context during fusion, so strong fire evidence is "
              "never suppressed by the smoking branch.")
    para(doc, "Phone usage. Deshpande et al. detect mobile-phone usage in restricted manufacturing "
              "zones with computer vision [5]. Their results support a dedicated phone/person detector "
              "and show that restricted-zone context matters. SafeSight adds temporal persistence "
              "(3-of-5 sampled frames) and a review workflow so a single detection does not become a "
              "confirmed violation.")
    para(doc, "Posture and body state. Rahmadwati et al. classify worker posture for ergonomic risk "
              "from manufacturing images [6]. Pose landmarks are more robust than raw pixels for body "
              "configuration, which motivates SafeSight's MediaPipe-based body-state branch. The branch "
              "requires duration rules (for example, a deep bend sustained for three seconds) rather "
              "than a single-frame label.")
    para(doc, "Multi-model and modular safety. Toth et al. describe a dual-model approach for PPE "
              "compliance and hazard-zone monitoring in steel production [8]. The paper shows that "
              "separating visually different tasks improves reliability, and it reports the feature-"
              "competition problem of unified detectors. SafeSight generalises this observation to five "
              "independently versioned adapters.")
    para(doc, "Industry context. The National Safety Council white paper argues that computer vision "
              "is a practical risk-mitigation tool but must be paired with human processes and clear "
              "escalation [2]. This informs SafeSight's rule that an AI finding is always pending until "
              "a reviewer confirms or dismisses it.")

    heading(doc, "2.2  Comparison of Existing Systems", 2)
    para(doc, "Table 1 compares the reviewed approaches with SafeSight. The comparison focuses on "
              "architecture, temporal handling, review support and replaceability rather than on "
              "headline accuracy, because the datasets and evaluation protocols differ.")
    caption(doc, "Table 1: Comparison of existing systems and approaches")
    add_table(doc, ["System / paper", "Approach", "Strengths", "Limitations", "Relevance"], [
        ("Unsafe-Net [1]", "YOLOv4 + ConvLSTM", "Spatial and temporal cues; real-time", "Fixed behaviour set; no review workflow", "Temporal fusion concept"),
        ("GCEA-YOLO [3]", "Enhanced YOLOv11", "Small smoking objects; oilfield context", "Visible cues only; one task", "Smoking detector baseline"),
        ("Industrial fire YOLOv7 [4]", "YOLOv7 + processing", "Industrial fire and smoke", "Does not separate tobacco smoke", "Dedicated fire/smoke model"),
        ("Phone-usage detection [5]", "Deep object detection", "Restricted-zone phone use", "Single-frame, site-specific", "Phone branch design"),
        ("Posture classification [6]", "Deep posture model", "Ergonomic risk from images", "Not temporal; no incident review", "Pose-based body state"),
        ("Dual-model safety [8]", "Separate PPE/hazard models", "Avoids feature competition", "Two tasks; no model lifecycle", "Modular architecture evidence"),
        ("Video–text retrieval [7]", "Interpretable retrieval", "Traceable decisions", "Not a full monitoring system", "Evidence and uncertainty"),
        ("SafeSight (proposed)", "Five independent adapters + temporal engine + review", "Modular, replaceable, evidence-backed, honest states", "Two use cases implemented in FYP-I; real-data qualification pending", "This project"),
    ], widths=[1.15, 1.15, 1.3, 1.4, 1.2], font_size=8.5)

    heading(doc, "2.3  Research Gap", 2)
    para(doc, "The literature demonstrates strong single-task detectors and growing use of temporal "
              "models, but three gaps remain. First, most systems still expose frame-level output "
              "without a durable, reviewable incident lifecycle. Second, modular multi-model safety "
              "systems are rarely paired with a versioned model lifecycle that can reject unqualified "
              "artifacts. Third, small and concealable behaviours such as smoking are usually handled by "
              "one detector rather than by compatible multi-cue evidence with explicit uncertainty.")
    para(doc, "SafeSight addresses these gaps by combining (i) independent, replaceable use-case "
              "adapters, (ii) a temporal engine with N-of-M persistence, cooldown and gap handling, "
              "(iii) immutable model cards and quality gates, and (iv) an authenticated review workflow "
              "that never treats a model score as a confirmed violation. FYP-I implements and verifies "
              "this foundation for the smoking and fire/smoke use cases; FYP-II extends it to the "
              "remaining behaviours.")

    # ------------------------------------------------------------------ #
    # Chapter 3
    # ------------------------------------------------------------------ #
    heading(doc, "3.  Proposed Solution and Methodology", 1)
    para(doc, "This chapter describes the proposed system at a high level, explains the development "
              "process and machine-learning methodology, lists the technology stack, and assesses "
              "technical, operational and economic feasibility.")

    heading(doc, "3.1  Solution Overview", 2)
    para(doc, "SafeSight ingests video from a browser camera, an uploaded recording, a still image, or "
              "a configured USB/RTSP source. Frames are timestamped and sent to a separate inference "
              "worker. The worker loads one or more versioned model adapters, associates detections with "
              "people, applies temporal rules, and writes incidents, evidence and progress to "
              "PostgreSQL and local media storage. A Flask REST API serves the React dashboard, where an "
              "authenticated reviewer filters incidents, inspects evidence and records a decision. "
              "Figure 1 shows the high-level architecture.")
    figure(doc, DIAGRAMS / "figure_03.png", "Figure 1: High-level system architecture")
    para(doc, "The key design decision is separation of concerns. The API validates requests and owns "
              "short transactions; the worker owns long-running decoding and inference; model adapters "
              "normalise outputs; the temporal engine decides when evidence is strong enough to create "
              "an incident. Because adapters share a prediction contract, a supported model can be "
              "replaced by changing files and configuration, without editing the API or dashboard.")

    heading(doc, "3.2  Methodology and Development Process", 2)
    para(doc, "The team used an incremental, iterative process. Each increment delivered a vertical "
              "slice — dataset contract, model, adapter, API, dashboard and tests — so that integration "
              "risks surfaced early. Work was tracked against the milestones in the implementation plan "
              "[13], and each code change updated the project context graph and verification record. "
              "This is closer to iterative and incremental development than to a single waterfall "
              "delivery, because model quality and dataset availability are empirical risks.")
    para(doc, "Dataset methodology. Every use case has a written collection contract: directory "
              "layout, class order, label format, provenance fields and split rules. Splits are made "
              "by source video, scene and session rather than by random frame, so near-duplicate frames "
              "from one recording cannot leak across train, validation and test. A validator checks "
              "structure, label ranges, decodable media, empty files, missing pairs, time bounds, "
              "balance and cross-task partition conflicts before training.")
    para(doc, "Model methodology. Each use case has an independent training entrypoint and recipe. "
              "The cigarette smoking branch uses YOLO26 with task-specific image size, batch size and "
              "augmentation; fire/smoke and phone usage use YOLO11 with their own "
              "recipes. Body state uses pose landmarks with an MLP classifier; entrance verification "
              "uses a frozen convolutional encoder followed by an LSTM over ordered clips. Training "
              "selects the best checkpoint on validation. Qualification is a separate step on untouched "
              "test footage: thresholds are calibrated on validation at a target precision of at least "
              "0.90, then frozen before the test set is evaluated once.")
    para(doc, "Temporal methodology. Runtime sampling is 5 frames per second. Phone and smoking "
              "decisions require 3 of 5 compatible frames; fire/smoke requires 2 of 3; body state also "
              "requires duration (deep bend for 3 seconds or lying for 1 second); entrance verification "
              "waits for a completed ordered crossing. Timestamp gaps reset state, ongoing events are "
              "merged, and a 10-second cooldown prevents duplicate alerts. Unknown or missing evidence "
              "never becomes an all-clear.")
    para(doc, "Evaluation methodology. A model is not marked PASS without adequate support: at least "
              "50 positive and 50 negative alert opportunities and five independent test groups. "
              "Reports include support, confusion matrices, precision–recall curves, alert delay and "
              "false alerts per camera-hour. Synthetic fixtures verify software contracts only and "
              "cannot establish real accuracy. These rules are recorded in the SRS [11] and applied in "
              "the verification record [13].")

    heading(doc, "3.3  Tools and Technologies", 2)
    para(doc, "Table 2 lists the technology stack. Versions are pinned in the repository requirement "
              "files and the frontend lock file so that training, backend and dashboard environments "
              "remain reproducible.")
    caption(doc, "Table 2: Technology stack")
    add_table(doc, ["Layer / purpose", "Tool / technology", "Justification"], [
        ("Programming languages", "Python 3.11, TypeScript", "Shared ML/backend language and typed frontend"),
        ("Object detection", "PyTorch, Ultralytics YOLO26 (smoking) and YOLO11 (fire/smoke, phone)", "YOLO26 for the smoking branch; task-matched detectors elsewhere"),
        ("Pose estimation", "MediaPipe Tasks (PoseLandmarker)", "Landmark extraction for body-state features"),
        ("Sequence model", "PyTorch LSTM", "Ordered entrance-verification behaviour"),
        ("Video / image processing", "OpenCV", "Decoding, sampling, resizing and evidence frames"),
        ("Backend API", "Flask, SQLAlchemy, Alembic", "Lightweight REST API and versioned schema migrations"),
        ("Database", "PostgreSQL 16 (Supabase-hosted)", "Transactional metadata, jobs and review history"),
        ("Authentication", "Supabase Auth", "Managed identity with local role binding"),
        ("Frontend", "React, TypeScript, Vite", "Responsive reviewer dashboard"),
        ("Deployment", "Docker, Compose", "Reproducible API/worker packaging"),
        ("Version control", "Git, Git LFS", "Source history and immutable model artifacts"),
        ("Annotation", "LabelImg / Roboflow-style tools", "Bounding boxes and clip labels"),
    ], widths=[1.45, 2.1, 2.45], font_size=9)

    heading(doc, "3.4  Feasibility Study", 2)
    para(doc, "Table 3 summarises feasibility. The technical risk is mainly data and model quality, "
              "not the software stack: the platform already runs on CPU, and CUDA is optional. "
              "Operational feasibility depends on a clear review workflow and on honest uncertainty "
              "states, which the dashboard provides. Economic feasibility is favourable because the "
              "stack is open source and the hosted database tier is replaceable, but the AGPL-3.0 "
              "obligations of Ultralytics [14] must be respected for any non-academic deployment.")
    caption(doc, "Table 3: Feasibility study summary")
    add_table(doc, ["Dimension", "Assessment"], [
        ("Technical", "Feasible. The pipeline, worker, API, database and dashboard are implemented and tested. CPU operation is supported; CUDA is optional. Model accuracy remains a data-dependent research risk."),
        ("Operational", "Feasible with a human-in-the-loop workflow. Reviewers see evidence and must confirm or dismiss findings. Camera permission and secure-context requirements are documented."),
        ("Economic", "Low software cost: open-source libraries, no licence fee, optional hosted database. Main costs are engineering time, annotation effort and hosting. AGPL-3.0 source-sharing obligations apply to Ultralytics components."),
        ("Schedule", "FYP-I delivered the platform and two use cases. FYP-II has five months for three models, real-data qualification and system testing; the schedule is tight but the independent adapters reduce integration risk."),
        ("Legal / ethical", "Footage may identify workers. Access, retention and consent must follow host-site policy and applicable law. Model scores are not proof of wrongdoing and never auto-confirm an incident."),
    ], widths=[1.35, 4.65], font_size=9.5)

    # ------------------------------------------------------------------ #
    # Chapter 4
    # ------------------------------------------------------------------ #
    heading(doc, "4.  Requirements", 1)
    para(doc, "This chapter summarises the requirement baseline. The complete requirements, use-case "
              "descriptions, acceptance criteria and traceability matrix are in the SRS submitted with "
              "this report [11]; the design mapping is in the SDS [12].")

    heading(doc, "4.1  Functional Requirements (Summary)", 2)
    para(doc, "Table 4 lists the functional requirements. All are mandatory for the five-use-case "
              "system; FYP-I implements the platform functions and the smoking and fire/smoke paths, "
              "while the three remaining detector paths are completed in FYP-II.")
    caption(doc, "Table 4: Functional requirements summary")
    add_table(doc, ["ID", "Requirement", "Priority"], [
        ("FR-001", "Authenticate reviewers with Supabase Auth and bind identities to local roles.", "Must"),
        ("FR-002", "Accept uploaded JPEG/PNG images and supported recorded video.", "Must"),
        ("FR-003", "Accept permissioned browser webcam frames and configured USB/RTSP streams.", "Must"),
        ("FR-004", "Let a reviewer select available model versions for a test job without changing deployment.", "Must"),
        ("FR-005", "Run five independent use-case adapters.", "Must"),
        ("FR-006", "Preserve fire/smoke and smoking artifacts and evaluations separately.", "Must"),
        ("FR-007", "Combine model cues with configurable temporal persistence before alerting.", "Must"),
        ("FR-008", "Record incident type, source, time, score, review status and evidence state.", "Must"),
        ("FR-009", "Store a representative evidence frame and surrounding clip when available.", "Must"),
        ("FR-010", "List and filter incidents by type, date, location and review status.", "Must"),
        ("FR-011", "Let authorized reviewers confirm or dismiss incidents and retain history.", "Must"),
        ("FR-012", "Expose job progress, results, model version, cancellation and failure states.", "Must"),
        ("FR-013", "Validate a dataset and split by source group before training.", "Must"),
        ("FR-014", "Train each use case independently and save versioned weights and a model card.", "Must"),
        ("FR-015", "Keep a version in evaluation mode until independent qualification supports activation.", "Must"),
        ("FR-016", "Display degraded model/source/worker status rather than report safety.", "Must"),
        ("FR-017", "Distinguish strong fire from uncertain smoke and not treat proximity as tobacco proof.", "Must"),
        ("FR-018", "Classify entrance checks from ordered footage and mark incomplete cases indeterminate.", "Must"),
    ], widths=[0.75, 4.45, 0.8], font_size=8.8)

    heading(doc, "4.2  Non-Functional Requirements (Summary)", 2)
    para(doc, "Table 5 lists the measurable non-functional requirements. They cover performance, "
              "safety, security, reliability, usability, maintainability and portability.")
    caption(doc, "Table 5: Non-functional requirements summary")
    add_table(doc, ["ID", "Requirement (measurable)", "Category"], [
        ("NFR-001", "Sampling target 5 frames/s per active source; report shortfalls.", "Performance"),
        ("NFR-002", "A completed test reports processed frames, processing time and model version.", "Performance"),
        ("NFR-003", "No PASS without 50 positive and 50 negative opportunities and five test groups.", "Quality"),
        ("NFR-004", "Calibrate alert thresholds to precision ≥ 0.90 on validation and report recall.", "Quality"),
        ("NFR-005", "Incidents remain pending for human review; no automatic confirmation.", "Safety"),
        ("NFR-006", "Media, incident, job and configuration routes require authentication.", "Security"),
        ("NFR-007", "Production traffic uses HTTPS, secure cookies and environment-only secrets.", "Security"),
        ("NFR-008", "Worker resumes a recoverable job without duplicate incidents.", "Reliability"),
        ("NFR-009", "Processing failure leaves a visible failed/paused state with a reason.", "Reliability"),
        ("NFR-010", "Timestamps are stored in UTC; the UI uses the location timezone.", "Maintainability"),
        ("NFR-011", "Adapters load versioned cards from the configured model root.", "Maintainability"),
        ("NFR-012", "Training and inference run on CPU when CUDA is unavailable.", "Portability"),
        ("NFR-013", "Keyboard access to login, testing, filters, detail and review controls.", "Usability"),
        ("NFR-014", "Evidence and job media paths stay within the configured media root.", "Security"),
    ], widths=[0.75, 4.55, 1.0], font_size=8.8)

    heading(doc, "4.3  Use Case Diagram", 2)
    para(doc, "Figure 2 shows the reviewer and developer actors. Reviewers sign in, test footage, "
              "monitor a camera, browse incidents and review evidence. Developers validate datasets, "
              "train versions and qualify a frozen model. The five detectors operate inside the testing "
              "and monitoring use cases; they are not separate user-facing actors.")
    figure(doc, DIAGRAMS / "figure_02.png", "Figure 2: Use case diagram of the system")
    para(doc, "The primary reviewer flow is: sign in → choose a source and model version → queue an "
              "upload or start a camera → watch job progress → open the resulting incident → inspect "
              "evidence and contributing predictions → confirm or dismiss with optional notes. The "
              "developer flow is: validate the dataset → train an independent version → qualify the "
              "frozen checkpoint on held-out recordings → activate only a passing version. Exception "
              "paths (permission denial, missing model, worker failure, insufficient evidence) are "
              "explicit and visible.")

    # ------------------------------------------------------------------ #
    # Chapter 5
    # ------------------------------------------------------------------ #
    heading(doc, "5.  Design", 1)
    para(doc, "This chapter summarises the design baseline. The detailed component, interface and data "
              "design is in the SDS [12]; the machine-readable API contract is in the repository "
              "OpenAPI document [13].")

    heading(doc, "5.1  System Architecture", 2)
    para(doc, "SafeSight uses a layered architecture. The presentation layer is a React/TypeScript "
              "single-page application. The application layer contains Flask REST routes and a separate "
              "inference worker. The data layer contains PostgreSQL metadata, local media evidence, "
              "versioned model artifacts and hosted Supabase Auth. Figure 3 shows the layers and their "
              "dependencies; Figure 1 shows the deployment-oriented components.")
    figure(doc, DIAGRAMS / "figure_04.png", "Figure 3: Layered software architecture")
    para(doc, "The Flask API validates uploads, persists an immutable job snapshot and exposes "
              "incident, evidence, model and health routes under /api/v1. The worker claims a bounded "
              "job, decodes outside long transactions, runs the selected adapters in batches, applies "
              "temporal rules and commits progress, incidents and evidence together. The model registry "
              "verifies each artifact hash against its model card before loading. A missing or "
              "incompatible model produces an explicit unavailable/degraded state; it is never treated "
              "as an all-clear.")

    heading(doc, "5.2  Database Design", 2)
    para(doc, "PostgreSQL stores identities, locations, sources, jobs, per-frame results, model "
              "versions, incidents, contributing predictions, evidence references and append-only "
              "review history. Primary keys are UUIDs; foreign keys and indexed incident filters "
              "enforce consistency. Media bytes remain outside the database and are referenced by "
              "paths confined to the configured media root. Alembic migrations version the schema. "
              "Figure 4 shows the entity relationships and Table 6 summarises the main entities.")
    figure(doc, DIAGRAMS / "figure_06.png", "Figure 4: Entity-relationship diagram")
    caption(doc, "Table 6: Core data entities")
    add_table(doc, ["Entity", "Purpose", "Key attributes"], [
        ("users / auth_sessions", "Reviewer identity, local role and backend session", "supabase_id, role, active, token expiry"),
        ("locations / sources", "Site policy, timezone, camera or upload configuration", "timezone, policies, kind, health"),
        ("processing_jobs / job_frames", "Durable recording processing and per-frame timeline", "state, cursor, snapshot, predictions, unknown"),
        ("frame_packets", "Bounded browser-camera packet queue", "generation, sequence, timestamp, path"),
        ("model_versions", "Immutable model identity and quality status", "slug, run_id, card_hash, artifact_hash, quality"),
        ("incidents", "Reviewable alert with evidence state", "slug, subtype, track_id, score, uncertain, review_status"),
        ("incident_predictions / evidence", "Contributing model results and media references", "model_version_id, path, checksum, state"),
        ("incident_reviews", "Append-only human decision history", "reviewer_id, decision, notes, created_at"),
        ("runtime_snapshots / system_state", "Recoverable temporal state and worker heartbeat", "fingerprint, payload, value, updated_at"),
    ], widths=[1.55, 2.45, 2.0], font_size=8.8)
    para(doc, "The incident lifecycle is deliberately separate from model confidence. An incident begins "
              "with review_status = pending regardless of score. A reviewer may confirm or dismiss it, "
              "and every decision is appended rather than overwriting earlier history. This satisfies "
              "the safety rule that no model decision automatically confirms a violation.")

    heading(doc, "5.3  Key Design Diagrams", 2)
    para(doc, "Figure 5 shows the upload-and-test sequence. The reviewer chooses media and a model "
              "version; the API validates the request and creates a job snapshot; the worker claims the "
              "job, loads the versioned adapters, decodes sampled frames, fuses temporal evidence and "
              "commits incidents and evidence; the dashboard polls results and renders the timeline. "
              "The same adapter boundary is reused for live camera frames.")
    figure(doc, DIAGRAMS / "sequence_00.png", "Figure 5: Sequence diagram — upload and test footage")
    para(doc, "Figure 6 shows the processing-job state machine. A queued job becomes running when a "
              "worker claims it. It may complete, fail, pause for retry or be cancelled. A worker "
              "restart resumes from the last committed cursor, and evidence state is tracked separately "
              "from job completion.")
    figure(doc, DIAGRAMS / "figure_10.png", "Figure 6: State transition diagram — processing job")
    para(doc, "The temporal engine is the core algorithmic component. It samples frames at 5 FPS, "
              "associates detections with person tracks using spatial overlap, and evaluates "
              "behaviour-specific rules: 3-of-5 for phone and smoking, 2-of-3 for fire/smoke, duration "
              "for body state, and an ordered crossing for entrance verification. Timestamp gaps reset "
              "state; a 10-second cooldown merges repeated alerts. Smoking requires multiple compatible "
              "cues (for example cigarette plus hand-to-mouth context), and smoke fusion uses flame, "
              "extent, growth and persistence, so proximity alone cannot establish tobacco smoke. "
              "Strong fire evidence is never suppressed by a smoking decision; conflicts remain "
              "uncertain and reviewable.")

    heading(doc, "5.4  User Interface Design", 2)
    para(doc, "The dashboard has separate overview and testing pages. The testing workspace supports "
              "recorded footage, browser webcam and still images, with a compatible model/version "
              "selector. The incident page provides filters, evidence, contributing predictions and "
              "review controls. Figure 7 shows the navigation flow and Figure 8 the main-screen "
              "wireframe map. The interface shows loading, empty, degraded, uncertain and "
              "evaluation-only states explicitly; it never fabricates an all-clear.")
    figure(doc, DIAGRAMS / "figure_11.png", "Figure 7: Screen navigation flow")
    figure(doc, DIAGRAMS / "figure_12.png", "Figure 8: Wireframes of the main screens")
    para(doc, "Accessibility and honesty are design requirements, not decoration. Controls are "
              "keyboard reachable, evidence requests are authenticated, and unqualified models are "
              "labelled evaluation-only. The dashboard polls job and incident state at approximately "
              "two-second intervals and presents errors as errors rather than as empty results.")

    # ------------------------------------------------------------------ #
    # Chapter 6
    # ------------------------------------------------------------------ #
    heading(doc, "6.  Preliminary Implementation and Test Plan", 1)
    para(doc, "This chapter records what was actually built and verified in FYP-I. It distinguishes "
              "software verification from real-world model quality: the automated checks establish "
              "contracts and execution, not detection accuracy on industrial footage.")

    heading(doc, "6.1  Work Completed in FYP-I", 2)
    para(doc, "FYP-I produced a working end-to-end platform and the first two use cases. The repository "
              "contains the ingestion, worker, model-loading, inference, storage, backend and dashboard "
              "modules; dataset contracts and a validator for all five use cases; five independent "
              "training entrypoints with shared code confined to training/common; and versioned model "
              "cards with immutable hashes. Table 7 summarises the modules and their status.")
    caption(doc, "Table 7: FYP-I modules and implementation status")
    add_table(doc, ["Module", "Delivered in FYP-I", "Status"], [
        ("Project scaffold and dependencies", "Pinned CPU-first Python environment, training-only environment, frontend lock file, context graph, release checks.", "Complete"),
        ("Dataset contracts and validator", "Per-use-case layouts, provenance, source-group partitions, label/media checks, automatic splits.", "Complete"),
        ("Training entrypoints", "Five independent trainers with resume, calibration, reports and model cards; smoking and fire/smoke recipes configured.", "Complete"),
        ("Model registry and adapters", "Versioned card loading, hash checks, YOLO/pose/guard adapters, missing-model degradation.", "Complete"),
        ("Temporal inference engine", "N-of-M persistence, duration rules, track association, gap reset, cooldown, fire/smoke conflict policy.", "Complete"),
        ("Worker", "Bounded job queue, chunked inference, lease ownership, recovery snapshots, evidence encoding.", "Complete"),
        ("Backend API", "Supabase Auth, local roles, CSRF, sources/frames, uploads, jobs, incidents, evidence, reviews, models, health.", "Complete"),
        ("Database", "PostgreSQL schema and Alembic migrations through the current revision; append-only reviews.", "Complete"),
        ("Dashboard", "Overview, testing lab (video/image/webcam), model selection, incident filters, evidence and review.", "Complete"),
        ("Cigarette smoking use case", "Independent YOLO26 recipe, adapter, candidate checkpoint and temporal cues.", "Prototype / unqualified"),
        ("Fire and smoke use case", "Independent recipe, adapter, candidate checkpoints, temporal fusion, strong-fire policy.", "Prototype / unqualified"),
        ("Phone, entrance guard, body state", "Training and adapter scaffolding plus design; model work deferred to FYP-II.", "Scaffolded"),
    ], widths=[1.55, 3.7, 0.95], font_size=8.8)
    para(doc, "The two FYP-I use cases are integrated into the testing workspace and the worker. The "
              "cigarette smoking branch is built on YOLO26; the evaluation candidate currently supplied "
              "is a one-class visible-cigarette detector, so the runtime associates its boxes with pose "
              "tracks and other context rather than assuming person, lighter or smoke outputs. Fire/smoke "
              "candidates preserve the class order recorded in their model cards (for example, fire then "
              "smoke in the industrial candidates, and smoke then fire in the D-Fire candidate) and are "
              "available for explicit evaluation. All candidate checkpoints are marked FAIL and "
              "evaluation-only because they have not been qualified on SafeSight validation and "
              "untouched test recordings. This is a deliberate honesty constraint, not an omission.")
    para(doc, "The remaining three use cases have their dataset contracts, training entrypoints, "
              "configuration and adapter interfaces in place, but their labelled datasets, trained "
              "models and real-data qualification are FYP-II work. Presenting them as finished would "
              "misrepresent the project state.")

    heading(doc, "6.2  Proof of Concept / Preliminary Results", 2)
    para(doc, "The proof of concept is the working software pipeline plus the two integrated use cases. "
              "Table 8 lists the measured software results. Every figure describes execution or "
              "contract behaviour; none is a real-data accuracy result. The benchmark used blank "
              "frames and untrained or synthetic fixtures, so it must not be read as industrial "
              "detection performance.")
    caption(doc, "Table 8: Preliminary software verification results")
    add_table(doc, ["Check", "Result", "What it establishes"], [
        ("Python automated tests", "91 passed; one PostgreSQL-only advisory-lock test skipped under SQLite", "Contracts, temporal rules, worker recovery, auth, evidence and review flows"),
        ("Frontend build", "TypeScript/Vite production build passes; six API-response tests pass", "Dashboard compiles and handles empty/error/expired-session responses"),
        ("Browser workflows", "Sign-in, filtering, permission denial, capture reconnect, incident review and fixture playback pass", "Reviewer workflow operates end to end"),
        ("Synthetic CPU benchmark", "~9.36 FPS average, ~0.280 s p95 per 640×480 frame, 10 blank frames, untrained fixtures", "Pipeline throughput on this development CPU; not model accuracy"),
        ("Synthetic CUDA benchmark", "Fire/smoke evaluation artifact processed 24 blank 640×480 frames at 19.68 FPS; ≤ 1629 MiB; mean compute utilisation 8%", "Optional GPU execution path works for synthetic input"),
        ("Hosted PostgreSQL latency", "Five SELECT 1 calls averaged 295.1 ms (233.7–507.7 ms)", "Hosted database cost motivated consolidated polling and chunked writes"),
        ("Candidate checkpoints", "1 smoking + 3 fire/smoke candidates, all FAIL / evaluation-only", "Model lifecycle rejects unqualified artifacts"),
        ("Real-data accuracy", "Not measured", "No real datasets or held-out industrial recordings were available in this checkout"),
    ], widths=[1.6, 3.1, 2.3], font_size=8.8)
    para(doc, "The most important preliminary result is architectural: a behaviour can be swapped by "
              "replacing an artifact and its card, and an unqualified artifact cannot silently become "
              "production. The pipeline also demonstrates that temporal persistence and explicit "
              "unknown states prevent single-frame flicker from becoming a confirmed incident. These "
              "properties are verified by tests; their effect on real false-alert rates still requires "
              "field footage.")

    heading(doc, "6.3  Test Plan", 2)
    para(doc, "FYP-II testing will cover unit, integration, system and user-acceptance levels. Unit "
              "tests target the temporal engine, model-card validation, split logic and API "
              "serialisation. Integration tests exercise the worker, database, evidence storage and "
              "authentication boundary. System tests run the dashboard against the API and worker with "
              "recorded footage. User-acceptance testing asks safety personnel to complete the review "
              "workflow and judge whether evidence is understandable. Table 9 maps the main planned "
              "tests to requirements and success criteria.")
    caption(doc, "Table 9: Test plan for FYP-II")
    add_table(doc, ["Test ID", "Feature / requirement", "Approach", "Planned phase"], [
        ("TC-001", "FR-013 dataset validation and source-group split", "Inject leakage, bad labels and empty media into fixtures", "FYP-II M1"),
        ("TC-002", "FR-014 independent training and resume", "Run one-epoch smoke and interrupted-resume tests for each trainer", "FYP-II M1"),
        ("TC-003", "FR-015 qualification gate", "Calibrate on validation; freeze; evaluate untouched test; verify FAIL is retained", "FYP-II M2"),
        ("TC-004", "Smoking accuracy and hidden-cue recall", "Independent annotated test recordings; report AP50, precision, recall and support", "FYP-II M2"),
        ("TC-005", "Fire/smoke accuracy", "Independent annotated test recordings; report AP50 and alert precision/recall", "FYP-II M2"),
        ("TC-006", "Phone usage, entrance guard, body state", "Per-use-case held-out evaluation with grouped confidence intervals", "FYP-II M3"),
        ("TC-007", "FR-007 temporal fusion and conflicts", "Replay scripted frames for N-of-M, gaps, cooldown and strong-fire preservation", "FYP-II M3"),
        ("TC-008", "FR-003/FR-012 camera and job lifecycle", "Permission denial, reconnect, dropped frames, cancellation and worker restart", "FYP-II M4"),
        ("TC-009", "NFR-006/NFR-007/NFR-014 security", "Unauthenticated route checks, CSRF, traversal and media-authorisation tests", "FYP-II M4"),
        ("TC-010", "FR-009/FR-010/FR-011 evidence, filters and review", "End-to-end incident creation, filtering and append-only review history", "FYP-II M4"),
        ("TC-011", "NFR-001/NFR-002 performance", "Measure sustained sampling rate, latency and processed frames on identified hardware", "FYP-II M5"),
        ("TC-012", "Usability and UAT", "Task-based reviewer walkthrough, keyboard access and evidence comprehension", "FYP-II M5"),
    ], widths=[0.65, 2.0, 3.15, 0.85], font_size=8.8)
    para(doc, "Success is defined by the SRS acceptance targets: alert precision at least 0.90 with "
              "reported recall, adequate support (50 positive and 50 negative opportunities and five "
              "groups), and no PASS when support or metrics are missing. Real-data tests will be run "
              "once per frozen version; test data will not be used for tuning. Synthetic tests remain "
              "in the suite for contracts and regression, with their non-evidentiary status stated.")

    # ------------------------------------------------------------------ #
    # Chapter 7
    # ------------------------------------------------------------------ #
    heading(doc, "7.  Project Plan", 1)
    para(doc, "This chapter presents the work breakdown and timeline, team responsibilities, risk "
              "management and the plan for FYP-II. FYP-I is shown as completed; FYP-II dates are "
              "planned and may shift with dataset and hardware availability.")

    heading(doc, "7.1  Work Breakdown and Timeline", 2)
    para(doc, "Figure 9 shows the Gantt chart. FYP-I (September–December 2026) covered requirements, "
              "dataset sourcing and annotation for smoking and fire/smoke, model development for those "
              "two cases, the platform, integration and the FYP-I report. FYP-II (January–May 2027) "
              "covers the three remaining models, full integration and fusion, real-data "
              "qualification, system and acceptance testing, and the final report and demonstration.")
    figure(doc, GANTT, "Figure 9: Project timeline (Gantt chart)", width=6.3)
    para(doc, "The work breakdown structure has five work packages: WP1 requirements and literature; "
              "WP2 data collection, annotation and validation; WP3 model development and qualification; "
              "WP4 platform integration (ingestion, worker, API, database, dashboard); and WP5 testing, "
              "documentation and demonstration. Each work package produces a verifiable artifact — a "
              "requirements baseline, a validated manifest, a model card and report, a running "
              "pipeline, or a test record — rather than an informal status claim.")

    heading(doc, "7.2  Team Roles and Responsibilities", 2)
    para(doc, "Table 10 records the team roles. Responsibilities overlap deliberately at integration "
              "points so that no single member is a bottleneck for testing or demonstration.")
    caption(doc, "Table 10: Team roles and responsibilities")
    add_table(doc, ["Member", "Role", "Responsibilities"], [
        ("Syed Sajjad Ahmed Rizvi (23K-0754)", "Requirements and evaluation lead", "Literature review; requirement baseline; dataset annotation and evaluation for smoking and fire/smoke; dashboard development and UI testing; report preparation."),
        ("Muhammad Waliuddin Ahmed (23K-0719)", "Model and backend lead", "Model development for smoking, fire/smoke and the FYP-II use cases; Flask backend integration; end-to-end pipeline testing; final testing and documentation."),
        ("Saad Zaidi (23K-0874)", "Data and platform lead", "Dataset sourcing strategy; dataset collection and model support; PostgreSQL schema and integration; system integration and deployment; demonstration."),
    ], widths=[1.65, 1.25, 3.1], font_size=8.8)

    heading(doc, "7.3  Risk Management", 2)
    para(doc, "Table 11 lists the main risks. The highest risks are data quality and the gap between "
              "synthetic verification and real footage; both are mitigated by early collection, "
              "grouped splits, explicit support requirements and honest FAIL states.")
    caption(doc, "Table 11: Risk register")
    add_table(doc, ["Risk", "Likelihood", "Impact", "Mitigation"], [
        ("Insufficient or poorly labelled real footage", "High", "High", "Start collection early; enforce provenance and support gates; report missing data instead of lowering thresholds."),
        ("Small/concealed smoking cues remain unreliable", "High", "Medium", "Combine multiple cues; mark hidden cases uncertain; report hidden-cue recall separately."),
        ("Fire/smoke confusion with steam, dust or tobacco smoke", "Medium", "High", "Collect hard negatives; use flame, growth and persistence context; never suppress strong fire."),
        ("Source/scene leakage inflates validation", "Medium", "High", "Split by video/scene/session; validator rejects conflicts; untouched test set frozen once."),
        ("Worker or hosted-database interruption", "Medium", "Medium", "Lease ownership, recovery snapshots, bounded retries and visible degraded state."),
        ("Target hardware throughput below 5 FPS", "Medium", "Medium", "Measure on identified hardware; batch frames; reduce sampling or resolution with an explicit diagnostic."),
        ("Scope pressure from three FYP-II use cases", "Medium", "High", "Independent adapters and shared common code; prioritise one model at a time; keep integration tests current."),
        ("Licence or privacy non-compliance", "Low", "High", "Retain AGPL notices; review Ultralytics obligations; follow consent/retention policy and restrict evidence access."),
    ], widths=[1.9, 0.8, 0.7, 2.7], font_size=8.6)

    heading(doc, "7.4  Plan for FYP-II", 2)
    para(doc, "FYP-II will complete the remaining three use cases, qualify all five on real data and "
              "run system-level acceptance testing. Table 12 gives the deliverables and milestones. "
              "The sequence is deliberate: dataset readiness precedes model work, and qualification "
              "precedes dashboard demonstration, so the final demonstration does not depend on "
              "unqualified artifacts.")
    caption(doc, "Table 12: FYP-II deliverables and milestones")
    add_table(doc, ["Milestone", "Deliverable", "Target"], [
        ("M1 — Data readiness", "Annotated, provenance-complete datasets for phone usage, entrance guard and body state; validator passes.", "January–February 2027"),
        ("M2 — Model completion", "Independent trained versions for phone, guard and body; model cards and validation reports.", "February–March 2027"),
        ("M3 — Integration and fusion", "All five adapters in the worker; fusion policies; dashboard model selection; integration tests.", "March–April 2027"),
        ("M4 — Real-data qualification", "Frozen checkpoints evaluated on untouched test recordings; calibration reports and PASS/FAIL gates.", "April 2027"),
        ("M5 — System and acceptance testing", "Camera, worker recovery, security, performance and reviewer UAT; defect fixes.", "April–May 2027"),
        ("M6 — Final delivery", "FYP-II report, demonstration, operations guide and archived artifacts.", "May 2027"),
    ], widths=[1.5, 3.9, 1.1], font_size=8.8)
    para(doc, "Exit criteria for FYP-II: every use case has a real-data qualification result, every "
              "active model has a matching model card and checksum, the reviewer workflow is "
              "demonstrated end to end, and the verification record states clearly what was measured "
              "and what remains unverified. A use case that fails its target will remain "
              "evaluation-only rather than be presented as production-ready.")

    # ------------------------------------------------------------------ #
    # Chapter 8
    # ------------------------------------------------------------------ #
    heading(doc, "8.  Conclusion and Future Work", 1)
    heading(doc, "8.1  Conclusion", 2)
    para(doc, "FYP-I defined and implemented the SafeSight foundation: a modular, video-based safety "
              "monitoring platform with independent model adapters, temporal reasoning, durable "
              "processing, authenticated review and honest quality states. Two use cases — cigarette "
              "smoking and fire/smoke — were integrated end to end with candidate checkpoints, while "
              "the remaining three were designed and scaffolded for FYP-II. The platform validates "
              "datasets by source group, trains and qualifies models independently, stores evidence and "
              "review history, and prevents an unqualified artifact from becoming an active model.")
    para(doc, "The work moves directly toward the objectives in Section 1.3. It establishes the "
              "architecture needed for all five behaviours, demonstrates the two FYP-I detectors inside "
              "the real pipeline, and replaces frame-level guesswork with reviewable temporal evidence. "
              "It does not claim real-world accuracy: the candidate checkpoints are unqualified and the "
              "verification measurements are software and synthetic-execution results. That distinction "
              "is a feature of the design, because it keeps the project honest and makes the remaining "
              "work measurable.")

    heading(doc, "8.2  Future Work", 2)
    para(doc, "FYP-II will collect and annotate real industrial footage for phone usage, entrance guard "
              "verification and body state, train and qualify independent models, and integrate all "
              "five behaviours into the worker and dashboard. It will also calibrate alert thresholds "
              "on validation recordings, evaluate frozen versions once on untouched test sets, and "
              "report precision, recall, delay and false alerts per camera-hour with support and "
              "grouped confidence intervals.")
    para(doc, "Beyond FYP-II, the architecture supports additional behaviours and sites without a "
              "pipeline redesign: a new adapter, model card and context node are sufficient. Promising "
              "extensions include multi-camera association, site-specific posture policies, improved "
              "concealment handling, active-learning feedback from reviewer decisions, and deployment "
              "hardening for on-premise or containerised operation. Each extension must preserve the "
              "same rule: missing or uncertain evidence is reported as uncertain, and a human reviewer "
              "remains responsible for confirmation.")

    # ------------------------------------------------------------------ #
    # References
    # ------------------------------------------------------------------ #
    heading(doc, "References", 1)
    refs = [
        'O. Önal and E. Dandıl, "Unsafe-Net: YOLO v4 and ConvLSTM based computer vision system for real-time detection of unsafe behaviours in workplace," Multimedia Tools and Applications, vol. 84, pp. 34967–34993, 2025.',
        'National Safety Council, "Using Computer Vision as a Risk Mitigation Tool," NSC, Itasca, IL, USA, White Paper, 2024.',
        'Q. Liu, X. Wan, Y. Sheng, S. Wang, and B. Wei, "GCEA-YOLO: An enhanced YOLOv11-based network for smoking behavior detection in oilfield operation areas," Sensors, vol. 26, no. 1, p. 103, 2026.',
        'D. Thumar, K. Zala, D. Hirani, H. Patel, and J. Poddar, "Industrial fire safety with YOLOv7: Overcoming conventional detection limitations through advanced image processing," in ICT for Intelligent Systems (ICTIS 2025), Lecture Notes in Networks and Systems, vol. 1518, Springer, Singapore, 2026.',
        'U. U. Deshpande, S. Shanbhag, R. Koti, A. Chate, S. Deshpande, R. Patil, P. G. Kulkarni, N. S. Ganiger, and V. A. Rasane, "Computer vision and AI-based cell phone usage detection in restricted zones of manufacturing industries," Frontiers in Computer Science, vol. 7, art. no. 1535775, 2025.',
        'Rahmadwati, F. R. Ferdian, Y. Sumantri, and D. R. Ferdian, "Deep learning-based worker posture classification for ergonomic risk evaluation in manufacturing," International Journal of Engineering, Science and Information Technology (IJESTY), vol. 6, no. 1, pp. 168–175, 2026.',
        'S. Park, J. Kim, and D. Lee, "Interpretable real-time construction safety monitoring via video-text retrieval," in Proc. Int. Symp. Automation and Robotics in Construction (ISARC), 2026.',
        'K. Toth, M. Singhal, D. Chauhan, et al., "A dual-model approach to industrial safety: Computer vision for PPE compliance and hazard-zone monitoring in steel production," Integrating Materials and Manufacturing Innovation, vol. 15, pp. 326–340, 2026.',
        'W. He and Q. Li, "A deep learning-based CCTV system for automatic smoking detection in fire exit zones," arXiv preprint arXiv:2508.11696, 2025.',
        'SafeSight project team, "SafeSight — AI Powered Industrial Safety Monitoring," FYP proposal, FAST-NUCES Karachi, 18 Sep. 2026.',
        'SafeSight project team, "SafeSight FYP-I Software Requirements Specification," version 1.2, 2 Dec. 2026.',
        'SafeSight project team, "SafeSight FYP-I Software Design Specification," version 1.2, 2 Dec. 2026.',
        'SafeSight project team, "SafeSight approved implementation plan, OpenAPI contract and verification record," repository docs, 2026.',
        'Ultralytics, "Licensing," https://www.ultralytics.com/license, accessed 1 Dec. 2026. [Online]. Available: https://www.ultralytics.com/license',
    ]
    for i, text in enumerate(refs, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.space_after = Pt(5)
        r = p.add_run(f"[{i}]  ")
        r.font.size = Pt(10.5)
        r = p.add_run(text)
        r.font.size = Pt(10.5)

    # ------------------------------------------------------------------ #
    # Appendices
    # ------------------------------------------------------------------ #
    heading(doc, "Appendices", 1)
    heading(doc, "Appendix A: Candidate Model Status at the End of FYP-I", 2)
    para(doc, "Table 13 lists the checkpoints present in the repository at the end of FYP-I. Every "
              "candidate is FAIL and evaluation-only. The table is included for transparency and for "
              "the FYP-II qualification plan; it is not evidence of detection quality.")
    caption(doc, "Table 13: Candidate model status at the end of FYP-I")
    add_table(doc, ["Use case", "Candidate", "Classes", "Status"], [
        ("Cigarette smoking", "imported-cigarette-v1 (evaluation checkpoint)", "cigarette", "FAIL — unqualified; the YOLO26 recipe has not been trained and qualified on SafeSight data"),
        ("Fire and smoke", "imported-dfire-v1 (YOLO11m)", "smoke, fire", "FAIL — unqualified"),
        ("Fire and smoke", "imported-industrial-v2 (YOLO11m)", "fire, smoke", "FAIL — unqualified"),
        ("Fire and smoke", "imported-industrial-v3 (YOLO11m)", "fire, smoke", "FAIL — unqualified"),
        ("Phone usage", "—", "person, phone", "Scaffold only; model planned for FYP-II"),
        ("Entrance guard", "—", "verified, unverified, no_entry, indeterminate", "Scaffold only; model planned for FYP-II"),
        ("Body state", "—", "upright, seated, crouching, deep_bend, lying", "Scaffold only; model planned for FYP-II"),
    ], widths=[1.25, 1.95, 1.85, 1.35], font_size=8.6)

    heading(doc, "Appendix B: Verification Limits", 2)
    para(doc, "The following limits apply to the FYP-I verification record and to any claim made in "
              "this report:")
    bullet(doc, "No real dataset was present in the checkout; real-data accuracy, alert quality, "
                "hidden-cigarette recall and joint fusion quality are not measured.")
    bullet(doc, "Training entrypoints were not executed for real fitting in the recorded verification "
                "pass; they are covered by syntax, isolation, preprocessing and metric contract checks.")
    bullet(doc, "The synthetic benchmark uses blank frames and untrained or synthetic fixtures; it "
                "measures pipeline execution on the development machine, not industrial throughput.")
    bullet(doc, "Docker runtime, physical USB/RTSP cameras and GPU throughput on target hardware "
                "remain unverified.")
    bullet(doc, "Model cards for candidate checkpoints are FAIL and evaluation-only; no active "
                "production model exists at the end of FYP-I.")
    bullet(doc, "Supervisor review and the official project code remain pending.")

    heading(doc, "Appendix C: Repository Module Map", 2)
    para(doc, "The implementation is organised so that training, inference and application code stay "
              "independent. The main directories are:")
    add_table(doc, ["Path", "Contents"], [
        ("training/common/", "Shared dataset, split, checkpoint, metric, report and runner helpers."),
        ("training/<slug>/", "Independent train.py and config.yaml for each use case."),
        ("safesight/contracts/", "Model-card and configuration contracts."),
        ("safesight/model_loaders/", "Versioned registry and artifact-hash validation."),
        ("safesight/inference/", "Temporal engine, state and recovery snapshots."),
        ("safesight/ingestion/", "Frame capture and video decoding."),
        ("safesight/worker/", "Durable job processing and evidence encoding."),
        ("safesight/backend/", "Flask app, auth, validation, serialisers and REST routes."),
        ("safesight/storage/", "SQLAlchemy schema and database helpers."),
        ("migrations/", "Alembic database migrations."),
        ("frontend/src/", "React/TypeScript dashboard, capture and API client."),
        ("datasets/<slug>/", "Read-only dataset contracts and user-supplied media."),
        ("models/<slug>/versions/", "Immutable model cards and weights."),
        ("tests/", "Unit, integration and browser fixtures."),
        ("docs/", "Plan, SRS, SDS, verification record, operations and this report."),
    ], widths=[2.0, 4.0], font_size=9)

    # Final polish of tables and paragraphs.
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    p.paragraph_format.space_after = Pt(1)
                    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print("Created", OUT)


def main() -> None:
    build()
    pdf_path = render_pdf(OUT)
    if pdf_path is None:
        print("LibreOffice not found; listings were written without page numbers.")
        return
    pages, missing = map_listing_pages(pdf_path)
    if missing:
        print("Warning: no page found for:", "; ".join(missing))
    if not pages:
        return
    build(pages)

    # Verify that filling in the numbers did not shift the layout.
    verify_pdf = render_pdf(OUT)
    if verify_pdf is not None:
        verified, _ = map_listing_pages(verify_pdf)
        if verified and verified != pages:
            build(verified)
            print("Adjusted listings after a pagination shift.")
        else:
            print("Listing page numbers verified against the rendered PDF.")


if __name__ == "__main__":
    main()
