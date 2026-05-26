from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class MetricQuery(BaseModel):
    indicator_id: str
    site_id: str | None = None
    station_id: str | None = None
    sensor_id: str | None = None
    unit_id: str | None = None
    start_at: datetime
    end_at: datetime
    aggregation: str = "avg"


class MetricPoint(BaseModel):
    bucket: datetime
    value: Decimal


class MetricSeriesResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    organization_id: UUID | str
    indicator_id: UUID | str
    aggregation: str
    points: list[MetricPoint]


class AlertRuleCreate(BaseModel):
    name: str
    indicator_id: str
    unit_id: str | None = None
    operator: str
    threshold: Decimal
    site_id: str | None = None
    station_id: str | None = None
    sensor_id: str | None = None


class AlertRuleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    name: str
    indicator_id: UUID
    unit_id: UUID | None = None
    operator: str
    threshold: Decimal
    is_enabled: bool


class AlertEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    rule_id: UUID
    indicator_id: UUID
    triggered_at: datetime
    observed_value: Decimal
    severity: str
    status: str


class AnomalyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    site_id: UUID | None = None
    station_id: UUID | None = None
    sensor_id: UUID | None = None
    indicator_id: UUID
    observation_time: datetime
    observed_value: Decimal
    threshold_lower: Decimal | None = None
    threshold_upper: Decimal | None = None
    deviation: Decimal
    anomaly_type: str
    created_at: datetime


class ForecastSeriesRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    site_id: UUID | None = None
    station_id: UUID | None = None
    sensor_id: UUID | None = None
    indicator_id: UUID
    forecast_time: datetime
    predicted_value: Decimal
    confidence_lower: Decimal | None = None
    confidence_upper: Decimal | None = None
    algorithm: str
    generated_at: datetime


class AnomalyTrigger(BaseModel):
    indicator_id: str
    sensor_id: str | None = None
    threshold: float = 3.0


class ForecastTrigger(BaseModel):
    indicator_id: str
    sensor_id: str | None = None
    steps: int = 14


class CoralBleachingPredictionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    site_id: UUID | None = None
    sensor_id: UUID | None = None
    prediction_date: datetime
    degree_heating_weeks: Decimal
    sst_anomaly: Decimal
    risk_level: str
    confidence_score: Decimal
    generated_at: datetime


class WaterQualityAnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    site_id: UUID | None = None
    sensor_id: UUID | None = None
    analysis_date: datetime
    wqi_score: Decimal
    wqi_class: str
    dissolved_oxygen: Decimal | None = None
    ph: Decimal | None = None
    turbidity: Decimal | None = None
    temperature: Decimal | None = None
    is_pollution_event: bool
    generated_at: datetime


class BleachingPredictTrigger(BaseModel):
    sensor_id: str
    mmm_threshold: float = 28.0


class WaterQualityPredictTrigger(BaseModel):
    sensor_id: str

