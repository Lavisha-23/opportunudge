"""Create user preferences table."""
from alembic import op
import sqlalchemy as sa

revision = "c957429a543d"
down_revision = "7acc34ad5239"
branch_labels = None
depends_on = None


def upgrade():
    # A new database already has this from 0001_initial.
    if "user_preferences" in sa.inspect(op.get_bind()).get_table_names():
        return

    op.create_table(
        "user_preferences",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "preferred_categories",
            sa.String(300),
            nullable=False,
            server_default="Internship,Job,Hackathon",
        ),
    )
    op.create_index(
        "ix_user_preferences_user_id",
        "user_preferences",
        ["user_id"],
        unique=True,
    )


def downgrade():
    op.drop_index(
        "ix_user_preferences_user_id",
        table_name="user_preferences",
    )
    op.drop_table("user_preferences")
