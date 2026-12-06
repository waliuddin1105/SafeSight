# SafeSight System Quick Guide

This guide covers the runtime path only: the main API groups, video processing, jobs, the worker, and the database records.

## 1. System at a glance

`Browser webcam / USB / RTSP / upload → Flask API → PostgreSQL + media spool → worker → independent model adapters → temporal/fusion rules → incidents/evidence → API → React dashboard`

Each use case has its own model adapter. The runtime can select a model version without changing pipeline code.

## 2. API map

| API group | What it does | Why it is needed |
|---|---|---|
| `/api/v1/auth/*` | Logs a reviewer in, logs out, and returns the current user. | Protects uploads, incidents, and evidence and ties actions to a user. |
| `/api/v1/uploads` | Validates and stores an image/video, then creates a job with selected models and settings. | Keeps long decoding/inference out of the HTTP request and returns quickly. |
| `/api/v1/jobs`, `/api/v1/jobs/{id}` | Lists jobs and returns state, progress, errors, and processing details. | Preserves history across refreshes/restarts and gives the dashboard one status source. |
| `/api/v1/jobs/{id}/cancel` | Requests cancellation and records the cancelled state. | Stops long tests safely without stopping the whole backend. |
| `/api/v1/jobs/{id}/video` | Streams the original upload with authenticated seeking. | Lets reviewers compare an alert with the exact source frame. |
| `/api/v1/jobs/{id}/results` and `/predictions` | Returns frame results, incidents, unknown periods, and optional metrics. | Supports incremental timelines; metrics appear only with compatible ground truth. |
| `/api/v1/sources/*` | Configures sources, starts/stops capture, and accepts ordered browser frames. | Stores camera identity, enabled models, sequence state, and health. |
| `/api/v1/incidents/*`, `/api/v1/evidence/*` | Filters incidents, serves evidence, and records review decisions. | Separates detector output from human confirmation and preserves an audit trail. |
| `/api/v1/models/*`, `/api/v1/health/*` | Reports model readiness, liveness, and worker/database health. | Shows degraded/unavailable states instead of presenting them as safe results. |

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

| Table | What it stores | Why it is needed |
|---|---|---|
| `users` | Reviewer identity, Supabase subject, role, and active status. | Provides local permissions and review ownership. |
| `auth_sessions` | Server-side tokens and expiry. | Supports logout, expiry, and revocation without exposing tokens to every handler. |
| `locations` | Site name, timezone, and policies. | Allows location-specific safety rules and correct timestamp display. |
| `sources` | Input configuration, enabled models, sequence state, and health. | Remembers how a source runs and exposes dropped/disconnected capture. |
| `processing_jobs` | Media, state, snapshot, lease, progress, errors, and cancellation. | Provides durable ownership, recovery, and visible long-running status. |
| `job_frames` | Timestamped predictions and unknown states. | Builds a seekable testing timeline and explains gaps. |
| `frame_packets` | Ordered browser frames waiting for processing. | Detects duplicate, late, or dropped live frames. |
| `model_versions` | Artifact/card hashes, quality, and activation metadata. | Makes each result traceable to exact weights and thresholds. |
| `incidents` | Deduplicated alert interval, score, uncertainty, and review status. | Turns many frame alerts into one reviewable dashboard record. |
| `incident_predictions` | Contributing model versions and decision evidence. | Explains multi-model fusion and preserves auditability. |
| `evidence` | Frame/clip path, checksum, readiness, and errors. | Links external media safely and records storage failures. |
| `incident_reviews` | Reviewer, decision, notes, and timestamp. | Keeps human accountability separate from the original prediction. |

Supporting tables (`login_attempts`, `system_state`, and `runtime_snapshots`) handle rate limits, health/heartbeats, and recoverable temporal state.

## 7. One request lifecycle

`POST /uploads` → job row + media file → worker claim → decode/sample → model adapters → temporal decisions → job frames/incidents/evidence → `GET /jobs/{id}/results` → dashboard timeline and review.

Runtime scores are detection confidence, not accuracy. Precision/recall are reported only when a frozen model is evaluated against compatible labeled data.
