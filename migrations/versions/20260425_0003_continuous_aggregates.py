"""continuous_aggregates

Revision ID: 20260425_0003
Revises: 20260425_0002
Create Date: 2026-05-04 19:55:00.000000

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '20260425_0003'
down_revision: str | None = '20260425_0002'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Daily aggregates
    op.execute("""
        CREATE MATERIALIZED VIEW IF NOT EXISTS observation_daily_aggregates
        WITH (timescaledb.continuous) AS
        SELECT
            time_bucket('1 day', observed_at) AS bucket,
            organization_id,
            indicator_id,
            sensor_id,
            avg(numeric_value) AS avg_value,
            min(numeric_value) AS min_value,
            max(numeric_value) AS max_value,
            count(numeric_value) AS count_value
        FROM observations
        WHERE value_type = 'numeric' AND numeric_value IS NOT NULL
        GROUP BY bucket, organization_id, indicator_id, sensor_id
        WITH NO DATA;
    """)

    # Hourly aggregates
    op.execute("""
        CREATE MATERIALIZED VIEW IF NOT EXISTS observation_hourly_aggregates
        WITH (timescaledb.continuous) AS
        SELECT
            time_bucket('1 hour', observed_at) AS bucket,
            organization_id,
            indicator_id,
            sensor_id,
            avg(numeric_value) AS avg_value,
            min(numeric_value) AS min_value,
            max(numeric_value) AS max_value,
            count(numeric_value) AS count_value
        FROM observations
        WHERE value_type = 'numeric' AND numeric_value IS NOT NULL
        GROUP BY bucket, organization_id, indicator_id, sensor_id
        WITH NO DATA;
    """)
    
    # Add refresh policies
    op.execute("""
        SELECT add_continuous_aggregate_policy('observation_daily_aggregates',
            start_offset => INTERVAL '30 days',
            end_offset => INTERVAL '1 day',
            schedule_interval => INTERVAL '1 day');
            
        SELECT add_continuous_aggregate_policy('observation_hourly_aggregates',
            start_offset => INTERVAL '7 days',
            end_offset => INTERVAL '1 hour',
            schedule_interval => INTERVAL '1 hour');
    """)


def downgrade() -> None:
    op.execute("DROP MATERIALIZED VIEW IF EXISTS observation_hourly_aggregates CASCADE;")
    op.execute("DROP MATERIALIZED VIEW IF EXISTS observation_daily_aggregates CASCADE;")
