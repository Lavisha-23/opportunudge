from alembic import op
import sqlalchemy as sa

revision = '77aca9c8dbfa'
down_revision = 'c957429a543d'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'user_opportunities',
        sa.Column('relevance_score', sa.Float(), nullable=False, server_default='0')
    )
    op.add_column(
        'user_opportunities',
        sa.Column('urgency_score', sa.Float(), nullable=False, server_default='0')
    )
    op.add_column(
        'user_opportunities',
        sa.Column('priority_score', sa.Float(), nullable=False, server_default='0')
    )


def downgrade():
    op.drop_column('user_opportunities', 'priority_score')
    op.drop_column('user_opportunities', 'urgency_score')
    op.drop_column('user_opportunities', 'relevance_score')
