"""Authenticated alert inbox and acknowledgement."""

from flask import Blueprint, abort, jsonify, request, session
from sqlalchemy import func, select

from safesight.backend.context import sessions
from safesight.backend.security import authenticated, admin
from safesight.backend.validation import valid_identifier
from safesight.storage.schema import Alert, AlertRead, AlertDelivery, DailyReport, utcnow

bp = Blueprint("alerts", __name__)


def render(alert, read=False):
    return {"id": alert.id, "incident_id": alert.incident_id, "location_id": alert.location_id, "kind": alert.kind, "severity": alert.severity, "title": alert.title, "details": alert.details, "active": alert.active, "read": read, "acknowledged_at": alert.acknowledged_at.isoformat() if alert.acknowledged_at else None, "created_at": alert.created_at.isoformat()}


@bp.get("/api/v1/alerts")
@authenticated
def list_alerts():
    with sessions() as db:
        query = select(Alert)
        if request.args.get("active") == "true":
            query = query.where(Alert.active.is_(True))
        if request.args.get("severity"):
            query = query.where(Alert.severity == request.args["severity"])
        if request.args.get("location"):
            valid_identifier(request.args["location"])
            query = query.where(Alert.location_id == request.args["location"])
        rows = list(db.scalars(query.order_by(Alert.created_at.desc()).limit(100)))
        reads = set(db.scalars(select(AlertRead.alert_id).where(AlertRead.user_id == session["user_id"], AlertRead.alert_id.in_([row.id for row in rows])))) if rows else set()
        return jsonify(items=[render(row, row.id in reads) for row in rows])


@bp.get("/api/v1/alerts/unread-count")
@authenticated
def unread_count():
    with sessions() as db:
        count = db.scalar(select(func.count()).select_from(Alert).where(Alert.active.is_(True), ~Alert.id.in_(select(AlertRead.alert_id).where(AlertRead.user_id == session["user_id"]))))
        return jsonify(count=count)


@bp.post("/api/v1/alerts/<alert_id>/read")
@authenticated
def mark_read(alert_id):
    valid_identifier(alert_id)
    with sessions.begin() as db:
        alert = db.get(Alert, alert_id)
        if not alert:
            abort(404)
        if not db.scalar(select(AlertRead.id).where(AlertRead.alert_id == alert_id, AlertRead.user_id == session["user_id"])):
            db.add(AlertRead(alert_id=alert_id, user_id=session["user_id"], read_at=utcnow()))
        return jsonify(render(alert, True))


@bp.post("/api/v1/alerts/<alert_id>/acknowledge")
@authenticated
def acknowledge(alert_id):
    valid_identifier(alert_id)
    with sessions.begin() as db:
        alert = db.scalar(select(Alert).where(Alert.id == alert_id).with_for_update())
        if not alert:
            abort(404)
        if alert.active and not alert.acknowledged_at:
            alert.acknowledged_at, alert.acknowledged_by = utcnow(), session["user_id"]
        return jsonify(render(alert))


@bp.get("/api/v1/alerts/report-status")
@authenticated
def report_status():
    admin()
    with sessions() as db:
        rows = list(db.scalars(select(DailyReport).order_by(DailyReport.created_at.desc()).limit(50)))
        return jsonify(items=[{"location_id": row.location_id, "date": row.local_date, "recipient": row.recipient, "status": db.get(AlertDelivery, row.delivery_id).status if row.delivery_id else "missing"} for row in rows])
