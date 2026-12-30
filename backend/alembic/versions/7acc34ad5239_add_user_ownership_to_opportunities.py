"""Add user ownership to opportunities."""
from alembic import op
import sqlalchemy as sa

revision = "7acc34ad5239"
down_revision = "0004_notification_preferences"
branch_labels = None
depends_on = None


def upgrade():
    # A new database already has this from 0001_initial.
    if "user_id" in [c["name"] for c in sa.inspect(op.get_bind()).get_columns("opportunities")]:
        return

    op.add_column(
        "opportunities",
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_opportunities_user_id",
        "opportunities",
        ["user_id"],
    )


def downgrade():
    op.drop_index(
        "ix_opportunities_user_id",
        table_name="opportunities",
    )
    op.drop_column("opportunities", "user_id")
