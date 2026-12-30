"""Add encrypted Google Calendar account storage."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0002_calendar_accounts"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

def upgrade():
    if "calendar_accounts" in inspect(op.get_bind()).get_table_names():
        return
    op.create_table(
        "calendar_accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("encrypted_refresh_token", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_calendar_accounts_user_id", "calendar_accounts", ["user_id"])

def downgrade():
    if "calendar_accounts" not in inspect(op.get_bind()).get_table_names():
        return
    op.drop_index("ix_calendar_accounts_user_id", table_name="calendar_accounts")
    op.drop_table("calendar_accounts")
