---
id: adr-0017
type: decision
status: accepted
links: [alerts, architecture]
---
# ADR 0017: Durable incident alerts and independent email delivery

## Context
Frame-level messages duplicate alerts and worker failure can stop emails.

## Options
Send mail inside inference; notify in a worker thread; store an outbox and run an independent notifier.

## Decision
Use incident-based alert rows, per-user reads, and a PostgreSQL email outbox. A separate notifier claims rows, monitors source health, and schedules daily reports by location timezone. Resend is primary, SMTP optional. Critical incident email is disabled until configured.

## Consequences
Database migration and another Compose service are required. Database-wide outages need external uptime monitoring. Provider acceptance does not prove inbox delivery.
