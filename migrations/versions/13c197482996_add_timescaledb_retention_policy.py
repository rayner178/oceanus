"""add_timescaledb_retention_policy

Revision ID: 13c197482996
Revises: 3770a78272ca
Create Date: 2026-05-25 20:45:37.256299

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '13c197482996'
down_revision: Union[str, None] = '3770a78272ca'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Safely apply TimescaleDB data retention policy for 10 years on observations hypertable
    # Only executes if the TimescaleDB extension is active and installed to prevent CI/CD failures.
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM pg_proc WHERE proname = 'add_retention_policy'
            ) THEN
                PERFORM add_retention_policy('observations', INTERVAL '10 years', if_not_exists => true);
            END IF;
        END $$;
    """)


def downgrade() -> None:
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM pg_proc WHERE proname = 'remove_retention_policy'
            ) THEN
                PERFORM remove_retention_policy('observations', if_exists => true);
            END IF;
        END $$;
    """)

