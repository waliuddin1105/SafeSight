# SafeSight FYP-I submission drafts

- `SafeSight_FYP-I_SRS.docx`: requirements baseline using the supplied FAST SRS template.
- `SafeSight_FYP-I_SDS.docx`: design baseline using the supplied FAST SDS template.

The documents are dated 2 December 2026 and identify Dr Usama Antuley as supervisor.
The co-supervisor field is blank. The official project code and formal sign-off remain pending.
Obtain the required signature before submission.
In Word, select all and update fields (`Ctrl+A`, `F9`) before exporting the final PDF.

The SRS quality targets are acceptance criteria; they do not assert that real-data model
quality, target-hardware throughput or a site installation has been verified. The proposal
is the source for the project team and scope; current repository contracts supply the
implementation design.

Each figure has an editable Diagram Design HTML/SVG source under `diagrams/` and a
PNG exported from that source for Word. The diagrams use SafeSight's frontend palette.
The generator formats headings, tables, captions, margins and footers consistently.

To regenerate from the two templates in `C:\Users\saadz\Downloads`:

```powershell
python -m pip install python-docx==1.2.0 Pillow==11.3.0
python tools/build_fyp1_diagrams.py
# Export each diagrams/*.html to the same basename with .png using the
# Diagram Design plugin's scripts/export_png.py at scale 2.
python tools/build_fyp1_documents.py
```
