# SafeSight database audit — Phase 1 (read-only)

Audit date: 7 December 2026. Sources: `migrations/versions/0001_initial.py` through `0005_alerts.py`, `safesight/storage/schema.py`, application/frontend searches, and read-only PostgreSQL catalog/count/statistics queries (`SET TRANSACTION READ ONLY`). Migration `0005` was subsequently applied to the configured Supabase database; this document records the resulting live state.

## Inventory and immediate finding

The migrations and ORM declare **19 application tables**. Live PostgreSQL now contains all 19 plus `alembic_version`, currently **`0005`**. The previous audit found four missing alert tables; `0005_alerts.py` has now created them. No extra live application table appeared, and all live/model column-name sets match. The new alert tables currently have zero rows because they were just created; their code paths are active and are retained.

Counts below are live counts for tables present; `—` means absent. `I/S/X` denotes `pg_stat_user_tables.n_tup_ins / seq_scan / idx_scan` at audit time. These counters are cumulative since statistics reset, not current traffic or proof of production usage. For example, `runtime_snapshots` has zero rows but 30 recorded inserts; `login_attempts` has zero rows but 28 inserts. The available records are mostly testing activity (one location/source/user, 33 jobs); no workload history or last statistics-reset time was established. Counts and scans must not determine removals alone.

| Table | Purpose | Written by | Read by | Exposed via API / used by UI | Rows; I/S/X | FKs (out → / ← in) | Verdict | Reasoning and merge/value check |
|---|---|---|---|---|---|---|---|---|
| `users` | Supabase-linked local role and active status | `backend/cli.py`, `tools/bootstrap_admin.py` | `backend/security.py`, `backend/routes/auth.py` | `/auth/me`, login; `Authentication.tsx`, `main.tsx` | 1; 0/6/14932 | → none; ← `auth_sessions`, `incident_reviews`, pending `alerts`, `alert_reads` | **KEEP** | Authorization and review ownership need stable local IDs; Supabase alone does not hold SafeSight roles (`docs/SUPABASE.md`). Merging into sessions would lose identity/history. |
| `auth_sessions` | Server-held refresh/access tokens and expiry | `backend/routes/auth.py`, `backend/security.py`; expiry cleanup `worker/__main__.py` | `backend/security.py`, `backend/routes/auth.py` | Auth endpoints and every protected API; UI login/session | 1; 34/15083/2130 | → `users`; ← none | **KEEP** | Multiple independently revocable sessions and token rotation need rows; a user JSON field would complicate concurrent refresh (`ai-context/nodes/authentication.md`). |
| `login_attempts` | Shared login rate-limit windows | `backend/limits.py`; cleanup `worker/__main__.py` | `backend/limits.py` | Indirectly login errors; UI displays errors | 0; 28/52/804 | none | **KEEP** | Zero current rows are expected after expiration. Per-account JSON would not safely coordinate concurrent attempts or anonymous IP keys; `0004_testing_workspace.py`. |
| `locations` | Site timezone and behavior/alert policy | `backend/routes/sources.py`; testing-lab creation `routes/uploads.py` | `routes/sources.py`, `uploads.py`, worker and notifier | `/locations`, `/overview`; `WorkspaceSetup.tsx`, overview | 1; 1/2/3020 | → none; ← `sources`, `incidents`, pending `alerts`, `daily_reports` | **KEEP** | Separates shared site policy from multiple cameras, incidents and local-day reports (`docs/PLAN.md`, `docs/ALERTS.md`). Folding into sources duplicates policy and loses site grouping. |
| `sources` | Camera/upload config, health, sequence | `routes/sources.py`, `routes/uploads.py`, worker | `routes/sources.py`, `overview.py`, worker, notifier | `/sources`, `/overview`; `capture.ts`, `WorkspaceSetup.tsx`, `main.tsx` | 1; 1/16640/5550 | → `locations`; ← `processing_jobs`, `frame_packets`, `incidents`, pending `alerts` | **KEEP** | Source identity spans jobs, live frames, outages and incidents. Location JSON cannot support these independent FKs/queries. |
| `processing_jobs` | Durable upload state, lease, progress, model snapshot | `routes/uploads.py`, `worker/jobs.py`, worker recovery | Same; jobs API | `/uploads`, `/jobs*`, `/overview`; `TestingWorkspace.tsx` | 33; 33/4463/55223 | → `sources`; ← `job_frames` | **KEEP** | Upload history, cancellation, retry and pinned model selection require one row per job (`docs/PLAN.md`). Source JSON loses job-level querying and concurrency. |
| `job_frames` | Timestamped predictions and unknowns | `worker/__main__.py` | `routes/uploads.py` | `/jobs/{id}/predictions`, `/results`; `TestingWorkspace.tsx` uses results | 2727; 2731/1/5079 | → `processing_jobs`; ← none | **KEEP** | Video-seek timeline has many records per job and paginates by time. Putting all frames in job JSON would grow and rewrite a large row (`docs/IMPROVEMENTS.md`). |
| `frame_packets` | Browser-frame spool metadata and dedupe key | `routes/sources.py`; worker consumes/deletes | `routes/sources.py`, worker | `/sources/{id}/frames`; `capture.ts` | 0; 0/2/2 | → `sources`; ← none | **KEEP** | Currently empty because this DB has no recorded browser capture. Live capture requires ordered, bounded cross-process handoff; source JSON cannot provide safe queue semantics (`docs/PLAN.md`). |
| `model_versions` | Exact weights/card hashes and qualification metadata | Worker startup and `worker/jobs.py` | Worker; via `incident_predictions` | Indirect incident detail; model listing reads cards, not this table; `TestingWorkspace.tsx` uses `/models/versions` | 7; 7/2/116 | → none; ← `incident_predictions` | **KEEP** | Incidents retain version provenance after active cards change. Merging into incident JSON duplicates version records and weakens referential traceability (`docs/PLAN.md`). |
| `incidents` | Type, time, score, review status, location | Worker; review status `routes/incidents.py` | `routes/incidents.py`, `uploads.py`, `overview.py`, notifier | `/incidents*`, `/overview`, job results; `Incidents.tsx`, `TestingWorkspace.tsx` | 72; 72/5880/3546 | → `sources`, `locations`; ← `incident_predictions`, `evidence`, `incident_reviews`, pending `alerts` | **KEEP** | Direct proposal requirement: filter and review violations with timestamp/type/location. Central event record cannot merge into frames without losing dedupe and review. |
| `incident_predictions` | Model version(s) contributing to each incident | Worker | `routes/incidents.py` | Incident detail returns `predictions`; `Incidents.tsx` opens detail | 72; 72/3/14 | → `incidents`, `model_versions`; ← none | **KEEP** | Current 1:1 row count does not prove a permanent 1:1 relation; modular/fused models can contribute more than one version. Incident JSON would lose enforceable version links (`docs/PLAN.md`). |
| `evidence` | Image/clip path, state, checksum and failure | Worker frame/clip creation and recovery | `routes/incidents.py`, notifier, worker recovery | `/evidence/{id}`, incident detail; `Incidents.tsx` displays media | 144; 144/35/233 | → `incidents`; ← none | **KEEP** | Two media types per incident with independent readiness/failure. One incident JSON field could hold paths but loses per-file lifecycle/constraints; proposal requires evidence. |
| `incident_reviews` | Append-only human decisions | `routes/incidents.py` | `routes/incidents.py` | Incident detail/review; `Incidents.tsx` | 3; 3/1/15 | → `incidents`, `users`; ← none | **KEEP** | Review history and reviewer attribution cannot be represented by one incident status column without losing earlier decisions (`docs/PLAN.md`). |
| `system_state` | Worker/notifier heartbeat and model readiness | Worker and notifier | `routes/health.py`, notifier | `/health/ready`, `/models`, `/overview`; `main.tsx` health | 1; 1/2120/15996 | none | **KEEP** | Cheap shared key/value state detects worker failure across processes; process memory or source JSON cannot represent global worker state. Notifier entry is planned on `0005`. |
| `runtime_snapshots` | Crash-recoverable temporal/evidence state | `worker/__main__.py`, `worker/jobs.py` | Same | No direct route/UI; enables resumed jobs and evidence | 0; 30/914/2079 | none | **KEEP** | Zero rows now reflect cleanup. Removing it loses resumability/idempotent replay; stuffing binary state in jobs would rewrite large rows and mix live-source state (`ai-context/nodes/worker.md`). |
| `alerts` | Operational incident/outage alerts and acknowledgement | `safesight/alerts.py`, notifier, incident review/ack routes | `routes/alerts.py`, notifier | `/alerts`, `/alerts/unread-count`; `Alerts.tsx` uses `/alerts` | 0; 0/0/0 | → `incidents`, `locations`, `sources`, `users`; ← `alert_reads`, `alert_deliveries` | **KEEP** | Migration `0005` is applied and the worker, notifier, and UI use this table. Incident JSON cannot represent independent outage alerts, acknowledgement and per-user reads (`docs/ALERTS.md`). |
| `alert_reads` | Per-user read timestamp | `routes/alerts.py` | `routes/alerts.py` | `/alerts`, `/alerts/unread-count`, `/alerts/{id}/read`; `Alerts.tsx` uses list/read | 0; 0/0/0 | → `alerts`, `users`; ← none | **KEEP** | One `alerts.read_at` would make one admin's read clear everyone's notification. An alert JSON map would lose indexed per-user unread queries. |
| `alert_deliveries` | Recipient snapshot, retry state, provider response, report mail | `safesight/alerts.py`, notifier | Same, `/alerts/report-status` | Admin status endpoint exists; **no frontend caller** | 0; 0/0/0 | → `alerts` (nullable); ← `daily_reports` | **KEEP** | Durable per-recipient outbox and retries cannot safely live in an incident/alert JSON field; it also carries standalone daily email (`docs/ALERTS.md`). |
| `daily_reports` | Location/day/recipient uniqueness and link to email delivery | Notifier | Notifier; `routes/alerts.py` | `/alerts/report-status` admin endpoint; **no frontend caller** | 0; 0/0/0 | → `locations`, `alert_deliveries`; ← none | **KEEP, PLANNED** | The table is now present and required for idempotent end-of-day email scheduling. It is not dead weight merely because the first report has not been generated. A future merge remains optional and requires approval. |

The `/alerts/unread-count` and `/alerts/report-status` routes are implemented but have no frontend caller. This is a UI integration gap, not proof the underlying tables are unnecessary. `alembic_version` is Alembic's bookkeeping table, not an application table; retain it.

## Proposed reduced schema

**18 application tables** after merging `daily_reports` into `alert_deliveries`. No other removal is supported by the evidence. In particular, zero-row queue/cache tables have active code paths and historical inserts.

```mermaid
erDiagram
  users ||--o{ auth_sessions : owns
  users ||--o{ incident_reviews : authors
  users ||--o{ alert_reads : reads
  locations ||--o{ sources : contains
  locations ||--o{ incidents : groups
  sources ||--o{ processing_jobs : runs
  sources ||--o{ frame_packets : receives
  sources ||--o{ incidents : observes
  processing_jobs ||--o{ job_frames : records
  incidents ||--o{ incident_predictions : explains
  model_versions ||--o{ incident_predictions : produced
  incidents ||--o{ evidence : supports
  incidents ||--o{ incident_reviews : reviewed
  incidents ||--o{ alerts : triggers
  alerts ||--o{ alert_reads : seen_by
  alerts ||--o{ alert_deliveries : emailed_by
  locations ||--o{ alert_deliveries : daily_report_for
```

Standalone support tables: `login_attempts` (rate limits), `system_state` (heartbeats), `runtime_snapshots` (worker recovery). Outage alerts can exist without an incident; daily-report deliveries can exist without an alert.

## Risks of the one proposed merge

- **Migration order:** live is `0004`; `0005` must be applied and checked before a new merge migration. The current worker's alert insert can fail until then. Back up first and coordinate worker/notifier/API deployment.
- **Uniqueness:** preserve `(location_id, local_date, recipient)` independently of normal delivery keys; use a partial unique index limited to report deliveries or a separate report type discriminator.
- **Data preservation:** copy every `daily_reports` row's location/date/timezone onto its referenced delivery. Fail migration if a referenced delivery is missing, rather than guessing. Preserve `delivery_id` externally if any consumer relies on it; current code only uses the admin status route.
- **Downgrade:** recreate and repopulate `daily_reports` from report deliveries before removing new columns/indexes; a delivery without the required report fields must produce a visible downgrade error.
- **Deployment compatibility:** roll out readers/writers together or use an expand-and-contract sequence; older notifier code writes the removed table. Keep alerts, delivery history, evidence and reviews intact.

## Proposed Phase 2 sequence (requires explicit `APPROVED`)

1. Stop writers briefly or use a compatible deployment window. Document and run a backup outside this audit: PowerShell `pg_dump --format=custom --no-owner --no-acl --file=safesight-before-db-change.dump $env:DATABASE_URL` (with the authenticated URL loaded into the process environment; use a URL accepted by `pg_dump` and protect the dump). Confirm backup can be listed/restored. Do not print credentials.
2. Apply and verify existing `0005` on a fresh database and, after backup, production. Fix any migration/model mismatch before refactoring. Verify incident creation and alert endpoints.
3. Add `0006` as an **expand** migration: delivery report fields, check/type marker, partial uniqueness; copy existing report rows with counts and FK checks. Update notifier and admin status API to use `alert_deliveries` while preserving compatibility during rollout.
4. Add a separate **contract** migration only after all running services use the new shape: remove `daily_reports`. Its downgrade recreates and repopulates the table. Update ORM, OpenAPI, fixtures/tests, documentation, AI-context and an ADR specifically for the merge.
5. Run full tests, e2e smoke, and migrate up → down → up on a fresh PostgreSQL database. Compare report rows and delivery states before/after; verify live counts, FK/indexes and admin status output. Keep a rollback deployment of the older code until the transition is verified.

## Questions before Phase 2

1. Do you want to keep a separate `daily_reports` row as an immutable report-generation audit record, even when an email fails or is retried? If yes, **KEEP, PLANNED** replaces the proposed merge and the final count remains 19. The current code stores only a delivery link, so the merge is my recommendation.
2. Is the existing Supabase database with 72 incidents and 2,727 job frames the one to preserve during Phase 2? The migration plan assumes **yes**.
