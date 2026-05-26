import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, ForeignKeyConstraint, Numeric, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class IndicatorAggregation(Base):
    __tablename__ = "indicator_aggregations"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "site_id"],
            ["marine_sites.organization_id", "marine_sites.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "station_id"],
            ["monitoring_stations.organization_id", "monitoring_stations.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "sensor_id"],
            ["sensors.organization_id", "sensors.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "indicator_id"],
            ["indicators.organization_id", "indicators.id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "unit_id"],
            ["units.organization_id", "units.id"],
            ondelete="SET NULL",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    site_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    station_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    sensor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    indicator_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    unit_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    aggregation_type: Mapped[str] = mapped_column(String(50), nullable=False)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    window_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AlertRule(Base):
    __tablename__ = "alert_rules"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_alert_rules_org_id"),
        ForeignKeyConstraint(
            ["organization_id", "indicator_id"],
            ["indicators.organization_id", "indicators.id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "unit_id"],
            ["units.organization_id", "units.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "site_id"],
            ["marine_sites.organization_id", "marine_sites.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "station_id"],
            ["monitoring_stations.organization_id", "monitoring_stations.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "sensor_id"],
            ["sensors.organization_id", "sensors.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "created_by_user_id"],
            ["users.organization_id", "users.id"],
            ondelete="SET NULL",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    indicator_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    unit_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    operator: Mapped[str] = mapped_column(String(10), nullable=False)
    threshold: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    site_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    station_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    sensor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AlertEvent(Base):
    __tablename__ = "alert_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "rule_id"],
            ["alert_rules.organization_id", "alert_rules.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["organization_id", "indicator_id"],
            ["indicators.organization_id", "indicators.id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "sensor_id"],
            ["sensors.organization_id", "sensors.id"],
            ondelete="SET NULL",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    rule_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    indicator_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    sensor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    observed_value: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    severity: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="open")
    context: Mapped[dict | None] = mapped_column(JSONB, nullable=True)


class Anomaly(Base):
    __tablename__ = "anomalies"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "site_id"],
            ["marine_sites.organization_id", "marine_sites.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "station_id"],
            ["monitoring_stations.organization_id", "monitoring_stations.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "sensor_id"],
            ["sensors.organization_id", "sensors.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "indicator_id"],
            ["indicators.organization_id", "indicators.id"],
            ondelete="RESTRICT",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    site_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    station_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    sensor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    indicator_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    observation_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    observed_value: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    threshold_lower: Mapped[Decimal | None] = mapped_column(Numeric(18, 6), nullable=True)
    threshold_upper: Mapped[Decimal | None] = mapped_column(Numeric(18, 6), nullable=True)
    deviation: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    anomaly_type: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ForecastSeries(Base):
    __tablename__ = "forecast_series"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "site_id"],
            ["marine_sites.organization_id", "marine_sites.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "station_id"],
            ["monitoring_stations.organization_id", "monitoring_stations.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "sensor_id"],
            ["sensors.organization_id", "sensors.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "indicator_id"],
            ["indicators.organization_id", "indicators.id"],
            ondelete="RESTRICT",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    site_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    station_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    sensor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    indicator_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    forecast_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    predicted_value: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    confidence_lower: Mapped[Decimal | None] = mapped_column(Numeric(18, 6), nullable=True)
    confidence_upper: Mapped[Decimal | None] = mapped_column(Numeric(18, 6), nullable=True)
    algorithm: Mapped[str] = mapped_column(String(50), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class CoralBleachingPrediction(Base):
    __tablename__ = "coral_bleaching_predictions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "site_id"],
            ["marine_sites.organization_id", "marine_sites.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "sensor_id"],
            ["sensors.organization_id", "sensors.id"],
            ondelete="SET NULL",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    site_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    sensor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    prediction_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    degree_heating_weeks: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    sst_anomaly: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(50), nullable=False)  # no_stress, watch, warning, alert_level_1, alert_level_2
    confidence_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)  # 0.00 to 100.00
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class WaterQualityAnalysis(Base):
    __tablename__ = "water_quality_analyses"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "site_id"],
            ["marine_sites.organization_id", "marine_sites.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "sensor_id"],
            ["sensors.organization_id", "sensors.id"],
            ondelete="SET NULL",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    site_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    sensor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    analysis_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    wqi_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)  # 0.0 to 100.0
    wqi_class: Mapped[str] = mapped_column(String(50), nullable=False)  # excellent, good, poor, very_poor, unsuitable
    dissolved_oxygen: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    ph: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    turbidity: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    temperature: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    is_pollution_event: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

