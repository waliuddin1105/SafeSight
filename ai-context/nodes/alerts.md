---
id: alerts
type: component
status: implemented
links: [architecture, api, schema, worker, evidence, dashboard, adr-0017, adr-0018]
---
# Alerts

Incidents create durable alert inbox rows and email outbox entries in the inference transaction. Each user has independent read state; acknowledgement belongs to the alert. Fire/smoke incidents follow the existing two-of-three policy; external email waits for three positive observations. A separate notifier monitors live-source and worker health, queues outage reminders and location-local daily email reports, generates a formatted PDF under media storage, and sends mail through Resend or SMTP. Evaluation-only incidents are excluded from external delivery and operational reports. Email remains disabled until configured.

The React alert store is mounted in the authenticated shell. It supplies the global bell,
critical banner and `/alerts` page from one polling owner, retaining sound preference
and seen critical IDs across navigation. Read and acknowledge actions still use the
existing API; the incident button opens `/incidents/:id`.
