---
id: alerts
type: component
status: implemented
links: [architecture, api, schema, worker, evidence, adr-0017]
---
# Alerts

Incidents create durable alert inbox rows and email outbox entries in the inference transaction. Each user has independent read state; acknowledgement belongs to the alert. Fire/smoke incidents follow the existing two-of-three policy; external email waits for three positive observations. A separate notifier monitors live-source and worker health, queues outage reminders and location-local daily email reports, and sends mail through Resend or SMTP. Evaluation-only incidents are excluded from external delivery and operational reports. Email remains disabled until configured.
