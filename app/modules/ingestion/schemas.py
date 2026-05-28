from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SiteCreate(BaseModel):
    code: str
    name: str
    region: str
    latitude: float
    longitude: float


class SiteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    code: str
    name: str
    region: str
    latitude: float
    longitude: float
    attributes: dict[str, Any] | None = None

class SensorCreate(BaseModel):
    station_id: str
    sensor_type: str
    serial_number: str | None = None
    configuration: dict[str, Any] | None = None

class SensorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    station_id: UUID
    sensor_type: str
    serial_number: str | None = None
    status: str
    installed_at: datetime | None = None
    calibration_due_at: datetime | None = None
    configuration: dict[str, Any] | None = None


class DatasetCreate(BaseModel):
    code: str
    name: str
    description: str | None = None
    methodology_code: str | None = None
    source_type: str = "manual"
    collection_start_at: datetime | None = None
    collection_end_at: datetime | None = None
    attributes: dict[str, Any] | None = None


class DatasetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID | str
    organization_id: UUID | str
    methodology_id: UUID | None = None
    created_by_user_id: UUID | None = None
    code: str
    name: str
    description: str | None = None
    source_type: str
    status: str
    collection_start_at: datetime | None = None
    collection_end_at: datetime | None = None
    attributes: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime


class IngestionIssue(BaseModel):
    row_number: int
    field: str
    message: str


class ObservationWrite(BaseModel):
    sensor_id: str | None = None
    sensor_serial_number: str | None = None
    indicator_code: str
    methodology_code: str | None = None
    unit_code: str | None = None
    observed_at: datetime
    value: Any | None = None
    numeric_value: float | None = None
    text_value: str | None = None
    boolean_value: bool | None = None
    json_value: dict[str, Any] | None = None
    quality_flag: str | None = None
    payload: dict[str, Any] | str | None = None

    @model_validator(mode="after")
    def validate_source_fields(self) -> "ObservationWrite":
        if not self.sensor_id and not self.sensor_serial_number:
            raise ValueError("Either sensor_id or sensor_serial_number is required.")

        typed_value_count = sum(
            value is not None for value in [self.value, self.numeric_value, self.text_value, self.boolean_value, self.json_value]
        )
        if typed_value_count == 0:
            raise ValueError("At least one value field is required.")
        if typed_value_count > 1:
            raise ValueError("Provide only one value representation per observation.")
        return self


class ManualDatasetSubmissionRequest(BaseModel):
    dataset: DatasetCreate
    data_points: list[ObservationWrite] = Field(min_length=1)


class BulkObservationIngestRequest(BaseModel):
    source_type: str = "manual"
    dataset_code: str | None = None
    dataset_name: str | None = None
    methodology_code: str | None = None
    observations: list[ObservationWrite] = Field(min_length=1)


class IngestionJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    dataset_id: UUID | None = None
    source_type: str
    status: str
    started_at: datetime
    completed_at: datetime | None = None
    records_received: int
    records_persisted: int
    error_message: str | None = None


class DatasetSubmissionResponse(BaseModel):
    dataset: DatasetRead
    job: IngestionJobRead
    issues: list[IngestionIssue] = Field(default_factory=list)


class ZoneCreate(BaseModel):
    code: str
    name: str
    coordinates: list[list[list[float]]]  # [[[lng, lat], ...]] (GeoJSON structure)
    attributes: dict[str, Any] | None = None


class ZoneRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    code: str
    name: str
    coordinates: list[list[list[float]]]
    attributes: dict[str, Any] | None = None
    created_at: datetime


class StreamObservationIngest(BaseModel):
    sensor_id: str
    indicator_id: str
    observed_at: datetime
    numeric_value: float


class StreamObservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: UUID
    sensor_id: UUID
    indicator_id: UUID
    observed_at: datetime
    numeric_value: float
    value_type: str = "numeric"
    ingest_source: str = "streaming"


class CampanaMonitoreoCreate(BaseModel):
    code: str
    name: str
    descripcion: str | None = None
    buzo_lider: str
    condiciones_visibilidad: str | None = None
    fecha_inicio: datetime
    fecha_fin: datetime


class CampanaMonitoreoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    code: str
    name: str
    descripcion: str | None = None
    buzo_lider: str
    condiciones_visibilidad: str | None = None
    fecha_inicio: datetime
    fecha_fin: datetime
    status: str
    created_at: datetime


class TransectoObservacionCreate(BaseModel):
    campana_id: UUID
    sitio_id: UUID
    indicator_id: UUID | None = None
    especie_id: UUID | None = None
    fecha_medicion: datetime
    valor_numerico: float
    notas: str | None = None


class TransectoObservacionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    campana_id: UUID
    sitio_id: UUID
    indicator_id: UUID | None = None
    especie_id: UUID | None = None
    fecha_medicion: datetime
    valor_numerico: float
    notas: str | None = None
    created_at: datetime

