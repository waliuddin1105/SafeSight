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
and current model lifecycle govern technical details.

## How and inputs/outputs

`tools/build_fyp1_documents.py` reads the two Word templates from the author's Downloads
folder and writes `SafeSight_FYP-I_SRS.docx` and `SafeSight_FYP-I_SDS.docx`. The generator
requires `python-docx`. `tools/build_fyp1_diagrams.py` creates editable Diagram Design
HTML/SVG sources using the SafeSight frontend palette. The Diagram Design plugin exports
PNG files embedded in the Word documents and saved under `docs/fyp1/diagrams/`.

## Gotchas

Dr Usama Antuley is the supervisor; the co-supervisor field remains blank. Project code and
formal signature remain pending. Real-data model quality is a proposed acceptance criterion, not a claim of
completed validation. Changes to SRS requirement IDs must be reflected in the SDS matrix.
