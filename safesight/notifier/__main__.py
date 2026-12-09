"""Schedule health alerts and daily reports, then deliver queued email."""

from __future__ import annotations

import logging
import hashlib
import os
import smtplib
import time
from datetime import datetime, time as wall_time, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from sqlalchemy import func, select

from safesight.alerts import create_outage_alert, queue_email, recipients, resolve_outages
from safesight.config import settings, within
from safesight.storage.database import database
from safesight.storage.schema import Alert, AlertDelivery, DailyReport, Evidence, Incident, Location, Source, SystemState, utcnow
from safesight.notifier.pdf import build_daily_report_pdf

LOG = logging.getLogger(__name__)


def aware(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


class Notifier:
    def __init__(self):
        self.config = settings()
        _, self.sessions = database(self.config["database_url"])
        self.media = Path(self.config["media_root"])
        self.enabled = os.getenv("ALERT_EMAIL_ENABLED", "false").lower() == "true"
        self.provider = os.getenv("ALERT_EMAIL_PROVIDER", "resend")
        self.sender = os.getenv("ALERT_FROM_EMAIL", "")
        if self.enabled and (not self.sender or (self.provider == "resend" and not os.getenv("RESEND_API_KEY"))):
            raise ValueError("Set ALERT_FROM_EMAIL and provider credentials before enabling email")

    def schedule(self):
        now = utcnow()
        with self.sessions.begin() as db:
            worker = db.get(SystemState, "worker")
            worker_stale = not worker or now - aware(worker.updated_at) > timedelta(seconds=self.config["worker_lease_seconds"])
            for source in db.scalars(select(Source).where(Source.active.is_(True), Source.kind != "upload")):
                reason = "worker_offline" if worker_stale else "source_stale" if not source.last_frame_at or now - aware(source.last_frame_at) > timedelta(seconds=self.config["source_timeout_seconds"] + 10) else ""
                if not reason and worker:
                    missing = [slug for slug in source.enabled_models if not worker.value.get("models", {}).get(slug, {}).get("ready")]
                    if missing:
                        reason = "model_unavailable"
                if reason:
                    alert = create_outage_alert(db, source, reason)
                    if now - aware(alert.created_at) >= timedelta(minutes=5) and not alert.acknowledged_at:
                        location = db.get(Location, source.location_id)
                        period = int((now - aware(alert.created_at)).total_seconds() // 1800)
                        for recipient in recipients(db, location):
                            queue_email(db, alert, recipient, f"outage:{period}")
                else:
                    resolve_outages(db, source.id)
            for alert in db.scalars(select(Alert).where(Alert.active.is_(True), Alert.severity == "critical", Alert.acknowledged_at.is_(None), Alert.kind == "incident")):
                age = (now - aware(alert.created_at)).total_seconds()
                if age >= 300:
                    period = int((age - 300) // 1800)
                    location = db.get(Location, alert.location_id)
                    for recipient in recipients(db, location):
                        queue_email(db, alert, recipient, f"reminder:{period}")
            self.schedule_reports(db, now)
            state = db.get(SystemState, "notifier")
            if not state:
                state = SystemState(key="notifier")
                db.add(state)
            state.updated_at, state.value = now, {"enabled": self.enabled, "provider": self.provider}

    def schedule_reports(self, db, now):
        if not self.enabled:
            return
        for location in db.scalars(select(Location)):
            zone = ZoneInfo(location.timezone)
            local = now.astimezone(zone)
            # Backfill yesterday after restarts; current day becomes due at 23:59.
            days = [local.date() - timedelta(days=1)]
            if local.time() >= wall_time(23, 59):
                days.append(local.date())
            for day in days:
                start = datetime.combine(day, wall_time.min, zone).astimezone(timezone.utc)
                end = datetime.combine(day + timedelta(days=1), wall_time.min, zone).astimezone(timezone.utc)
                incidents = list(db.scalars(select(Incident).where(Incident.location_id == location.id, Incident.evaluation_only.is_(False), func.coalesce(Incident.start_at, Incident.created_at) >= start, func.coalesce(Incident.start_at, Incident.created_at) < end)))
                counts = {}
                reviews = {"pending": 0, "confirmed": 0, "dismissed": 0}
                for incident in incidents:
                    counts[incident.subtype] = counts.get(incident.subtype, 0) + 1
                    reviews[incident.review_status] += 1
                outages = list(db.scalars(select(Alert).where(Alert.location_id == location.id, Alert.kind == "outage", Alert.created_at < end, (Alert.resolved_at.is_(None) | (Alert.resolved_at >= start)))))
                unresolved = list(db.scalars(select(Alert).where(Alert.location_id == location.id, Alert.severity == "critical", Alert.active.is_(True), Alert.acknowledged_at.is_(None))))
                failed = db.scalar(select(func.count()).select_from(AlertDelivery).join(Alert, AlertDelivery.alert_id == Alert.id).where(Alert.location_id == location.id, AlertDelivery.status == "failed", AlertDelivery.created_at >= start, AlertDelivery.created_at < end)) or 0
                downtime = sum(max(0, (min(aware(a.resolved_at) if a.resolved_at else end, end) - max(aware(a.created_at), start)).total_seconds()) for a in outages)
                body = f"SafeSight daily report: {location.name} — {day.isoformat()} ({location.timezone})\nIncidents: {len(incidents)}\nBy type: {counts}\nReview status: {reviews}\nUnacknowledged critical alerts: {len(unresolved)}\nMonitoring outages: {len(outages)} (approximately {downtime / 60:.0f} minutes)\nFailed alert emails: {failed}\n"
                if unresolved:
                    body += "Urgent unresolved incidents: " + ", ".join(a.incident_id or a.title for a in unresolved[:5]) + "\n"
                if outages:
                    body += "Monitoring coverage was incomplete; a low incident count does not establish safety.\n"
                for recipient in recipients(db, location):
                    if db.scalar(select(DailyReport.id).where(DailyReport.location_id == location.id, DailyReport.local_date == day.isoformat(), DailyReport.recipient == recipient)):
                        continue
                    report_path = self.media / "reports" / "daily" / f"{location.id}_{day.isoformat()}.pdf"
                    build_daily_report_pdf(location_name=location.name, local_date=day, timezone_name=location.timezone, incidents=incidents, counts=counts, reviews=reviews, unresolved=unresolved, outages=outages, failed_deliveries=failed, downtime_minutes=downtime / 60, output_path=report_path)
                    relative_report_path = report_path.relative_to(self.media).as_posix()
                    delivery = AlertDelivery(delivery_key=f"report:{location.id}:{day}:{hashlib.sha256(recipient.encode()).hexdigest()}", recipient=recipient, subject=f"SafeSight daily report — {location.name} — {day}", body=body + "\nThe full formatted report is attached as a PDF.\n", attachment_path=relative_report_path, status="queued", next_attempt_at=now, created_at=now)
                    db.add(delivery)
                    db.flush()
                    db.add(DailyReport(location_id=location.id, local_date=day.isoformat(), timezone=location.timezone, recipient=recipient, delivery_id=delivery.id, created_at=now))

    def send(self, delivery, attachment):
        if not self.enabled:
            raise RuntimeError("Email provider is disabled")
        if self.provider == "resend":
            import base64
            payload = {"from": self.sender, "to": [delivery.recipient], "subject": delivery.subject, "text": delivery.body}
            if attachment:
                filename = Path(delivery.attachment_path).name if delivery.attachment_path else "evidence.jpg"
                payload["attachments"] = [{"filename": filename, "content": base64.b64encode(attachment).decode("ascii")}]
            response = requests.post("https://api.resend.com/emails", headers={"Authorization": f"Bearer {os.environ['RESEND_API_KEY']}", "Idempotency-Key": delivery.delivery_key}, json=payload, timeout=10)
            response.raise_for_status()
            return response.json()["id"]
        if self.provider == "smtp":
            message = EmailMessage()
            message["From"], message["To"], message["Subject"] = self.sender, delivery.recipient, delivery.subject
            message.set_content(delivery.body)
            if attachment:
                filename = Path(delivery.attachment_path).name if delivery.attachment_path else "evidence.jpg"
                maintype, subtype = ("application", "pdf") if filename.lower().endswith(".pdf") else ("image", "jpeg")
                message.add_attachment(attachment, maintype=maintype, subtype=subtype, filename=filename)
            with smtplib.SMTP(os.environ["ALERT_SMTP_HOST"], int(os.getenv("ALERT_SMTP_PORT", "587")), timeout=10) as smtp:
                smtp.starttls()
                smtp.login(os.environ["ALERT_SMTP_USER"], os.environ["ALERT_SMTP_PASSWORD"])
                smtp.send_message(message)
            return "smtp-accepted"
        raise ValueError("Unsupported email provider")

    def dispatch_one(self):
        now = utcnow()
        with self.sessions.begin() as db:
            row = db.scalar(select(AlertDelivery).where(AlertDelivery.status.in_(["queued", "retry", "sending"]), AlertDelivery.next_attempt_at <= now, (AlertDelivery.claim_until.is_(None) | (AlertDelivery.claim_until < now))).order_by(AlertDelivery.created_at).with_for_update(skip_locked=True).limit(1))
            if not row:
                return False
            row.status, row.claim_until, row.attempts = "sending", now + timedelta(seconds=45), row.attempts + 1
            delivery_id = row.id
        with self.sessions() as db:
            row = db.get(AlertDelivery, delivery_id)
            alert = db.get(Alert, row.alert_id) if row.alert_id else None
            incident = db.get(Incident, alert.incident_id) if alert and alert.incident_id else None
            suppressed = bool(incident and incident.evaluation_only)
            attachment = None
            frame = None
            if row.attachment_path:
                path = within(self.media, row.attachment_path)
                if path.is_file() and path.stat().st_size <= int(os.getenv("ALERT_MAX_ATTACHMENT_BYTES", "8388608")):
                    attachment = path.read_bytes()
            elif incident and row.attach_frame:
                frame = db.scalar(select(Evidence).where(Evidence.incident_id == incident.id, Evidence.kind == "frame"))
                if frame and frame.state == "ready" and frame.path:
                    path = within(self.media, frame.path)
                    if path.is_file() and path.stat().st_size <= int(os.getenv("ALERT_MAX_ATTACHMENT_BYTES", "8388608")):
                        attachment = path.read_bytes()
            if (frame or row.attachment_path) and attachment is None:
                row.body += "\nThe report attachment was unavailable at send time."
            try:
                provider_id = None if suppressed else self.send(row, attachment)
                failure = None
            except Exception as exc:
                provider_id, failure = None, str(exc)[:500]
        with self.sessions.begin() as db:
            row = db.get(AlertDelivery, delivery_id)
            if suppressed:
                row.status = "suppressed"
            elif failure:
                row.last_error = failure
                row.status = "retry" if row.attempts < 5 else "failed"
                row.next_attempt_at = utcnow() + timedelta(seconds=min(1800, 30 * 2 ** row.attempts))
                LOG.warning("Alert delivery %s failed: %s", row.id, failure)
            else:
                row.status, row.provider_id = "accepted", provider_id
            row.claim_until = None
        return True


def main():
    logging.basicConfig(level=logging.INFO)
    notifier = Notifier()
    while True:
        try:
            notifier.schedule()
            for _ in range(20):
                if not notifier.dispatch_one():
                    break
        except Exception:
            LOG.exception("Notifier iteration failed")
        time.sleep(5)


if __name__ == "__main__":
    main()
