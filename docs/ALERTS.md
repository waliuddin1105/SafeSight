# Alerts and daily email reports

SafeSight creates dashboard alerts from operational incidents and active-source monitoring outages. Each user marks alerts read independently; any reviewer can acknowledge an active alert. Confirming or dismissing an incident resolves its alert. Critical fire and hazardous smoke become eligible for email after three positive observations. Outages email after five minutes; unacknowledged critical incidents receive reminders after five minutes, then every 30 minutes. The notifier runs separately from inference.

Set `ALERT_EMAIL_ENABLED=true`, `ALERT_FROM_EMAIL`, `ALERT_FALLBACK_RECIPIENTS`, and either `RESEND_API_KEY` (default provider) or SMTP settings. Resend requires a verified sending domain. Location policies may specify `alerts.recipients`, `alerts.email_enabled`, `alerts.attach_frame`, and `alerts.severity` overrides. Critical mail attaches a ready frame if permitted; clips remain authenticated in the dashboard. Provider acceptance is recorded as `accepted`, not proof of inbox delivery.

Run `python -m safesight.notifier` alongside the API and worker, or use Compose. The notifier schedules an email report per location at 23:59 local time and backfills yesterday after restart. Reports count operational incidents, review states, unresolved critical alerts, failed email deliveries, and monitoring outages. A formatted PDF is attached to each report email, while the email body retains a short text summary. A report with outages states that coverage was incomplete. Test/evaluation incidents are excluded. The API exposes `/api/v1/alerts` and admin-only `/api/v1/alerts/report-status`.

An external uptime monitor should check API/database/notifier reachability because no database-backed service can send an outage alert while PostgreSQL itself is unreachable.

The `/alerts` inbox shows an unread count, a persisted sound toggle, a critical
acknowledgement banner, and per-alert read actions. One shell-level poll supplies the
inbox and global bell; `/models` provides the worker status. The empty view is green only
while monitoring is live; stale or offline status shows a warning. Incident details provide evidence thumbnails and evaluation labels. The alert
list response does not currently include per-alert email delivery status, so the inbox
can show a delivery-failure label only when that detail is present in an alert payload.
