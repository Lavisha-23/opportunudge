"""Add repeatable reminder state and Android notification ingestion."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0003_reminder_and_imports"
down_revision = "0002_calendar_accounts"
branch_labels = None
depends_on = None

def upgrade():
    columns = {c["name"] for c in inspect(op.get_bind()).get_columns("reminders")}
    with op.batch_alter_table("reminders") as batch:
        if "completed" not in columns:
            batch.add_column(sa.Column("completed", sa.Boolean(), nullable=False, server_default=sa.false()))
        if "repeat_minutes" not in columns:
            batch.add_column(sa.Column("repeat_minutes", sa.Integer(), nullable=False, server_default="1440"))
        if "next_notify_at" not in columns:
            batch.add_column(sa.Column("next_notify_at", sa.DateTime(timezone=True), nullable=True))
        if "last_notified_at" not in columns:
            batch.add_column(sa.Column("last_notified_at", sa.DateTime(timezone=True), nullable=True))
        if "notification_count" not in columns:
            batch.add_column(sa.Column("notification_count", sa.Integer(), nullable=False, server_default="0"))
    op.execute("UPDATE reminders SET next_notify_at = remind_at WHERE sent = false AND next_notify_at IS NULL")
    tables = inspect(op.get_bind()).get_table_names()
    if "imported_notifications" not in tables:
        op.create_table(
            "imported_notifications",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("source_package", sa.String(180), nullable=False),
            sa.Column("source_title", sa.String(300), nullable=False, server_default=""),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("content_hash", sa.String(64), nullable=False, unique=True),
            sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("processed", sa.Boolean(), nullable=False, server_default=sa.false()),
        )
        op.create_index("ix_imported_notifications_user_id", "imported_notifications", ["user_id"])
        op.create_index("ix_imported_notifications_content_hash", "imported_notifications", ["content_hash"])

def downgrade():
    if "imported_notifications" in inspect(op.get_bind()).get_table_names():
        op.drop_table("imported_notifications")
    columns = {c["name"] for c in inspect(op.get_bind()).get_columns("reminders")}
    with op.batch_alter_table("reminders") as batch:
        for name in ["notification_count", "last_notified_at", "next_notify_at", "repeat_minutes", "completed"]:
            if name in columns:
                batch.drop_column(name)
