"""Add personal opportunity scores."""
from alembic import op
import sqlalchemy as sa

revision = "77aca9c8dbfa"
down_revision = "c957429a543d"
branch_labels = None
depends_on = None


def upgrade():
    # A new database already has this from 0001_initial.
    columns = [c["name"] for c in sa.inspect(op.get_bind()).get_columns("user_opportunities")]
    if "priority_score" in columns:
        return

    for name in ("relevance_score", "urgency_score", "priority_score"):
        op.add_column(
            "user_opportunities",
            sa.Column(name, sa.Float(), nullable=False, server_default="0"),
        )


def downgrade():
    for name in ("priority_score", "urgency_score", "relevance_score"):
        op.drop_column("user_opportunities", name)