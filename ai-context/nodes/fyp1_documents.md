---
id: fyp1_documents
type: feature
status: implemented
links: [architecture, api, schema, training, inference, dashboard]
---
# FYP-I SRS and SDS

## What and why

The documents under `docs/fyp1/` express the five-use-case project as a testable SRS and
an SDS tied to those requirement IDs. They use the supplied FAST templates and the
September 2026 proposal as inputs. The proposal is historical context; repository design
and current model lifecycle govern technical details. Version 1.3 sets the model acceptance
precision target to at least 0.80 and adds FR-019–FR-022, NFR-015, UC-REV-06 and UC-ADM-01
for severity routing, critical-alert email, non-critical dashboard notifications and an
optional administrator daily alerts report.

## How and inputs/outputs

`tools/build_fyp1_documents.py` reads the two Word templates from the author's Downloads
folder and writes `SafeSight_FYP-I_SRS.docx` and `SafeSight_FYP-I_SDS.docx`. The generator
requires `python-docx`. The FAST templates are external inputs and are not stored in the
repository, so the generator cannot rebuild the documents where they are absent; the
checked-in `.docx` files are the current v1.3 artifacts. `tools/build_fyp1_diagrams.py`
creates editable Diagram Design HTML/SVG sources using the SafeSight frontend palette. The
Diagram Design plugin exports PNG files embedded in the Word documents and saved under
`docs/fyp1/diagrams/`.

`tools/build_fyp1_report.py` fills the supplied FYP-I final-report template and writes
`docs/SafeSight_FYP-I_Final_Report.docx`. It reuses the exported SRS/SDS diagrams, draws
the Gantt chart with Pillow, restores the FAST-NUCES cover mark from
`docs/fyp1/assets/fast_logo.png`, and records only verified software behaviour. The report
describes the cigarette-smoking branch as YOLO26 and the fire/smoke branch as YOLO11. FYP-I
covers the platform plus those two use cases; the other three use cases are reported as
FYP-II work. The table of contents and figure/table lists carry static page numbers read
from a LibreOffice render, so Word is not required to populate them.

## Gotchas

Dr Usama Antuley is the supervisor; the co-supervisor field remains blank. Project code and
formal signature remain pending. Real-data model quality is a proposed acceptance criterion, not a claim of
completed validation. Changes to SRS requirement IDs must be reflected in the SDS matrix.

The v1.3 alert-routing and daily-report requirements are design intent only: no email
delivery, notification persistence, notification endpoints or report generation exists in the
prototype. Do not describe them as implemented until a migration, API routes, delivery tests
and the corresponding context nodes land. The SRS and SDS state this limitation explicitly.

The report describes the cigarette-smoking branch as YOLO26 at the project team's direction,
while `training/cigarette_smoking/config.yaml` still specifies `yolo11s` and the pinned
Ultralytics 8.3.200 does not ship YOLO26 weights. Align the recipe and dependency before the
next real training run so the implementation matches the report.

The report's TOC and figure/table lists are static and carry page numbers from a LibreOffice
render; regenerate with LibreOffice installed rather than relying on Word field updates.
