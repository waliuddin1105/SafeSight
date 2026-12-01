# SafeSight FYP-I submission drafts

- `SafeSight_FYP-I_SRS.docx`: requirements baseline using the supplied FAST SRS template.
- `SafeSight_FYP-I_SDS.docx`: design baseline using the supplied FAST SDS template.

The documents are dated 1 December 2026. The project code, supervisor and co-supervisor
names, and formal sign-off are marked pending because those details were not provided.
Replace them with official information and obtain the required signatures before submission.
In Word, select all and update fields (`Ctrl+A`, `F9`) before exporting the final PDF.

The SRS quality targets are acceptance criteria; they do not assert that real-data model
quality, target-hardware throughput or a site installation has been verified. The proposal
is the source for the project team and scope; current repository contracts supply the
implementation design.

To regenerate from the two templates in `C:\Users\saadz\Downloads`:

```powershell
python -m pip install python-docx==1.2.0
python tools/build_fyp1_documents.py
```
