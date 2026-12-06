# SafeSight System Quick Guide

This guide covers the runtime path only: the main API groups, video processing, jobs, the worker, and the database records.

## 1. System at a glance

`Browser webcam / USB / RTSP / upload → Flask API → PostgreSQL + media spool → worker → independent model adapters → temporal/fusion rules → incidents/evidence → API → React dashboard`

Each use case has its own model adapter. The runtime can select a model version without changing pipeline code.

## 2. API map

| API group | Used for | Main result |
|---|---|---|
| `/api/v1/auth/*` | Login, logout, and current-user checks | Authenticated browser session |
| `/api/v1/uploads` | Submit an image or recording for testing | Creates a queued processing job |
| `/api/v1/jobs`, `/api/v1/jobs/{id}` | List jobs and read progress/state | Durable job history and status |
| `/api/v1/jobs/{id}/cancel` | Stop queued or running work | Cancellation request/state |
| `/api/v1/jobs/{id}/video` | Play or seek the uploaded recording | Authenticated media stream |
| `/api/v1/jobs/{id}/results` and `/predictions` | Read timeline frames, incidents, and metrics | Incremental test results; metrics only when compatible ground truth exists |
| `/api/v1/sources/*` | Configure locations/sources and start/stop live capture | Source health and accepted browser frames |
| `/api/v1/incidents/*`, `/api/v1/evidence/*` | Review production incidents and evidence | Filtered incidents, media, and review decisions |
| `/api/v1/models/*`, `/api/v1/health/*` | Inspect model readiness and service health | Active/available versions and readiness diagnostics |

## 3. How a clip reaches a model

1. The upload endpoint validates the file, stores it outside the database, and creates a `processing_jobs` row.
2. The job stores a snapshot of selected model versions, thresholds, preprocessing, and temporal settings. Later model changes cannot alter that test’s meaning.
3. The single worker claims the job and opens the media with a bounded decoder.
4. Frames are read in timestamp order and sampled at the configured rate (normally 5 FPS). Original video offsets are retained; an image is represented as a one-frame video job.
5. The worker sends bounded batches of frames to the selected, independent adapters. Each adapter returns detections/classifications plus score, timestamp, and unknown reasons. Batching limits memory use; it does not give one model another model’s weights.
6. Association, context rules, and temporal smoothing combine ordered outputs. Examples: persistence for phone/smoking, duration for body state, spread/persistence for fire/smoke, and a completed sequence for entrance verification.
7. The worker writes per-frame predictions, deduplicated incidents, and evidence. The dashboard reads progress and results through the jobs/incidents APIs and can seek the original video.

Missing frames, missing models, occlusion, or uncertain context are recorded as unknown/degraded states—not as safe detections.

## 4. Why use jobs?

- Video processing can outlive an HTTP request, so the API returns quickly with a job ID.
- Jobs provide durable progress, restart/recovery, cancellation, history, and one place to attach results.
- Heavy decoding and inference stay outside request handlers, keeping login, dashboard, and review APIs responsive.

## 5. Why one worker?

The current deployment uses one inference worker to serialize GPU/CPU-heavy work, prevent duplicate processing, and keep lease/idempotency behavior simple. PostgreSQL records the job lease and progress. Multiple workers can be added later, but would require explicit capacity limits and coordinated GPU/model ownership.

## 6. Database tables

| Table | Purpose |
|---|---|
| `users` | Reviewer identity, Supabase subject, role, and active status |
| `auth_sessions` | Server-side session tokens and expiry |
| `locations` | Site name, timezone, and safety policies |
| `sources` | Webcam/USB/RTSP/upload configuration, enabled models, and health |
| `processing_jobs` | Uploaded/live work state, media path, snapshot, lease, progress, and cancellation |
| `job_frames` | Per-timestamp predictions and unknown states for a test timeline |
| `frame_packets` | Ordered browser-camera frames waiting for processing |
| `model_versions` | Model-card/artifact hashes and quality/activation metadata |
| `incidents` | Deduplicated alert interval, type, score, uncertainty, and review status |
| `incident_predictions` | Which model versions contributed to an incident and how |
| `evidence` | Authenticated frame/clip path, checksum, and readiness/error state |
| `incident_reviews` | Reviewer decision, notes, and review history |

Supporting tables (`login_attempts`, `system_state`, and `runtime_snapshots`) handle rate limits, health/heartbeats, and recoverable temporal state.

## 7. One request lifecycle

`POST /uploads` → job row + media file → worker claim → decode/sample → model adapters → temporal decisions → job frames/incidents/evidence → `GET /jobs/{id}/results` → dashboard timeline and review.

Runtime scores are detection confidence, not accuracy. Precision/recall are reported only when a frozen model is evaluated against compatible labeled data.
