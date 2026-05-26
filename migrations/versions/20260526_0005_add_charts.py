"""add_charts

Revision ID: 20260526_0005
Revises: 20260526_0004
Create Date: 2026-05-26 15:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20260526_0005'
down_revision: Union[str, None] = '20260526_0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create Enum type for ChartType
    chart_type_enum = sa.Enum('png', 'svg', 'html', 'pdf', name='charttype')
    chart_type_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        'charts',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('organization_id', sa.UUID(), nullable=False),
        sa.Column('uploaded_by', sa.UUID(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('description', sa.String(length=1000), nullable=True),
        sa.Column('chart_type', sa.Enum('png', 'svg', 'html', 'pdf', name='charttype'), nullable=False),
        sa.Column('storage_url', sa.String(length=500), nullable=False),
        sa.Column('file_size_bytes', sa.Integer(), nullable=False),
        sa.Column('file_hash', sa.String(length=64), nullable=False),
        sa.Column('tags', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False),
        sa.Column('dataset_id', sa.UUID(), nullable=True),
        sa.Column('r_package', sa.String(length=100), nullable=True),
        sa.Column('is_interactive', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('organization_id', 'id', name='uq_charts_org_id'),
        sa.UniqueConstraint('organization_id', 'file_hash', name='uq_charts_org_hash')
    )

    # Standard Indexes
    op.create_index('ix_charts_organization_id', 'charts', ['organization_id'], unique=False)
    op.create_index('ix_charts_uploaded_by', 'charts', ['uploaded_by'], unique=False)
    op.create_index('ix_charts_chart_type', 'charts', ['chart_type'], unique=False)
    op.create_index('ix_charts_dataset_id', 'charts', ['dataset_id'], unique=False)
    op.create_index('ix_charts_created_at', 'charts', ['created_at'], unique=False)
    op.create_index('ix_charts_is_deleted', 'charts', ['is_deleted'], unique=False)

    # PostgreSQL GIN index on tags (JSONB)
    op.execute("CREATE INDEX ix_charts_tags_gin ON charts USING gin (tags)")


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_charts_tags_gin', table_name='charts')
    op.drop_index('ix_charts_is_deleted', table_name='charts')
    op.drop_index('ix_charts_created_at', table_name='charts')
    op.drop_index('ix_charts_dataset_id', table_name='charts')
    op.drop_index('ix_charts_chart_type', table_name='charts')
    op.drop_index('ix_charts_uploaded_by', table_name='charts')
    op.drop_index('ix_charts_organization_id', table_name='charts')

    # Drop table
    op.drop_table('charts')

    # Drop Enum type
    chart_type_enum = sa.Enum('png', 'svg', 'html', 'pdf', name='charttype')
    chart_type_enum.drop(op.get_bind(), checkfirst=True)
