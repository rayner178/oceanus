"""add_contact_submissions_and_carbon_estimates

Revision ID: d1e2455ed966
Revises: 17c4eacb0dc0
Create Date: 2026-05-28 23:10:48.865969

"""
from typing import Sequence, Union
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'd1e2455ed966'
down_revision: Union[str, None] = '17c4eacb0dc0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create tables
    op.create_table('blue_carbon_estimates',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.Column('mangrove_hectares', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('seagrass_hectares', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('restoration_years', sa.Integer(), nullable=False),
    sa.Column('total_co2_sequestered', sa.Numeric(precision=14, scale=2), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], name=op.f('fk_blue_carbon_estimates_organization_id_organizations'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_blue_carbon_estimates'))
    )
    
    op.create_table('contact_submissions',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('organization', sa.String(length=255), nullable=True),
    sa.Column('message', sa.Text(), nullable=False),
    sa.Column('ip_address', sa.String(length=45), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], name=op.f('fk_contact_submissions_organization_id_organizations'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_contact_submissions'))
    )

    # 2. Seed default carbon estimates dynamically
    connection = op.get_bind()
    
    # Retrieve fundemar organization ID
    fundemar_id = connection.execute(
        sa.text("SELECT id FROM organizations WHERE slug = 'fundemar'")
    ).scalar()
    
    # Retrieve tnc organization ID
    tnc_id = connection.execute(
        sa.text("SELECT id FROM organizations WHERE slug = 'tnc'")
    ).scalar()
    
    if fundemar_id:
        connection.execute(
            sa.text(
                "INSERT INTO blue_carbon_estimates (id, organization_id, mangrove_hectares, seagrass_hectares, restoration_years, total_co2_sequestered, created_at) "
                "VALUES (:id, :org_id, :mangrove, :seagrass, :years, :total, :created_at)"
            ),
            {
                "id": uuid.uuid4(),
                "org_id": fundemar_id,
                "mangrove": Decimal("45.0"),
                "seagrass": Decimal("120.0"),
                "years": 10,
                "total": Decimal("6318.0"),
                "created_at": datetime.now(timezone.utc)
            }
        )
        
    if tnc_id:
        connection.execute(
            sa.text(
                "INSERT INTO blue_carbon_estimates (id, organization_id, mangrove_hectares, seagrass_hectares, restoration_years, total_co2_sequestered, created_at) "
                "VALUES (:id, :org_id, :mangrove, :seagrass, :years, :total, :created_at)"
            ),
            {
                "id": uuid.uuid4(),
                "org_id": tnc_id,
                "mangrove": Decimal("25.0"),
                "seagrass": Decimal("80.0"),
                "years": 10,
                "total": Decimal("3700.0"),
                "created_at": datetime.now(timezone.utc)
            }
        )


def downgrade() -> None:
    op.drop_table('contact_submissions')
    op.drop_table('blue_carbon_estimates')
