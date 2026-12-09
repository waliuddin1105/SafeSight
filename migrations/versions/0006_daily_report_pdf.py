"""Allow daily report PDFs to travel through the email outbox."""

from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("alert_deliveries", sa.Column("attachment_path", sa.String(500), nullable=True))


def downgrade():
    op.drop_column("alert_deliveries", "attachment_path")
