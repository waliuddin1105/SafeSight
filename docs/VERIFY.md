# M0-M7 verification record

## Imported cigarette P2 candidate (2026-12-04)

- Copied the user-provided 127,264,437-byte checkpoint into
  `models/cigarette_smoking/versions/imported-cigarette-p2-v2/`; its copied SHA-256
  matches the source and the model card. Git marks the weight for LFS.
- Ultralytics 8.3.200 loaded the YOLO26m-P2 detector and reported raw classes in ID
  order: Cigarette, Person, Smoke, Vape. The card maps the first three to SafeSight
  labels and ignores Vape; no accuracy or threshold metrics were supplied.
- Eight focused model-contract tests pass, including ID-order mismatch rejection and
  ignored-class filtering. The actual checkpoint passed evaluation-mode registry
  validation, adapter activation on CPU, a blank-frame inference call, and the
  upload snapshot path. The context graph passes its check.
- This establishes software compatibility only. Smoking event precision, recall,
  cigarette-smoke source attribution, target-GPU speed, and production qualification
  remain unverified. The checkpoint has no lighter output for hidden-cigarette cues.

## Curated fire/smoke training recipe (2026-11-25)

- Both fire/smoke configs select `datasets/fire_smoke_curated`, 50 maximum epochs and
  early-stopping patience 8. No trainer or optimizer was executed.
- A direct temporary-dataset check passed for deterministic split materialization and
  generated zero timestamps on still-image records that omit timing. Changed Python files
  compile, release contracts pass, and the context graph is current.
- The available Python environments do not contain pytest or Ruff, so those two development
  gates were not rerun. The user confirmed the curated images had already been verified.
- Pre-epoch dataset work now reports periodic progress for inventory, hashing, staging,
  sealing and per-image validation. A direct fixture run exercises these messages without
  running a trainer.

## 2026-11-21 multi-input testing lab

- Added a separate responsive Testing Lab page with recorded-footage, browser-webcam and
  still-image modes plus compatible model/version selection.
- Still images execute as one-frame pinned worker jobs; webcam start accepts a validated
  per-session model selection. Footage/image uploads reuse an automatically created neutral
  Testing Lab source, so the UI requires no configured upload source. No inference was moved into Flask.
- Verified 57 unit tests, 17 integration tests with the two documented SQLite-only concurrency
  checks deselected, three targeted image/webcam/pinned-job integration checks, frontend
  production build, six API response tests, OpenAPI generation and context graph integrity.
- A real local browser/Supabase session reached the Testing Lab and displayed all three modes;
  the authenticated versions API returned the installed fire/smoke evaluation card. No model
  training or real-data accuracy evaluation was run.

## Empty API response recovery

Six frontend response tests pass for empty proxy failures, HTML gateway errors, JSON errors, 401 expiry, 204/empty-200 handling and network/abort errors. TypeScript/Vite build passes. The backend was stopped while Vite was serving; it was restarted. The user confirmed successful sign-in through Vite after its proxy was changed to preserve the browser-facing Host. Login re-fetches CSRF after backend restart; origin and CSRF checks remain enabled.

## Approved P1-P8 improvement verification

2026-11-12: 72 Python tests pass (55 unit, 17 PostgreSQL integration). Four browser
workflows pass: sign-in/filter/permission denial, capture reconnect, incident review,
and a real fixture recording through the worker with selected-model playback/history.
The original three and added recording workflow were verified across browser runs.
TypeScript/Vite production build, Ruff, OpenAPI stale-contract check, release contracts
and context graph pass. No train.py, optimizer step or model fitting was executed.

Added checks cover image-only training readiness, duplicate-stem staging, disk-backed
features, exact accumulation weighting, checkpoint/RNG restoration with inert state
objects, failure galleries, pinned-card replacement, queued/running cancellation,
shared atomic rate limits, concurrent refresh, disk-shortfall HTTP 507, lost ownership,
annotation-backed event matching and bounded native input using a generated video.

Local migration 0003 -> 0004 -> 0003 -> 0004 passes. Hosted Supabase is at 0004 and
all application tables exist. The requested confirmed default admin was created with
a generated password stored only in ignored artifacts/private/admin-credentials.json.
Real Supabase login, forced refresh, admin permission, protected reads and logout pass;
real browser login/logout also pass. No password, token or admin key was printed.

Synthetic inference benchmark: Windows, AMD64 Family 23 Model 113 Stepping 0,
12 logical CPUs, ~8.5 GB RAM, Python 3.11.14 and PyTorch 2.7.1+cpu. Ten blank 640x480
frames with smaller untrained fixtures measured ~9.36 FPS average and ~0.280 seconds
p95 per-frame latency. This excludes real camera conditions, cloud-DB pipeline cost
and full entrance observation-window behavior. It is not model accuracy, target-GPU
performance or production throughput evidence. Full JSON is artifacts/reports/benchmark.json.

Docker is unavailable locally. CI now includes image build, Compose startup/restart
and media-volume persistence, but remote CI has not been executed in this session.
Real training, real-data accuracy/qualification, hardware cameras, GPU throughput and
backup restoration remain unverified. Existing instruction against running trainers
remains in force. Synthetic model cards remain FAIL/evaluation-only.


## Supabase database and authentication verification

2026-11-12: 49 unit tests and nine PostgreSQL integration tests pass (58 total).
Three browser acceptance tests pass using an explicit fake Supabase HTTP boundary.
TypeScript/Vite production build, Ruff, context graph and release contracts pass.
Local PostgreSQL migration 0002 -> 0003 -> 0002 -> 0003 passes; old password hashes
cannot be restored by downgrade. No authentication test calls a real password grant.
Tests cover refresh, serialized session handling, provider rejection/outage, preserving
rotated tokens after identity-check outage, logout, disabled/unprovisioned profiles,
reviewer permissions, CSRF, and existing camera/upload/incident/evidence flows.

Hosted Supabase migrations were applied through 0003. Read-only checks confirm TLS
to the pooler, absence of password_hash, session-table RLS, anonymous rejection and
live application health. No SafeSight profiles are provisioned; a real invited user
login/refresh/logout remains unverified. Public signup settings were not changed.
SECRET_KEY remains required for opaque signed cookies. No tokens or secrets were
printed. No training ran; Docker runtime and physical cameras remain unverified.


## Config and model-sharing cleanup verification

2026-11-12: all 49 unit tests pass, including two model-transfer integrity tests
using inert synthetic bytes. Transfer tests verify round-trip, checksum rejection,
conflicting-version preservation and no implicit activation. Colocated training
configs pass release contracts, all code passes Ruff, and the context graph passes.
No training was run. Existing runtime packages and CI were retained. Root generated
Ultralytics settings and empty legacy split directories were removed; no user media
or weights were removed. Real trained-model transfer, shared-drive access and HTTPS
download have not been verified. PostgreSQL/browser integration was not rerun for
this tooling/configuration change.

## Runtime splits and backend refactor verification

2026-11-12: all 49 unit/integration tests pass against PostgreSQL 16. Includes
five runtime-split tests: deterministic group assignments, original preservation,
tamper rejection, legacy compatibility, and actual validator round-trip with synthetic
images/labels/event videos. API tests cover authentication, capture, incidents, evidence,
reviews and upload-worker processing after blueprint extraction. The SQLite fallback
worker test encountered database locking; the supported PostgreSQL run passes.
Ruff, context graph and release contracts pass. No training entrypoint was run.
Real-data split distributions and model quality remain unverified.


## Portable dataset preparation verification

Added 2026-11-12: 18 acquisition/preparation tests pass, and all 42 unit tests pass.
Checks use tiny synthetic ZIP/TAR archives and a local HTTP server: resumable/cached
downloads, checksums, disk-space rejection, safe extraction, interrupted extraction,
preservation of existing data, explicit annotation gaps, and native-bundle installation.
Native-install boundary tests explicitly mock dataset validation; the validator's own
behavior is covered separately by the existing dataset unit tests.
Ruff, release contracts and the context graph check pass. The CLI source preview passes.
No public dataset download, provider-authentication flow or training was executed.
Cross-platform support is implemented with portable Python paths; execution was verified
on Windows only. These checks establish software behavior, not model accuracy.

Completion pass: 2026-11-12. Windows 11, Python 3.11.14, CPU PyTorch 2.7.1.
No training entrypoint or optimizer was executed in this pass.

## Verified

- 88 Python tests pass, including read-only dataset checks, malformed labels/media,
  provenance leakage, minimum calibration support, object-size AP, temporal gaps and
  N-of-M behavior, joint prediction replay, crop consistency, artifact replacement,
  checksum rejection and non-executable recovery serialization.
- PostgreSQL 16 integration tests pass for authentication/CSRF, browser frame ordering,
  incident persistence, JPEG/MP4 evidence, filtering and append-only reviews.
- Worker restart tests recover pending evidence and resume a partly processed uploaded
  recording with its cursor and source-local context.
- Independent root and training-only environments pass standard pip dependency checks.
  Their initial fresh installations and import/CPU operations were verified previously;
  the requirement files did not change in this pass.
- Fresh PostgreSQL migration upgrade/downgrade/upgrade includes migration 0002.
- React TypeScript production build and npm audit pass (zero reported vulnerabilities).
- Browser checks cover sign-in/out, filtering, permission denial, successful simulated
  camera capture/reconnect, and review/history UI. Review UI uses an explicit browser
  fixture; real review persistence is covered separately by PostgreSQL tests.
- Ruff passes. The context graph passes reachability/link checks. check_release.py
  verifies dependency pin consistency, five independent entrypoints and Compose structure.

## Explicit limits

- Updated training execution, interrupted optimizer resume, and --smoke training runs
  were intentionally not executed under the user's instruction. Training code is
  covered by syntax, isolation, preprocessing and metric contract checks.
- Inference fixtures are untrained detector weights and fixed classifier logits. They
  carry synthetic/FAIL cards and do not establish real safety metrics.
- No real datasets exist in this checkout. Real accuracy, alert quality PASS, hidden
  cigarette recall and the joint fusion quality gate have not been measured.
- Physical USB/RTSP cameras and real-camera throughput remain unverified.
- Docker is unavailable on this host. Image/Compose source contracts are checked; image
  build, container startup and restart/persistence need a Docker-capable host. CI includes
  an image build and non-training checks, but CI has not been run remotely in this session.
- M8 is outside this requested pass.

## Detection box deduplication

2026-11-21: YOLO runtime output now uses class-aware NMS plus containment-aware
deduplication. Unit coverage verifies that lower-confidence same-class overlapping and
nested boxes are removed, spatially separate boxes remain, and legitimate fire/smoke
cross-class overlap is preserved. This is output cleanup only; it does not establish or
change measured model accuracy. No training entrypoint was run.

## Recovery behavior

The initial volatile-window limitation is superseded by ADR 0003. PostgreSQL snapshots
commit engine/sequence state and references to immutable media blocks under MEDIA_ROOT.
Blocks are checksum verified and obsolete windows are collected. Pending evidence
survives a matching worker restart. Changed model/policy context or missing/corrupt
recovery media is explicitly rejected rather than used to fabricate evidence.

## Uploaded-video batching (2026-11-22)

An eight-frame bounded upload chunk now batches YOLO predictions, including smoking
person crops, before ordered temporal processing. Frame results, cursor, incidents,
and one recovery snapshot commit together. A failed chunk commit restores the last
snapshot and retries from the committed cursor up to three times. Clip encoding uses
a single bounded background worker and retains pending recovery state until done.
Focused worker/model tests, recording chunk integration, and browser incident/evidence
recovery passed (16 tests); Ruff and the context graph passed. No training was run.

On 2026-11-22, the installed fire/smoke evaluation artifact processed 24 blank 640x480
frames in batches of eight on CUDA (`torch 2.7.1+cu126`) at 19.68 FPS. Sampled GPU
compute utilization averaged 8%, peaked at 32%, and used at most 1629 MiB. This exceeds
the configured 5 FPS sampling target for this synthetic input only; it does not measure
camera decoding, evidence workloads, real scenes, alert quality or accuracy. Five warm
`SELECT 1` calls to the configured hosted PostgreSQL connection averaged 295.1 ms
(233.7-507.7 ms), supporting the decision to consolidate polling and chunk writes.
One PostgreSQL advisory-lock connection-loss test is skipped when the disposable test
database uses SQLite; the production-only ownership path remains covered on PostgreSQL.

## Pre-training model contract foundation (2026-11-22)

The consolidated non-training pass reports 91 Python tests passed and one PostgreSQL-only
advisory-lock test skipped under SQLite. Ruff, TypeScript/Vite production build, OpenAPI,
context graph, and release contracts pass. Focused checks cover immutable schema-v2 model
cards, qualification/deployment hash binding, v1 compatibility, isolated inference fixtures,
detector inference/display floors, pinned image/video jobs, and verified versus unverified
entrance crossings. No trainer, optimizer, qualification dataset, or accuracy evaluation ran.
