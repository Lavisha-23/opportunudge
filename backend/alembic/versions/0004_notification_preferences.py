
"""Add user notification preferences."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0004_notification_preferences"
down_revision = "0003_reminder_and_imports"
branch_labels = None
depends_on = None


def upgrade():
    tables = inspect(op.get_bind()).get_table_names()

    if "notification_preferences" not in tables:
        op.create_table(
            "notification_preferences",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                unique=True,
            ),
            sa.Column(
                "opportunity_alerts",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            ),
            sa.Column(
                "deadline_reminders",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            ),
            sa.Column(
                "daily_digest",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
            sa.Column(
                "quiet_hours_enabled",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
            sa.Column(
                "quiet_hours_start",
                sa.String(5),
                nullable=False,
                server_default="22:00",
            ),
            sa.Column(
                "quiet_hours_end",
                sa.String(5),
                nullable=False,
                server_default="08:00",
            ),
        )
        op.create_index(
            "ix_notification_preferences_user_id",
            "notification_preferences",
            ["user_id"],
        )


def downgrade():
    if "notification_preferences" in inspect(op.get_bind()).get_table_names():
        op.drop_table("notification_preferences")

