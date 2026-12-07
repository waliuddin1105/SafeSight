"""Durable alerts, per-user reads, delivery outbox and daily reports."""

from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("alerts", sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True), sa.Column("event_key", sa.String(180), nullable=False, unique=True), sa.Column("incident_id", sa.Uuid(as_uuid=False), sa.ForeignKey("incidents.id")), sa.Column("location_id", sa.Uuid(as_uuid=False), sa.ForeignKey("locations.id")), sa.Column("source_id", sa.Uuid(as_uuid=False), sa.ForeignKey("sources.id")), sa.Column("kind", sa.String(40), nullable=False), sa.Column("severity", sa.String(20), nullable=False), sa.Column("title", sa.String(240), nullable=False), sa.Column("details", sa.JSON(), nullable=False), sa.Column("policy", sa.JSON(), nullable=False), sa.Column("active", sa.Boolean(), nullable=False), sa.Column("acknowledged_at", sa.DateTime(timezone=True)), sa.Column("acknowledged_by", sa.Uuid(as_uuid=False), sa.ForeignKey("users.id")), sa.Column("resolved_at", sa.DateTime(timezone=True)), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_alerts_incident_id", "alerts", ["incident_id"])
    op.create_index("ix_alerts_location_id", "alerts", ["location_id"])
    op.create_table("alert_reads", sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True), sa.Column("alert_id", sa.Uuid(as_uuid=False), sa.ForeignKey("alerts.id"), nullable=False), sa.Column("user_id", sa.Uuid(as_uuid=False), sa.ForeignKey("users.id"), nullable=False), sa.Column("read_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("alert_id", "user_id"))
    op.create_index("ix_alert_reads_alert_id", "alert_reads", ["alert_id"])
    op.create_index("ix_alert_reads_user_id", "alert_reads", ["user_id"])
    op.create_table("alert_deliveries", sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True), sa.Column("delivery_key", sa.String(240), nullable=False, unique=True), sa.Column("alert_id", sa.Uuid(as_uuid=False), sa.ForeignKey("alerts.id")), sa.Column("channel", sa.String(20), nullable=False), sa.Column("recipient", sa.String(320), nullable=False), sa.Column("subject", sa.String(300), nullable=False), sa.Column("body", sa.Text(), nullable=False), sa.Column("attach_frame", sa.Boolean(), nullable=False), sa.Column("status", sa.String(24), nullable=False), sa.Column("attempts", sa.Integer(), nullable=False), sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False), sa.Column("claim_until", sa.DateTime(timezone=True)), sa.Column("provider_id", sa.String(120)), sa.Column("last_error", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_alert_delivery_due", "alert_deliveries", ["status", "next_attempt_at"])
    op.create_index("ix_alert_deliveries_alert_id", "alert_deliveries", ["alert_id"])
    op.create_table("daily_reports", sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True), sa.Column("location_id", sa.Uuid(as_uuid=False), sa.ForeignKey("locations.id"), nullable=False), sa.Column("local_date", sa.String(10), nullable=False), sa.Column("timezone", sa.String(60), nullable=False), sa.Column("recipient", sa.String(320), nullable=False), sa.Column("delivery_id", sa.Uuid(as_uuid=False), sa.ForeignKey("alert_deliveries.id")), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("location_id", "local_date", "recipient"))
    op.create_index("ix_daily_reports_location_id", "daily_reports", ["location_id"])
    for table in ("alerts", "alert_reads", "alert_deliveries", "daily_reports"):
        op.execute(sa.text(f'ALTER TABLE public."{table}" ENABLE ROW LEVEL SECURITY'))


def downgrade():
    for table in ("daily_reports", "alert_deliveries", "alert_reads", "alerts"):
        op.drop_table(table)
