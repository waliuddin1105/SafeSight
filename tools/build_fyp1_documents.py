"""Populate the FAST FYP-I SRS/SDS Word templates for SafeSight.

The supplied templates are inputs, not instructions to execute. Output is generated under
docs/fyp1/; no project code or training data is modified by this command.
"""

from __future__ import annotations

from pathlib import Path
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from docx.table import Table
from fyp1_diagrams import SPECS


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
INPUT = Path(r"C:\Users\saadz\Downloads")
OUTPUT = ROOT / "docs" / "fyp1"
TEAM = "Syed Sajjad Ahmed Rizvi (23K-0754)\nMuhammad Waliuddin Ahmed (23K-0719)\nSaad Zaidi (23K-0874)"


def put(paragraph, value: str) -> None:
    paragraph.text = value
    paragraph.style = "Normal"


def cell(table: Table, row: int, col: int, value: str) -> None:
    table.cell(row, col).text = value


def rows(table: Table, data: list[tuple[str, ...]]) -> None:
    while len(table.rows) < len(data) + 1:
        table.add_row()
    for r, values in enumerate(data, start=1):
        for c, value in enumerate(values):
            cell(table, r, c, value)
    for row in list(table.rows)[len(data) + 1 :]:
        row._element.getparent().remove(row._element)


def remove_table(table: Table) -> None:
    table._element.getparent().remove(table._element)


def remove_paragraph(paragraph) -> None:
    paragraph._element.getparent().remove(paragraph._element)


def insert_paragraph_before(anchor, text: str, style: str = "Normal"):
    paragraph = anchor.insert_paragraph_before(text)
    paragraph.style = style
    return paragraph


def insert_table(doc: Document, anchor, headers: tuple[str, ...], data: list[tuple[str, ...]]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    if "Table Grid" in doc.styles:
        table.style = "Table Grid"
    for i, header in enumerate(headers):
        table.cell(0, i).text = header
    for values in data:
        row = table.add_row()
        for i, value in enumerate(values):
            row.cells[i].text = value
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        edge = OxmlElement(f"w:{side}")
        edge.set(qn("w:val"), "single")
        edge.set(qn("w:sz"), "4")
        edge.set(qn("w:color"), "A8B3BD")
        borders.append(edge)
    table._tbl.tblPr.append(borders)
    anchor._element.addprevious(table._element)


def diagram(table: Table, lines: list[str]) -> None:
    target = table.cell(0, 0)
    target.text = ""
    if lines[0].startswith("Reviewer -> Flask:"):
        path = OUTPUT / "diagrams" / "sequence_00.png"
    else:
        key = next((key for key in SPECS if lines[0].startswith(key)), None)
        if key is None:
            raise ValueError(f"No figure mapping for {lines[0]}")
        path = OUTPUT / "diagrams" / f"figure_{list(SPECS).index(key) + 1:02d}.png"
    if not path.is_file():
        raise FileNotFoundError(f"Export the editable diagram before building Word: {path}")
    paragraph = target.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(path), width=Inches(6.0))


def polish(doc: Document, label: str) -> None:
    for section in doc.sections:
        section.top_margin = Inches(0.78)
        section.bottom_margin = Inches(0.72)
        section.left_margin = Inches(0.82)
        section.right_margin = Inches(0.82)
        footer = section.footer.paragraphs[0]
        footer.text = f"SafeSight  |  FYP-I {label}  |  5 December 2026"
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in footer.runs:
            run.font.name = "Arial"
            run.font.size = Pt(8)
            run.font.color.rgb = __import__("docx").shared.RGBColor(100, 116, 130)
    for index, paragraph in enumerate(doc.paragraphs):
        paragraph.paragraph_format.space_after = Pt(5)
        if index in (1, 2, 3):
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.font.name = "Arial"
                run.font.bold = index in (1, 2)
                run.font.size = Pt(17 if index == 1 else 20 if index == 2 else 10)
        elif paragraph.style.name.startswith("Heading"):
            paragraph.paragraph_format.space_before = Pt(12)
            paragraph.paragraph_format.space_after = Pt(6)
            paragraph.paragraph_format.keep_with_next = True
            for run in paragraph.runs:
                run.font.name = "Arial"
                run.font.color.rgb = __import__("docx").shared.RGBColor(23, 50, 79)
        elif paragraph.text.startswith("Figure "):
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.keep_with_next = True
            for run in paragraph.runs:
                run.font.size = Pt(9)
                run.font.italic = True
    for table in doc.tables:
        for row_index, row in enumerate(table.rows):
            trpr = row._tr.get_or_add_trPr()
            trpr.append(OxmlElement("w:cantSplit"))
            if row_index == 0 and len(table.columns) > 1:
                for target in row.cells:
                    shading = OxmlElement("w:shd")
                    shading.set(qn("w:fill"), "E7F0F5")
                    target._tc.get_or_add_tcPr().append(shading)
            for target in row.cells:
                for paragraph in target.paragraphs:
                    paragraph.paragraph_format.space_after = Pt(3)
                    for run in paragraph.runs:
                        if not run._r.xpath(".//a:blip"):
                            run.font.name = "Arial"
                            run.font.size = Pt(8.5)
                            if row_index == 0 and len(table.columns) > 1:
                                run.bold = True


def common(doc: Document, is_sds: bool) -> None:
    p = doc.paragraphs
    put(p[2], "SafeSight — AI-Powered Industrial Safety Monitoring")
    put(p[3], "Version: 1.3 (FYP-I design draft, 5 December 2026)")
    t = doc.tables
    for index, value in enumerate(("Office-assigned project code pending", "Dr Usama Antuley", "", TEAM, "5 December 2026")):
        cell(t[0], index, 1, value)
    remove_table(t[1])
    rows(t[3 if is_sds else 2], [("1.0", "SafeSight project team", "01/12/26", "First SRS/SDS draft based on the proposal and repository design."),("1.1", "SafeSight project team", "01/12/26", "Confirmed supervisor and replaced text sketches with formatted diagrams."),("1.2", "SafeSight project team", "02/12/26", "Redrew figures with Diagram Design; improved relationships and legibility."),("1.3", "SafeSight project team", "05/12/26", "Set the model acceptance precision target to 0.80; added critical-alert email, dashboard notification and optional daily-report requirements.")])
    sign = t[4 if is_sds else 4]
    rows(sign, [("1.3", "Dr Usama Antuley — review pending", "Not signed", "Pending")])
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10)
    for section in doc.sections:
        section.header_distance = Inches(0.35)
        section.footer_distance = Inches(0.35)
        for paragraph in section.header.paragraphs:
            if "[Project Title]" in paragraph.text:
                for run in paragraph.runs:
                    run.text = run.text.replace("[Project Title]", "SafeSight")


FR = [
    ("FR-001", "The system shall authenticate reviewers using Supabase Auth and bind identities to local roles.", "Must", "UC-REV-01", "Proposal §5; project design"),
    ("FR-002", "The system shall accept uploaded JPEG/PNG images and supported recorded video through the testing workspace.", "Must", "UC-REV-02", "Proposal §5"),
    ("FR-003", "The system shall accept permissioned browser webcam frames and configured USB/RTSP streams.", "Must", "UC-REV-03", "Proposal §5"),
    ("FR-004", "The system shall let a reviewer select one or more available model versions for a test job without changing the active deployment.", "Must", "UC-REV-02", "Project design"),
    ("FR-005", "The system shall run five independent use-case adapters: body state, phone use, smoking, entrance verification, and fire/smoke.", "Must", "UC-REV-02", "Proposal §1, §5"),
    ("FR-006", "The system shall preserve fire/smoke and smoking model artifacts and evaluations separately.", "Must", "UC-DEV-01", "Project design"),
    ("FR-007", "The system shall combine model cues with configurable temporal persistence before creating an alert.", "Must", "UC-REV-02", "Proposal §3, §5"),
    ("FR-008", "The system shall record each incident with type, source/location, timestamp or recording offset, score, review status, and evidence state.", "Must", "UC-REV-04", "Proposal §5"),
    ("FR-009", "The system shall store a representative evidence frame and an available surrounding clip for each incident.", "Must", "UC-REV-04", "Proposal §5"),
    ("FR-010", "The system shall list and filter incidents by type, date, location, and review status.", "Must", "UC-REV-04", "Proposal §5"),
    ("FR-011", "The system shall let authorized reviewers confirm or dismiss incidents and retain review history.", "Must", "UC-REV-05", "Proposal §5"),
    ("FR-012", "The system shall expose upload job progress, results, model version, cancellation, and explicit failure or uncertainty states.", "Must", "UC-REV-02", "Project design"),
    ("FR-013", "The system shall validate a use-case dataset before training and split by source group rather than random frame.", "Must", "UC-DEV-01", "Project design"),
    ("FR-014", "The system shall train each use case independently and save versioned weights, configuration, and a model card.", "Must", "UC-DEV-01", "Proposal §1, §5"),
    ("FR-015", "The system shall keep a trained version in evaluation mode until validation calibration and untouched-test qualification support activation.", "Must", "UC-DEV-02", "Project design"),
    ("FR-016", "The system shall display degraded model/source/worker status rather than report an unavailable analysis as safe.", "Must", "UC-REV-04", "Project design"),
    ("FR-017", "The system shall distinguish strong fire evidence from uncertain smoke and avoid treating person proximity alone as proof of tobacco smoke.", "Must", "UC-REV-02", "Proposal §1, §5"),
    ("FR-018", "The system shall classify an entrance check from ordered footage and mark occluded or incomplete procedures indeterminate.", "Must", "UC-REV-02", "Proposal §1, §3"),
    ("FR-019", "The system shall assign each incident a severity of critical or non-critical from an administrator-configurable policy and record the applied policy and threshold with the incident.", "Must", "UC-REV-06", "Project design"),
    ("FR-020", "The system shall email each critical alert to the configured dedicated safety recipient with alert type, location, time, score, severity and an authenticated incident link, recording any delivery failure.", "Must", "UC-REV-06", "Project design"),
    ("FR-021", "The system shall show each non-critical alert in the dashboard as a pop-up notification and in a notifications list with unread state and an incident link.", "Must", "UC-REV-06", "Project design"),
    ("FR-022", "The administrator shall be able to generate an end-of-day daily alerts report for a selected date, summarising alerts by type, severity, location and review status and offering a downloadable document.", "Should", "UC-ADM-01", "Project design"),
]

NFR = [
    ("NFR-001", "The configured sampling target shall be 5 frames/s per active source; shortfalls shall be reported.", "Inspect runtime configuration and recorded sampling counts", "Must"),
    ("NFR-002", "A completed test shall report processed frames, processing time, and model version.", "Inspect completed job JSON and UI", "Must"),
    ("NFR-003", "A model shall not be marked PASS without 50 positive and 50 negative alert opportunities and five independent test groups.", "Run qualification with insufficient evidence", "Must"),
    ("NFR-004", "Alert threshold calibration shall target precision ≥0.80 on validation footage and report recall at that threshold.", "Inspect qualification report", "Must"),
    ("NFR-005", "Incidents shall remain pending for human review; no model decision shall automatically confirm an incident.", "Inspect incident lifecycle", "Must"),
    ("NFR-006", "API routes exposing media, incidents, jobs, or configuration shall require an authenticated session.", "Unauthenticated endpoint checks", "Must"),
    ("NFR-007", "Production traffic shall use HTTPS, secure cookies, and server-side secrets supplied through environment variables.", "Deployment inspection", "Must"),
    ("NFR-008", "The worker shall resume a recoverable queued/running job without duplicate incidents after restart.", "Restart worker during fixture job", "Must"),
    ("NFR-009", "A processing failure shall leave a visible failed/paused state with an error reason.", "Fault-injection check", "Must"),
    ("NFR-010", "All recorded timestamps shall be stored in UTC; the UI shall use the selected location timezone.", "Timestamp round-trip check", "Must"),
    ("NFR-011", "Every model adapter shall load artifacts through a versioned card and configured model root, with no task-to-task training import.", "Static inspection and swap check", "Must"),
    ("NFR-012", "Training and inference shall run on CPU when CUDA is unavailable; CUDA choice shall be automatic when usable.", "CPU smoke and device-selection checks", "Must"),
    ("NFR-013", "A keyboard user shall be able to reach login, testing, filters, incident detail, and review controls.", "Keyboard walkthrough", "Should"),
    ("NFR-014", "Evidence and job media paths shall remain within the configured media root.", "Traversal and authorization checks", "Must"),
    ("NFR-015", "An email or dashboard notification failure shall not block incident persistence or review, and shall leave a visible retryable delivery state.", "Fault-inject the email provider and inspect incident and delivery state", "Must"),
]


def build_srs() -> None:
    doc = Document(INPUT / "FYP-I_SRS_Template.docx")
    p, t = doc.paragraphs, doc.tables
    common(doc, False)
    replacements = {
        10: "Version history is maintained in the table above.",
        12: "The supervisor, co-supervisor (if assigned), project team, and FYP evaluation committee receive this draft after review.",
        14: "Formal sign-off is pending; no signature or approval is claimed.",
        15: "Contents: 1 Introduction; 2 Overall Description; 3 Interfaces; 4 Functional Requirements; 5 Non-Functional Requirements; 6 Data; 7 Documentation; 8 Acceptance; 9 Traceability; References; Appendices.",
        18: "This SRS specifies the functional and measurable non-functional requirements of SafeSight for FYP-I. It is the basis for the companion SDS, implementation, verification, and later acceptance; it does not assert that untrained use cases already meet accuracy targets.",
        28: "The approved September 2026 proposal identifies inconsistent manual observation across industrial floors and entrances as the motivation for a modular, video-based safety monitor [1]. The system supports five behaviors using distinct model families and human review.",
        30: "Supervisors cannot continuously inspect every camera. Frame-level object predictions can flicker, small cigarettes can be occluded, and entrance checks require evidence over time. SafeSight groups temporal evidence into reviewable incidents rather than presenting a single-frame judgment as fact [1].",
        32: "SafeSight is a standalone software prototype. Safety staff use a browser; Supabase Auth supplies identities; hosted PostgreSQL stores metadata; a Flask API accepts media and serves results; a separate worker processes video and local media storage holds evidence. No enterprise or hardware installation is included.",
        35: "Major functions: authenticate staff; accept live or uploaded media; run independently selectable models; fuse temporal cues; log evidence and incident state; filter/review incidents; classify alert severity; email critical alerts and show non-critical dashboard notifications; produce an optional daily alerts report; validate/train/qualify replaceable models; expose operational health.",
        39: "In scope: five agreed use cases, software input adapters, dashboard testing and incident review, alert notification with critical-email escalation, optional daily alerts reporting, versioned model lifecycle, PostgreSQL metadata, and local evidence storage.",
        42: "Out of scope: PPE detection, hardware installation, access-control enforcement, enterprise integrations, automatic disciplinary decisions, and guaranteed detection of fully hidden activity.",
        45: "The goals are to deliver an independently testable pipeline for all five behaviors, preserve evidence and review history, make model quality failures visible, and route critical and non-critical alerts to the people who can act on them. Precision acceptance is at least 0.80 on validation footage; recall is reported at that operating point. Quantitative acceptance thresholds are defined in Section 5 and qualification reports.",
        51: "Windows 11 is the development target; Linux containers are supported for deployment. Chrome/Edge/Firefox browsers require a secure context for webcam access. CPU execution is mandatory; CUDA is optional. PostgreSQL 16-compatible Supabase hosting, outbound email delivery and internet access are required for hosted Auth/DB and critical alerts.",
        53: "The project uses Python 3.11, PyTorch, Ultralytics YOLO, MediaPipe, OpenCV, Flask, React/TypeScript, PostgreSQL and Docker. One worker is the initial deployment constraint. Media and credentials remain outside Git. AGPL-3.0 obligations for Ultralytics must be reviewed before nonacademic distribution.",
        57: "Assumptions: usable footage shows relevant people/zones; authorized reviewers can assess uncertain incidents; location configuration identifies entrance lines; a dedicated safety recipient and an email delivery service are available for critical alerts; all recordings used for evaluation have source provenance.",
        59: "Dependencies: Supabase Auth/PostgreSQL availability, local evidence disk, browser camera permission, an email delivery service, pretrained assets, and trained checkpoints. A missing dependency produces explicit degraded status.",
        62: "BR-01: An AI finding starts pending, never confirmed. BR-02: An entrance is verified only when all visible required steps occur in order; bag inspection applies only when a bag is present. BR-03: A failed or synthetic model is selectable only in explicit evaluation mode. BR-04: Alert severity routing never confirms an incident or replaces human review.",
        64: "Footage may contain identifiable workers; access and retention must follow institutional/host-site policy and applicable law. Collect consent or authorization for field recordings. Dataset rights and AGPL-3.0 notices must be retained. Scores are not proof of wrongdoing; human review is mandatory.",
        66: "Figure 1 depicts browser/reviewer, camera inputs, Supabase, and the worker. Interfaces use versioned REST/JSON and authenticated evidence access.",
        68: "The responsive web UI has login, overview, testing, sources, incident list/detail, review controls, pop-up notifications and a notifications list. An administrator can open a daily alerts report. The UI displays loading, empty, degraded, uncertain, and evaluation-only states; filter and review controls are keyboard reachable.",
        70: "No hardware integration is required. Supported input is browser camera (permissioned), optional host USB camera, configured RTSP, and uploaded images/videos.",
        73: "HTTPS REST/JSON connects browser to Flask. Browser camera frames use authenticated JPEG uploads; recordings use multipart upload. Frontend polls job and incident results at approximately two-second intervals. Worker accesses PostgreSQL and local media storage. Critical alerts leave the system through a configured SMTP or provider API email channel.",
        76: "1 Authentication and roles; 2 Inputs (upload, webcam, RTSP/USB); 3 Five-model inference and temporal fusion; 4 Incident/evidence review; 5 Training, qualification and model versions; 6 Health and recovery; 7 Alert notification and daily reporting. Each maps to FR-001–FR-022 and the use cases below.",
        82: "Figure 2: principal reviewer, administrator and developer use cases. Each listed use case is described in Section 4.3.",
        84: "Use cases below define actor, precondition, main flow, postcondition, and exception handling. All five detectors operate within UC-REV-02/03; UC-DEV-01/02 cover their independent lifecycle; UC-REV-06 and UC-ADM-01 cover alert routing and daily reporting.",
        100: "Each FR is mandatory unless its priority states otherwise. Trace references appear in Section 9.",
        103: "These are acceptance targets and verifiable system behaviors, not measured achievements. Model acceptance uses a precision target of at least 0.80 on validation footage; recall is reported at that operating point. Real-data model metrics require independently annotated held-out footage.",
        112: "Core data includes reviewer/role, location, source, upload job and sampled predictions, model version/card, incident and contributing predictions, evidence path/checksum/state, review history, worker state, alert policy/severity, notification delivery state, and daily-report snapshots. Images/videos and training datasets remain files outside PostgreSQL.",
        113: "Retention: no automatic incident-evidence deletion in the FYP prototype. An authorized operator controls retention and backups. Database backups and media backups are both needed; authenticated media access and path confinement protect recordings. Notification delivery records contain recipient addresses and follow the same access restrictions as incidents.",
        115: "Deliver a project README, Windows/Docker setup instructions, dataset READMEs, model-card and qualification instructions, reviewer walkthrough, alert-routing and daily-report instructions, API contract, and troubleshooting notes.",
        118: "Acceptance requires demonstrable input, processing, incident/evidence persistence, authenticated review, versioned model selection, transparent degraded states, severity routing, critical-email delivery state and dashboard notifications. The optional daily report must reconcile with incidents for its selected date. Each use case additionally needs its own real-data qualification; missing data or a failed quality gate remains explicitly unaccepted. Supervisor/committee approval is pending.",
        120: "Every FR and NFR appears in the matrix below, mapped to SDS section and planned test ID. Status Planned means no real-data quality is claimed.",
        122: "[1] SafeSight project team, ‘SafeSight - AI Powered Industrial Safety Monitoring,’ FYP proposal, FAST-NUCES Karachi, 18 Sep. 2026.",
        123: "[2] SafeSight project team, ‘SafeSight approved implementation plan,’ docs/PLAN.md, repository, 2026.",
        124: "[3] SafeSight project team, ‘OpenAPI contract,’ docs/openapi.json, repository, 2026.",
        125: "[4] Ultralytics, ‘Licensing,’ https://www.ultralytics.com/license (accessed 1 Dec. 2026).",
        127: "Administrative open item: the project code awaits official assignment. Real site footage, guard sequences, target-camera tests, and qualification recordings remain to be collected. Critical-email delivery, dashboard notifications and the optional daily report are v1.3 requirements but are not implemented in the current prototype. Supervisor sign-off is pending.",
    }
    for index, value in replacements.items(): put(p[index], value)
    for index, value in {19:"Supervisor; project team; FYP reviewers; future maintainers and testers.",20:"See definitions table: AP50, FYP, incident, model card, quality gate, source group, and SRS.",21:"FR and NFR IDs are unique; ‘shall’ marks mandatory behavior; Must/Should follows MoSCoW. All times use UTC in storage.",22:"Font and numbering follow the supplied FAST template.",23:"FR-###, NFR-###, UC-ROLE-## and TC-### identify requirements, use cases and tests.",24:"Priority is Must or Should for this FYP-I scope.",25:"A requirement uses a testable ‘shall’ statement.",36:"Upload an image/video and select model version(s).",37:"Review an incident and its evidence.",40:"Five independent model adapters and temporal inference.",41:"Authenticated testing and incident dashboard.",43:"PPE detection and enterprise integration are excluded.",46:"Process and report test footage for all five use cases.",47:"Qualify model versions against explicit held-out metrics.",55:"Source footage and labels must preserve provenance and independent split groups.",58:"The camera view makes the target behavior observable.",60:"Supabase service and local media disk remain available.",77:"1 Authentication; 2 Input; 3 Detection/fusion; 4 Review; 5 Model lifecycle; 6 Health; 7 Notification/reporting.",78:"2.1 Upload and model selection; 2.2 live browser stream; 2.3 configured camera.",79:"3.1 Five adapters; 3.2 temporal decisions; 3.3 uncertainty.",80:"4.1 Incident list/detail; 4.2 review history; 4.3 notifications; 5.1 training; 5.2 qualification; 7.1 daily report.",116:"Reviewer guide and setup/troubleshooting guide."}.items(): put(p[index],value)
    rows(t[3],[("Dr Usama Antuley","Supervisor","At submission"),("FYP evaluation committee","Evaluation","At submission"),("Project team","Authors","At submission")])
    rows(t[5],[("Dr Usama Antuley, supervisor","Review and approve requirements"),("Project team","Implementation and tests"),("Evaluation committee","Assess scope and evidence"),("Maintainer","Operate and update model lifecycle")])
    rows(t[6],[("SRS","Software Requirements Specification"),("SDS","Software Design Specification"),("AP50","Object-detection average precision at IoU 0.50"),("Model card","Versioned artifact metadata and compatibility contract"),("Quality gate","Evidence-based PASS/FAIL qualification policy"),("Source group","Video/scene/session kept within one dataset split")])
    diagram(t[7],["SAFETY REVIEWER / DEVELOPER", "          | HTTPS / JSON", "          v", "  [SafeSight React + Flask] ----> [Supabase Auth]", "          |                 ----> [Supabase PostgreSQL]", "          v", " [Single inference worker] <---- [Camera / upload]", "          |", "  [Versioned models + local evidence]"])
    rows(t[8],[("Safety staff","Review alerts and evidence","False alerts, privacy, clarity"),("Project team","Build, train, maintain","Reproducibility and testability"),("Host organization","Potential future deployment","Camera policy and data control")])
    rows(t[9],[("Reviewer","Authenticated staff member","Low/medium","Test footage; filter/review incidents"),("Administrator","Configures users and sources","Medium","Location/source setup; model status"),("Developer","Trains/qualifies models","High","Dataset validation and model versioning")])
    rows(t[10],[("BR-01","AI incident starts pending; reviewer decides confirmation/dismissal.","Project design"),("BR-02","Entrance verification follows ordered required steps.","Proposal §1"),("BR-03","Unqualified models require evaluation mode.","Project design")])
    rows(t[11],[("Supabase PostgreSQL","PostgreSQL-compatible","Incident/job metadata","SQL over TLS"),("Supabase Auth","Hosted Auth API","Reviewer identity","Auth tokens/session"),("Ultralytics / MediaPipe","Pinned Python dependencies","Object and pose inference","Local model artifacts")])
    diagram(t[12],["REVIEWER: (Login) -> (Upload/test) -> (View job) -> (Review incident)","                    \\-> (Start/stop webcam) -> (Inspect status)","DEVELOPER: (Validate data) -> (Train version) -> (Qualify version)","                \\-> (Select evaluation candidate)"])
    remove_table(t[13]); remove_table(t[14]); remove_table(t[15]); remove_table(t[16]); remove_table(t[17]); remove_table(t[18]); remove_table(t[19])
    cases = [
      ("UC-REV-01","Sign in","Reviewer","Active Supabase account; backend reachable","1. Reviewer submits credentials.\n2. Supabase Auth verifies them.\n3. Flask binds the local role and creates a session.\n4. Dashboard opens.","Authenticated session created.","Invalid/revoked credentials or Auth outage: show error; do not create session."),
      ("UC-REV-02","Test footage","Reviewer","Authenticated; media and selected model version available","1. Reviewer chooses image/video and model version.\n2. API validates media and saves a job snapshot.\n3. Worker processes sampled frames.\n4. Dashboard shows timeline and results.","Job status, predictions, and any incidents persist.","Invalid file rejected; missing model marked unavailable; cancellation or worker failure visible."),
      ("UC-REV-03","Monitor camera","Reviewer","Permission or trusted camera configuration available","1. Reviewer starts source and grants permission if needed.\n2. API accepts frames.\n3. Worker samples, infers and records results.\n4. Reviewer inspects health and stops source.","Frame observations and incidents persist.","Denied permission, disconnect or dropped frames: show health/unknown; no fabricated all-clear."),
      ("UC-REV-04","Browse incidents","Reviewer","Authenticated; incidents exist or empty state shown","1. Reviewer selects filters.\n2. API returns matching incidents.\n3. Reviewer opens detail.\n4. API serves authorized evidence and model contributions.","Selected incident and provenance are visible.","Missing evidence shows failed/pending state; unauthorized media request denied."),
      ("UC-REV-05","Review incident","Reviewer","Authenticated; incident exists","1. Reviewer examines evidence.\n2. Reviewer confirms or dismisses with optional notes.\n3. API stores a review event.\n4. Dashboard displays current status.","Review event and current status are stored.","Concurrent change or storage outage: show error and preserve prior review."),
      ("UC-DEV-01","Train model","Developer","Labeled images or ordered entrance clips with provenance","1. Developer validates the dataset.\n2. Tool splits by source group.\n3. Independent trainer runs.\n4. Developer inspects card and report.","Versioned artifact and honest validation report exist.","Invalid labels/leakage or OOM: stop or retry recoverably; do not claim PASS."),
      ("UC-DEV-02","Qualify model","Developer","Frozen checkpoint and independent labeled validation/test recordings","1. Developer supplies frozen checkpoint and event footage.\n2. Tool calibrates on validation.\n3. Tool evaluates untouched test.\n4. Developer inspects gate and may activate a qualified PASS.","PASS/FAIL evidence is stored; only qualified PASS can activate.","Insufficient support or failed target: retain evaluation-only version."),
      ("UC-REV-06","Receive alert notifications","Reviewer / Administrator","Authenticated; notification policy and recipient configured","1. System classifies an incident by the configured severity policy.\n2. A critical alert is emailed to the dedicated recipient and delivery is recorded.\n3. A non-critical alert appears as a dashboard pop-up and list entry.\n4. Reviewer opens the incident from the notification and acknowledges it.","Notification and delivery state are visible; the incident remains pending review.","Email provider unavailable: keep the incident, mark delivery failed and retry; the dashboard notification is still shown."),
      ("UC-ADM-01","Generate daily alerts report","Administrator","Authenticated administrator; incidents exist for the selected date","1. Administrator selects a date or requests the scheduled end-of-day report.\n2. System aggregates alerts by type, severity, location and review status.\n3. System displays the summary and offers a download.\n4. Administrator reviews or exports the report.","Report view and download are available; generation time and filters are recorded.","No alerts for the date: report states zero; generation failure shows an error and leaves incidents unchanged."),
    ]
    anchor=p[99]
    for ident,name,actor,pre,flow,post,alt in cases:
        insert_table(doc,anchor,("Field","Description"),[("Use case ID",ident),("Use case name",name),("Actor",actor),("Priority","Should" if ident=="UC-ADM-01" else "Must"),("Preconditions",pre),("Main scenario",flow),("Postconditions",post),("Alternate / exception",alt)])
    for index in range(85,99):
        remove_paragraph(p[index])
    rows(t[20],FR)
    srs_anchor = next(par for par in doc.paragraphs if par.text.strip().startswith("5.") and "Non-Functional" in par.text)
    insert_paragraph_before(srs_anchor, "4.5  Alert Routing and Reporting", "Heading 2")
    insert_paragraph_before(srs_anchor, "Incidents are classified by an administrator-configurable severity policy. The numeric boundary that makes an alert critical is a deployment decision and is not fixed by this SRS; the applied policy and threshold are stored with the incident for audit.")
    insert_paragraph_before(srs_anchor, "Critical alerts are emailed to one configured dedicated safety recipient, with optional additional recipients. The message carries alert type, location, time, score, severity and an authenticated link to the pending incident so the recipient can act without opening the dashboard. Non-critical alerts appear as a dashboard pop-up and in a notifications list with unread state. Routing never confirms an incident or replaces human review.")
    insert_paragraph_before(srs_anchor, "The administrator may generate an optional end-of-day daily alerts report for a selected date. It summarises alerts by type, severity, location and review status and is viewable and downloadable. These are FYP-I requirements; the current prototype does not yet implement email delivery, dashboard notifications or daily-report generation.")
    rows(t[21],NFR)
    for table_index, ids in [(22,["NFR-005"]),(23,["NFR-006","NFR-007","NFR-014"]),(24,["NFR-008","NFR-009","NFR-015"]),(25,["NFR-013"]),(26,["NFR-010","NFR-011","NFR-012"])]:
        rows(t[table_index],[entry for entry in NFR if entry[0] in ids])
    rows(t[27],[("User / Auth session","Reviewer and local role binding","user ID, supabase_id, role, session expiry"),("Location / Source","Camera or upload context","name, timezone, zone/line, health"),("Processing job / Job frame","Upload state and per-frame results","cursor, status, snapshot, predictions"),("Model version","Immutable model identity","slug, run ID, card hash, quality"),("Incident / Evidence","Alert and media reference","type, time, score, review status, checksum"),("Review","Human decision history","reviewer, decision, notes, time"),("Alert policy / severity","Configurable critical or non-critical classification","rule, threshold, recipient, channel"),("Notification delivery","Email and dashboard notification state","channel, recipient, sent/read state, error"),("Daily alerts report","End-of-day summary snapshot","date, counts by type/severity/location, generated time")])
    rows(t[28],[(ident,entry[1],"Inspection / unit / integration / user demo") for ident,entry in [(x[0],x) for x in FR+NFR]])
    rows(t[29],[(ident,entry[3] if ident.startswith('FR') else 'Cross-cutting',"SDS §5.2–5.6" if ident.startswith('FR') else "SDS §2, §5.6",f"TC-{ident}","Planned",entry[2] if ident.startswith('FR') else entry[3]) for ident,entry in [(x[0],x) for x in FR+NFR]])
    rows(t[30],[("1","Official project code pending","Project team","Before submission"),("2","Real footage and independent qualification for all five use cases pending","Project team","FYP-II"),("3","Critical-email delivery, dashboard notifications and the optional daily report are specified but not implemented","Project team","Before acceptance")])
    OUTPUT.mkdir(parents=True,exist_ok=True)
    polish(doc,"SRS")
    doc.save(OUTPUT/"SafeSight_FYP-I_SRS.docx")


def build_sds() -> None:
    doc=Document(INPUT/"FYP-I_SDS_Template.docx")
    p,t=doc.paragraphs,doc.tables
    common(doc,True)
    replacements={
      14:"Contents: 1 Introduction; 2 Design Considerations; 3 Architecture; 4 Strategy; 5 Detailed Design; 6 Traceability; 7 Tests; References; Appendices.",
      17:"This SDS maps SafeSight SRS v1.3 to components, interfaces, data structures and algorithms. It is the FYP-I design baseline for developers, reviewers, and test designers; section references point to the companion SRS.",
      19:"Supervisor, project team, FYP evaluation committee, and future maintainers.",
      21:"SafeSight ingests live or recorded footage, runs one model per agreed use case, combines temporal cues, and stores reviewable incidents. See SRS §2 for the problem and scope.",
      23:"This design covers SRS FR-001–FR-022 and NFR-001–NFR-015. Real-data model qualification, throughput measurement on target hardware, and site deployment require FYP-II evidence.",
      25:"Figure numbers follow this template. Components use Python module names where helpful. The related requirements baseline is SafeSight_FYP-I_SRS.docx v1.3; references [1]–[3] supply proposal and repository design.",
      27:"The architecture is implemented as separable UI, API, worker, model adapters and storage. Real-data coverage, site camera conditions, and qualification remain design risks, not assumed achievements.",
      29:"The worker uses a database-backed job queue and a single owner lock; uploaded files and evidence use configured local media roots. Hosted Supabase supplies Auth and PostgreSQL; browser webcam use requires HTTPS or localhost.",
      31:"Python 3.11, Flask REST, React/TypeScript, PyTorch/Ultralytics, MediaPipe, PostgreSQL migrations, and Windows/Linux portability constrain interfaces. The CPU path must remain functional; model files are selected by cards and configuration.",
      34:"Volatile areas include model quality, dataset label conventions, smoke-source ambiguity, Supabase availability, GPU throughput and camera geometry. Versioned adapters, provenance, explicit unknown states and per-location policy isolate these changes.",
      36:"Figure 1 partitions browser UI, Flask API, inference worker, independent model adapters, storage and external Auth/DB. The API owns request validation; the worker owns long-running inference.",
      38:"The browser sends authenticated requests to Flask. The API persists a job and immutable model snapshot; one worker claims a bounded chunk, decodes outside long transactions, runs selected adapters, fuses observations, writes incidents/evidence and progress. Errors yield visible job/model status.",
      41:"Presentation: React. Application: Flask routes plus inference/pipeline worker. Data access: SQLAlchemy/Alembic with PostgreSQL; local media for clips. Cross-layer communication is REST/JSON and durable database state, not direct UI-to-model calls.",
      44:"Figure 3 shows browser and optional camera, local/hosted API and worker, local media/models, and Supabase Auth/PostgreSQL. Containers are supported for API/worker; target hardware throughput is deployment-specific.",
      48:"Independent per-use-case checkpoints avoid a shared training head. Versioned cards preserve output class order and hashes. A worker lease/ownership lock prevents duplicate processing. Source-group splits prevent leakage; qualification is separate from image training. Exception states remain explicit.",
      54:"The entity tables below summarize persistence. UUID primary keys, foreign keys, indexed incident filters and migrations enforce consistency; uploaded media bytes are stored outside the database.",
      56:"Additional field definitions are in the SQLAlchemy schema and Alembic migrations. JSON snapshot fields are immutable per job; they record selected model version, thresholds and policy.",
      58:"Figure 5 shows principal components and their dependencies. A use-case adapter returns a timestamped Prediction; the temporal engine consumes normalized predictions, so one model file can be swapped without modifying the API or dashboard.",
      62:"Level 0 identifies reviewer, SafeSight and Supabase. Level 1 decomposes ingest, infer/fuse, persist and review, with PostgreSQL and media storage. Figures 6–7 show the flows.",
      66:"Figure 8 covers upload testing; Figures 8.1–8.6 cover the remaining major use cases. The adapter/engine boundary is reused across camera and upload input.",
      67:"Figure 8: Sequence diagram — upload and test footage",
      69:"Figure 9 covers a processing job. Queued becomes running on worker claim; it may complete, fail, pause for retry, or cancel. Worker restart resumes from committed cursor; unknown and evidence states are distinct from job completion.",
      70:"Figure 9: State transition diagram — processing job",
      72:"Activity: sample time-stamped frames; validate selected card/checksum; extract required context; infer selected models; associate people; apply N-of-M and duration rules; persist incident/evidence; update progress. This is detailed in §5.4.",
      74:"Body state uses MediaPipe pose landmarks and a PyTorch classifier trained on labeled images. Phone use, cigarette cues and fire/smoke use separate YOLO detectors trained on images. Entrance verification uses ordered clip/frame features with LSTM. Runtime samples approximately 5 FPS, associates detections with people, applies 3-of-5 smoking/phone and 2-of-3 fire persistence, and retains unknown on occlusion. Guard verification requires stop, frisk, applicable bag check, permission and crossing in order. Validation selects checkpoints; thresholds calibrate on labeled validation recordings at ≥0.80 precision; untouched test footage supplies final quality evidence. Missing support or failed metrics cannot produce PASS.",
      77:"Screens: login; overview/health; source setup; dedicated Testing workspace with footage/image/webcam and version selector; job timeline/progress; incident list/filter; incident detail/evidence/review; notifications list and pop-up; administrator daily-report view. Navigation and principal wireframes appear in Figures 10–11.",
      81:"The API is versioned under /api/v1. Table 25 lists main routes; docs/openapi.json is the machine-readable contract. Errors use consistent HTTP status/JSON; media routes require authorization and path confinement. Notification and daily-report routes are planned for the SRS v1.3 alert-routing scope.",
      83:"Supabase Auth verifies credentials; Flask creates a protected local reviewer session and binds a database role. API authorization gates jobs, incidents, source controls and evidence. CSRF/cookie settings, HTTPS, env-only secrets, MIME/size validation and safe media paths reduce exposure. Review history is append-only; database and media require separate backups. Only administrators may change severity policy or the critical-alert recipient; incident links in email require an authenticated session, and notification records are readable only by authorized reviewers.",
      85:"Table 26 maps every SRS requirement to a concrete design section and planned test. No requirement is omitted; measured quality and target-hardware acceptance remain pending.",
      87:"Use synthetic fixtures for contract/integration checks only. Verify each trainer’s independent command, split/leakage validation, card replacement, missing-model status, camera/upload lifecycle, job recovery/cancellation, auth boundaries, migrations, evidence access, severity routing, dashboard notification state, daily-report totals and browser review flow. Fault-inject the email provider to confirm the incident survives and delivery becomes retryably failed. Real held-out footage is required for precision, recall, delay and false-alert rate. Measure sustained sampling rate on identified hardware.",
      89:"[1] SafeSight project team, ‘SafeSight - AI Powered Industrial Safety Monitoring,’ FYP proposal, FAST-NUCES Karachi, 18 Sep. 2026.",
      90:"[2] SafeSight project team, ‘SafeSight FYP-I SRS,’ version 1.3, companion document, 5 Dec. 2026.",
      91:"[3] SafeSight project team, ‘SafeSight approved implementation plan,’ docs/PLAN.md, repository, 2026.",
      92:"[4] SafeSight project team, ‘OpenAPI contract,’ docs/openapi.json, repository, 2026.",
      94:"The API schema, model-card contract, migrations and per-use-case dataset READMEs in the repository supply implementation-level details. Project code, formal sign-off, real-data evaluation and the v1.3 alert-routing implementation remain open at this draft stage.",
    }
    for index,value in replacements.items():put(p[index],value)
    sds_anchor = next(par for par in doc.paragraphs if par.text.strip().startswith("5.5") and "Interface Design" in par.text)
    insert_paragraph_before(sds_anchor, "5.4.1  Alert routing and daily reporting", "Heading 3")
    insert_paragraph_before(sds_anchor, "The alert router is a planned application component that consumes incident events after temporal fusion. It evaluates an administrator-configurable severity policy, stores the applied policy with the incident, and dispatches a critical alert to the configured dedicated recipient through an email provider while publishing a non-critical alert to the dashboard. Each delivery attempt records channel, recipient, time and error, so a failed email remains visible and retryable without losing the incident.")
    insert_paragraph_before(sds_anchor, "The daily alerts report aggregates incidents for a selected date by type, severity, location and review status. An administrator generates it on demand or at a configured end-of-day time, and the result is available as a dashboard view and a downloadable document.")
    insert_paragraph_before(sds_anchor, "These are SRS v1.3 requirements, not current behaviour. The prototype does not yet implement email delivery, dashboard notifications or daily-report generation; the schema and route additions described below are planned and require their own migration and tests.")
    data_note = doc.add_paragraph("Alert severity policy, notification delivery and daily-report snapshots are planned records for SRS v1.3. They require new migrations; the current schema stores incidents and reviews only, so these features must not be described as implemented until that migration and its tests land.")
    p[56]._element.addnext(data_note._element)
    rows(t[2],[("Customer","FAST-NUCES FYP evaluation; no external client specified"),("Project","SafeSight — AI-Powered Industrial Safety Monitoring"),("Document","Software Design Specification"),("Document version","1.3"),("Related SRS version","1.3"),("Status","FYP-I draft; sign-off pending"),("Authors",TEAM)])
    rows(t[5],[("SDS","Software Design Specification"),("SRS","Software Requirements Specification"),("Adapter","Versioned model loader and prediction interface"),("Snapshot","Frozen per-job model and policy selection"),("Evidence","Authenticated incident frame or clip")])
    rows(t[6],[("Correctness","1","Source-group validation, immutable snapshots and explicit uncertainty"),("Maintainability","2","Five independent adapters and versioned cards"),("Security","3","Supabase Auth, local roles and authenticated media"),("Performance","4","Chunked inference, bounded queues, optional CUDA")])
    rows(t[7],[("Label quality / domain shift","High","Provenance, audit, held-out video qualification"),("Supabase or network outage","Medium","Visible errors and recoverable job state"),("GPU throughput / storage","High","CPU fallback, backpressure, resource monitoring"),("Model taxonomy drift","Medium","Card class mapping and compatibility validation")])
    diagram(t[8],["[Browser UI] --REST--> [Flask API] --jobs--> [PostgreSQL]", "     |                     |                  ^", "     | webcam / upload     |                  |", "     v                     v                  |", "[Local media] <------ [Single worker] --------+", "                         |  independent adapters", "                 [body][phone][smoking][guard][fire]", "[Supabase Auth] <------ [Flask authentication]"])
    rows(t[9],[("React UI","Testing, sources, incidents, reviews","/api/v1 REST"),("Flask API","Auth, validation, job/source control","JSON, multipart, SQL"),("Worker/pipeline","Decode, infer, temporal fusion, evidence","SQL job queue, model adapters"),("Model registry","Load cards/checksums/versioned weights","Prediction contract"),("Storage","Migrations, records, evidence paths","PostgreSQL and local filesystem")])
    diagram(t[10],["PRESENTATION: React/TypeScript", "             | HTTPS REST / JSON", "APPLICATION: Flask routes -> job queue <- Worker", "                                      |", "                      Registry -> adapters -> temporal engine", "                                      |", "DATA: SQLAlchemy/Alembic -> Supabase PostgreSQL", "      local media / versioned models (filesystem)"])
    diagram(t[11],["[Reviewer browser / camera]", "          | HTTPS", "          v", "[Host or Docker: React + Flask API + one worker]", "          |                    |", "     [local media/models]     [Supabase Auth + PostgreSQL]", "Optional RTSP/USB camera --> host ingestion adapter"])
    rows(t[12],[("Frontend","React, TypeScript, Vite","Pinned in package-lock.json","Responsive reviewer workflow"),("Backend/API","Python 3.11, Flask","Pinned in requirements.txt","REST and portable worker"),("Models","PyTorch, Ultralytics, MediaPipe","Pinned in requirements.txt","Independent model families"),("Database","PostgreSQL 16 compatible, SQLAlchemy, Alembic","Migration versioned","Transactional metadata"),("External service","Supabase Auth/PostgreSQL","Hosted service; version managed externally","Identity and SQL")])
    rows(t[13],[("Future extension / enhancement","Add an adapter/card and a context node; no change to ingestion contract."),("Reuse","Shared training/common helpers; Ultralytics AGPL-3.0 compliance must be checked."),("User interface paradigm","Responsive web navigation; reviewer actions and progress are explicit."),("Data management","PostgreSQL metadata; local authenticated media; immutable model artifacts."),("Concurrency and synchronization","One worker owner; short job claims; idempotent writes and lease recovery."),("Error handling","Failed/unknown states surfaced in API and UI; no missing-model all-clear.")])
    diagram(t[14],["User 1--* AuthSession; User 1--* Review", "Location 1--* Source; Source 1--* Job", "Job 1--* JobFrame; Job 1--* Incident", "Incident 1--* Evidence; Incident 1--* Prediction", "Incident 1--* Review; ModelVersion 1--* Prediction", "Worker 1--* RuntimeSnapshot (logical ownership)"])
    remove_table(t[15]); remove_table(t[16])
    from safesight.storage.schema import Base
    purpose={
      "users":"Reviewer identity and local role", "auth_sessions":"Backend-held Auth sessions",
      "login_attempts":"Shared login rate limiting", "locations":"Site policy and timezone",
      "sources":"Camera/upload configuration", "processing_jobs":"Durable recording processing",
      "job_frames":"Per-frame testing timeline", "frame_packets":"Browser camera packet queue",
      "model_versions":"Immutable model identity", "incidents":"Reviewable alert",
      "incident_predictions":"Contributing model results", "evidence":"Incident media reference",
      "incident_reviews":"Human decision history", "system_state":"Worker heartbeat",
      "runtime_snapshots":"Recoverable temporal inference state",
    }
    definitions={
      "id":"Primary record identifier", "username":"Reviewer login email", "supabase_id":"Hosted Auth subject",
      "user_id":"Owning local user", "reviewer_id":"User who reviewed the incident",
      "location_id":"Associated site location", "source_id":"Associated video source",
      "job_id":"Associated upload job", "incident_id":"Associated incident",
      "model_version_id":"Contributing model version", "slug":"Use-case identifier",
      "run_id":"Version identifier", "snapshot":"Frozen model and policy selection",
      "cursor":"Last committed recording offset, seconds", "duration":"Recording duration, seconds",
      "state":"Processing or media lifecycle state", "path":"Path relative to configured media root",
      "checksum":"Evidence SHA-256", "card_hash":"Model-card SHA-256",
      "artifact_hash":"Weights SHA-256", "quality":"Qualification or evaluation-only status",
      "predictions":"Predictions for a sampled frame", "unknown":"Reasons evidence is insufficient",
      "review_status":"Human review state", "decision":"Reviewer decision",
      "score":"Decision confidence", "start_offset":"Incident recording start offset",
      "end_offset":"Incident recording end offset", "start_at":"UTC event start if known",
      "end_at":"UTC event end if known", "event_key":"Stable per-source incident identity",
      "access_token":"Backend-held hosted Auth access token", "refresh_token":"Backend-held refresh token",
      "token_expires_at":"Hosted access-token expiry", "expires_at":"Session or rate-limit expiry",
      "role":"Local authorization role", "active":"Whether account or source is enabled",
      "kind":"Input or evidence type", "config":"Source connection and geometry settings",
      "enabled_models":"Enabled model slugs", "generation":"Source restart generation",
      "sequence":"Browser frame sequence number", "timestamp":"Frame/video offset",
      "captured_at":"Absolute capture time if supplied", "created_at":"UTC creation time",
      "lease_until":"Worker claim expiry", "worker_id":"Worker owning job",
      "error":"Failure reason", "cancel_requested":"User cancellation flag",
      "processing_seconds":"Accumulated processing duration", "processed_frames":"Committed sampled frames",
      "name":"Human-readable name", "timezone":"Location display timezone",
      "policies":"Location-specific behavior rules", "health":"Current source health",
      "track_id":"Associated person track", "subtype":"Behavior-specific incident subtype",
      "uncertain":"Ambiguous-source indicator", "evaluation_only":"Unqualified-model indicator",
      "details":"Structured detection and decision evidence", "notes":"Review note",
      "value":"Serialized worker status", "updated_at":"Latest heartbeat time",
      "fingerprint":"Snapshot identity hash", "payload":"Serialized recovery state",
    }
    for entity in Base.metadata.sorted_tables:
      heading=doc.add_paragraph(f"Entity: {entity.name} — {purpose[entity.name]}")
      heading.style="Heading 4" if "Heading 4" in doc.styles else "Normal"
      p[57]._element.addprevious(heading._element)
      attributes=[]
      for column in entity.columns:
        key="PK" if column.primary_key else ""
        if column.foreign_keys:
          key+=("; " if key else "")+"FK "+", ".join(fk.target_fullname for fk in column.foreign_keys)
        default=("Application-assigned" if callable(column.default.arg) else str(column.default.arg)) if column.default is not None else "None"
        attributes.append((column.name,definitions.get(column.name,entity.name+" "+column.name.replace("_"," ")),str(column.type),"Yes" if column.nullable else "No",default,key or "—"))
      insert_table(doc,p[57],("Column","Description","Type","Nullable","Default","Key"),attributes)
    diagram(t[17],["Source -> Job -> JobFrame", "   |        |", "   v        v", "Location   Incident -> Evidence -> Review", "             |", "         ModelVersion", "Registry -> Adapter -> Prediction -> TemporalEngine"])
    rows(t[18],[("Registry / ModelCard","Validate artifact and select version","load, activate, status"),("YoloAdapter / PoseAdapter / GuardAdapter","Normalize model output","predict, predict_batch"),("TemporalEngine","Associate cues and suppress flicker","observe, candidates"),("Worker / Job processor","Claim chunks and persist progress","tick_job, process_job"),("Flask routes","Auth, upload, incidents, evidence","/api/v1 endpoints"),("Alert router (planned)","Severity policy, email dispatch and dashboard notification state","Incident events, SMTP/provider API, notification records")])
    diagram(t[19],["[Reviewer] --media/control--> [SafeSight] --identity--> [Supabase Auth]", "[SafeSight] --metadata--> [PostgreSQL]", "[SafeSight] --incidents/evidence/status--> [Reviewer]"])
    diagram(t[20],["1 Ingest media -> D1 media spool + D2 Job", "2 Load card -> D3 Model versions", "3 Decode + infer -> D4 JobFrame", "4 Fuse temporal cues -> D5 Incident + Evidence", "5 Review/filter -> D6 Review history -> Reviewer"])
    diagram(t[21],["Reviewer -> Flask: upload(file, versions)", "Flask -> DB: create Job(snapshot)", "Worker -> DB: claim Job", "Worker -> Registry: load(cards, hashes)", "Worker -> Media: decode(sampled frames)", "Worker -> Engine: infer + temporal decisions", "Worker -> DB/Media: commit progress, incidents, evidence", "Reviewer -> Flask: GET results(job_id)"])
    sequences=[
      ("Figure 8.1: Sign-in sequence — UC-REV-01",["Reviewer -> Flask: login(email, password)","Flask -> Supabase Auth: authenticate(credentials)","Supabase Auth -> Flask: verified identity/tokens", "Flask -> PostgreSQL: bind user role; create local session", "Flask -> Reviewer: session cookie or error"]),
      ("Figure 8.2: Live camera sequence — UC-REV-03",["Reviewer -> Browser: grant permission/start source", "Browser -> Flask: frames(sequence, JPEG, timestamp)", "Flask -> PostgreSQL/media: queue bounded packet", "Worker -> Registry/Engine: infer and fuse", "Worker -> PostgreSQL/media: incident and evidence", "Reviewer -> Flask: poll health/incidents"]),
      ("Figure 8.3: Browse incidents sequence — UC-REV-04",["Reviewer -> Flask: list incidents(filters, page)", "Flask -> PostgreSQL: query indexed incidents", "Flask -> Reviewer: incident page", "Reviewer -> Flask: detail(incident_id)", "Flask -> PostgreSQL/media: read contributions/evidence", "Flask -> Reviewer: authorized detail/media"]),
      ("Figure 8.4: Review incident sequence — UC-REV-05",["Reviewer -> Flask: review(incident_id, decision, notes)", "Flask -> PostgreSQL: validate role and incident", "Flask -> PostgreSQL: append review; update status", "Flask -> Reviewer: review result or error"]),
      ("Figure 8.5: Train model sequence — UC-DEV-01",["Developer -> Validator: validate(dataset, slug)", "Validator -> Developer: provenance/label report", "Developer -> Trainer: train(config, seed)", "Trainer -> Splitter: assign source groups", "Trainer -> Model store: weights, card, validation report"]),
      ("Figure 8.6: Qualify model sequence — UC-DEV-02",["Developer -> Qualification tool: candidate + event recordings", "Tool -> Registry: load immutable version", "Tool -> Validation footage: calibrate thresholds", "Tool -> Untouched test footage: evaluate alerts", "Tool -> Model store: attestation PASS/FAIL", "Developer -> Activation tool: activate qualified PASS only"]),
    ]
    for sequence_index,(caption,lines) in enumerate(sequences,1):
      paragraph=doc.add_paragraph(caption)
      p[68]._element.addprevious(paragraph._element)
      path=OUTPUT/"diagrams"/f"sequence_{sequence_index:02d}.png"
      if not path.is_file():
        raise FileNotFoundError(f"Export the editable diagram before building Word: {path}")
      table=doc.add_table(rows=1,cols=1)
      p[68]._element.addprevious(table._element)
      table.cell(0,0).paragraphs[0].add_run().add_picture(str(path),width=Inches(6.0))
    diagram(t[22],["QUEUED -> RUNNING -> COMPLETED", "    |         |  \\-> PAUSED -> RUNNING", "    |         |  \\-> FAILED", "    \\--------\\----> CANCELLED", "A terminal state does not change without a new job."])
    diagram(t[23],["Login -> Overview -> Testing -> Job timeline", "                     |              |", "                     v              v", "                Sources        Incident detail -> Review", "                     \\----------> Incident filters"])
    diagram(t[24],["TESTING: [Upload | Image | Webcam] [Model/version] [Start]", "         [Job status  progress bar  fps  Cancel]", "         [Video seek bar / boxes] [Detection timeline]", "INCIDENTS: [Type] [Date] [Location] [Status]", "           [Evidence] [Model contributions] [Confirm/Dismiss]"])
    api=[("POST","/auth/login","credentials","session / error","Public"),("GET","/auth/me","session","identity + role","Yes"),("POST","/uploads","media, versions","job ID / error","Yes"),("GET","/jobs/{id}/results","cursor","progress, predictions, incidents","Yes"),("POST","/jobs/{id}/cancel","job ID","cancel state","Yes"),("POST","/sources/{id}/frames","JPEG, sequence","accepted / backpressure","Yes"),("GET","/incidents","filters, page","incident page","Yes"),("POST","/incidents/{id}/review","decision, notes","updated status","Yes"),("GET","/evidence/{id}","evidence ID","authorized media","Yes"),("GET","/models/versions","none","version list/quality","Yes"),("PUT","/settings/alerts","severity rules, recipient","updated policy","Admin"),("GET","/notifications","state, page","notification page","Yes"),("POST","/notifications/{id}/ack","notification ID","acknowledged state","Yes"),("POST","/reports/daily","date, format","report view / download","Admin")]
    rows(t[25],api)
    mapping=[]
    for entry in FR:
      rid=entry[0]
      component=("Auth" if rid=="FR-001" else "Testing/API/Worker" if rid in {"FR-002","FR-003","FR-004","FR-012"} else "Model registry/TemporalEngine" if rid in {"FR-005","FR-006","FR-007","FR-017","FR-018"} else "Incident storage/API" if rid in {"FR-008","FR-009","FR-010","FR-011","FR-016"} else "Alert routing (planned)" if rid in {"FR-019","FR-020","FR-021"} else "Reporting (planned)" if rid=="FR-022" else "Training/Qualification")
      mapping.append((rid,entry[3],component,"§5.2–5.6",f"TC-{rid}"))
    for entry in NFR:
      mapping.append((entry[0],"Cross-cutting","Worker/Storage/Security/Model lifecycle","§2; §5.4–5.6",f"TC-{entry[0]}"))
    rows(t[26],mapping)
    OUTPUT.mkdir(parents=True,exist_ok=True)
    polish(doc,"SDS")
    doc.save(OUTPUT/"SafeSight_FYP-I_SDS.docx")


if __name__=="__main__":
    if not all((INPUT/name).is_file() for name in ("FYP-I_SRS_Template.docx","FYP-I_SDS_Template.docx")):
        raise SystemExit("Both supplied FAST FYP-I templates must be present in Downloads")
    build_srs()
    build_sds()
    print("Created",OUTPUT/"SafeSight_FYP-I_SRS.docx",OUTPUT/"SafeSight_FYP-I_SDS.docx")
