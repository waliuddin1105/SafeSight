"""Durable alert policy and transactional email outbox."""

from __future__ import annotations

import os
import hashlib
from datetime import timedelta
from sqlalchemy import select, func

from safesight.storage.schema import Alert, AlertDelivery, Incident, Location, User, utcnow

SEVERITY = {"fire": "critical", "hazardous_smoke": "critical", "smoking": "high", "phone_usage": "warning", "deep_bend": "warning", "lying_on_floor": "warning", "unverified_entry": "warning"}


def recipients(db, location: Location | None) -> list[str]:
    policy = (location.policies or {}).get("alerts", {}) if location else {}
    configured = policy.get("recipients") or os.getenv("ALERT_FALLBACK_RECIPIENTS", "").split(",")
    return sorted({email.strip().lower() for email in configured if isinstance(email, str) and "@" in email})


def policy_for(location: Location | None, subtype: str) -> dict:
    config = (location.policies or {}).get("alerts", {}) if location else {}
    return {"version": config.get("version", 1), "severity": config.get("severity", {}).get(subtype, SEVERITY.get(subtype, "warning")), "attach_frame": bool(config.get("attach_frame", True)), "email_enabled": bool(config.get("email_enabled", True))}


def queue_email(db, alert: Alert, recipient: str, kind: str, *, attach_frame: bool = False) -> None:
    if os.getenv("ALERT_EMAIL_ENABLED", "false").lower() != "true":
        return
    key = f"{alert.event_key}:{kind}:{hashlib.sha256(recipient.encode()).hexdigest()}"
    if db.scalar(select(AlertDelivery.id).where(AlertDelivery.delivery_key == key)):
        return
    if kind == "initial" and alert.location_id:
        hour = utcnow().replace(minute=0, second=0, microsecond=0)
        sent = db.scalar(select(func.count()).select_from(AlertDelivery).join(Alert, AlertDelivery.alert_id == Alert.id).where(Alert.location_id == alert.location_id, AlertDelivery.recipient == recipient, AlertDelivery.created_at >= hour, AlertDelivery.delivery_key.like("%:initial:%"))) or 0
        if sent >= 5:
            key = f"critical-summary:{alert.location_id}:{hour.isoformat()}:{hashlib.sha256(recipient.encode()).hexdigest()}"
            if db.scalar(select(AlertDelivery.id).where(AlertDelivery.delivery_key == key)):
                return
            db.add(AlertDelivery(delivery_key=key, recipient=recipient, subject="[CRITICAL] Additional SafeSight alerts", body="The location exceeded five critical emails this hour. Review the active alerts in the SafeSight dashboard.", attach_frame=False, next_attempt_at=utcnow(), created_at=utcnow()))
            return
    db.add(AlertDelivery(delivery_key=key, alert_id=alert.id, recipient=recipient, subject=f"[{alert.severity.upper()}]{' [UNCERTAIN]' if alert.details.get('uncertain') else ''} {alert.title}", body=f"{alert.title}\nLocation: {alert.details.get('location', 'Unknown')}\nIncident: {alert.incident_id or 'Monitoring outage'}\nOpen SafeSight to review the event and evidence.", attach_frame=attach_frame, next_attempt_at=utcnow(), created_at=utcnow()))


def create_incident_alert(db, incident: Incident, email_eligible: bool = False) -> Alert | None:
    if incident.evaluation_only:
        return None
    key = f"incident:{incident.id}"
    existing = db.scalar(select(Alert).where(Alert.event_key == key))
    if existing:
        if email_eligible and existing.severity == "critical" and incident.subtype in {"fire", "hazardous_smoke"}:
            location = db.get(Location, incident.location_id)
            if existing.policy.get("email_enabled", True):
                for recipient in recipients(db, location):
                    queue_email(db, existing, recipient, "initial", attach_frame=existing.policy.get("attach_frame", True))
        return existing
    location = db.get(Location, incident.location_id)
    policy = policy_for(location, incident.subtype)
    alert = Alert(event_key=key, incident_id=incident.id, location_id=incident.location_id, source_id=incident.source_id, kind="incident", severity=policy["severity"], title=f"{incident.subtype.replace('_', ' ').title()} detected", details={"location": location.name if location else "Unknown", "uncertain": incident.uncertain}, policy=policy, active=True, created_at=utcnow())
    db.add(alert)
    db.flush()
    # Only qualified, sustained incident events reach this method. External email is
    # restricted further to fire and hazardous smoke and requires provider setup.
    if email_eligible and policy["severity"] == "critical" and incident.subtype in {"fire", "hazardous_smoke"} and policy["email_enabled"]:
        for recipient in recipients(db, location):
            queue_email(db, alert, recipient, "initial", attach_frame=policy["attach_frame"])
    return alert


def create_outage_alert(db, source, reason: str) -> Alert:
    key = f"outage:{source.id}:{source.generation}:{reason}"
    existing = db.scalar(select(Alert).where(Alert.event_key == key))
    if existing:
        return existing
    location = db.get(Location, source.location_id)
    alert = Alert(event_key=key, source_id=source.id, location_id=source.location_id, kind="outage", severity="critical", title=f"Monitoring stopped: {source.name}", details={"reason": reason, "location": location.name if location else "Unknown"}, policy=policy_for(location, "outage"), active=True, created_at=utcnow())
    db.add(alert)
    db.flush()
    return alert


def resolve_outages(db, source_id: str) -> None:
    for alert in db.scalars(select(Alert).where(Alert.source_id == source_id, Alert.kind == "outage", Alert.active.is_(True))):
        alert.active = False
        alert.resolved_at = utcnow()
