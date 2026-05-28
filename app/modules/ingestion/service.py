from __future__ import annotations

import csv
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from io import StringIO
from typing import Any
from uuid import UUID

from openpyxl import load_workbook
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.ingestion.exceptions import (
    IngestionFileError,
    IngestionNotFoundError,
    IngestionValidationError,
)
from fastapi import HTTPException
from app.modules.ingestion.models import Dataset, IngestionJob, MarineSite, Observation, Sensor, MarineZone, CampanaMonitoreo, TransectoObservacion
from app.modules.ingestion.repository import IngestionRepository
from app.modules.ingestion.schemas import (
    BulkObservationIngestRequest,
    DatasetCreate,
    DatasetRead,
    DatasetSubmissionResponse,
    IngestionJobRead,
    ManualDatasetSubmissionRequest,
    ObservationWrite,
    SiteCreate,
    SiteRead,
    SensorCreate,
    SensorRead,
    ZoneCreate,
    ZoneRead,
    StreamObservationIngest,
    StreamObservationRead,
    CampanaMonitoreoCreate,
    CampanaMonitoreoRead,
    TransectoObservacionCreate,
    TransectoObservacionRead,
)

from app.core.utils import parse_uuid

ALLOWED_VALUE_TYPES = {"numeric", "text", "boolean", "json"}


@dataclass(slots=True)
class NormalizedObservation:
    sensor_id: UUID
    indicator_id: UUID
    methodology_id: UUID | None
    unit_id: UUID | None
    observed_at: datetime
    value_type: str
    numeric_value: Decimal | None
    text_value: str | None
    boolean_value: bool | None
    json_value: dict[str, Any] | None
    quality_flag: str | None
    payload: dict[str, Any] | None


class IngestionService:
    def __init__(self, repository: IngestionRepository) -> None:
        self.repository = repository

    async def create_site(self, payload: SiteCreate, current_user: AuthenticatedUser) -> SiteRead:
        organization_id = parse_uuid(current_user.organization_id)
        organization = await self.repository.get_organization(organization_id)
        if organization is None:
            raise IngestionNotFoundError("Organization not found.")

        # Dominican Republic Bounding Box Validation (Lat 17.5-20.0, Lon -72.0 to -68.0)
        lat, lon = payload.latitude, payload.longitude
        if not (17.5 <= lat <= 20.0) or not (-72.0 <= lon <= -68.0):
            raise IngestionValidationError(
                "Geographic validation failed.",
                [{"row_number": 0, "field": "latitude/longitude", "message": "Coordinates are outside the Dominican Republic bounding box."}]
            )

        from shapely.geometry import Point
        from geoalchemy2.shape import from_shape
        pt = Point(payload.longitude, payload.latitude)

        site = MarineSite(
            organization_id=organization_id,
            code=payload.code.strip(),
            name=payload.name.strip(),
            region=payload.region.strip(),
            latitude=Decimal(str(payload.latitude)),
            longitude=Decimal(str(payload.longitude)),
            geom=from_shape(pt, srid=4326),
            created_at=datetime.now(timezone.utc),
        )
        try:
            site = await self.repository.create_site(site)
            await self.repository.commit()
            return SiteRead.model_validate(site, from_attributes=True)
        except IntegrityError as exc:
            await self.repository.rollback()
            raise IngestionValidationError(
                "Site could not be created.",
                [{"row_number": 0, "field": "code", "message": "A site with this code already exists for the organization."}],
            ) from exc

    async def list_sites(self, skip: int, limit: int, current_user: AuthenticatedUser) -> list[SiteRead]:
        organization_uuid = parse_uuid(current_user.organization_id)
        sites = await self.repository.list_sites(organization_uuid, skip=skip, limit=limit)
        return [SiteRead.model_validate(site, from_attributes=True) for site in sites]

    async def get_site(self, site_id: str, current_user: AuthenticatedUser) -> SiteRead:
        organization_uuid = parse_uuid(current_user.organization_id)
        site_uuid = parse_uuid(site_id)
        site = await self.repository.get_site(organization_uuid, site_uuid)
        if not site:
            raise IngestionNotFoundError("Site not found.")
        return SiteRead.model_validate(site, from_attributes=True)

    async def create_sensor(self, payload: SensorCreate, current_user: AuthenticatedUser) -> SensorRead:
        organization_id = parse_uuid(current_user.organization_id)
        organization = await self.repository.get_organization(organization_id)
        if organization is None:
            raise IngestionNotFoundError("Organization not found.")

        sensor = Sensor(
            organization_id=organization_id,
            station_id=parse_uuid(payload.station_id),
            sensor_type=payload.sensor_type.strip(),
            serial_number=payload.serial_number.strip() if payload.serial_number else None,
            configuration=payload.configuration,
            installed_at=datetime.now(timezone.utc),
            status="active"
        )
        try:
            sensor = await self.repository.create_sensor(sensor)
            await self.repository.commit()
            return SensorRead.model_validate(sensor, from_attributes=True)
        except IntegrityError as exc:
            await self.repository.rollback()
            raise IngestionValidationError(
                "Sensor could not be created.",
                [{"row_number": 0, "field": "serial_number", "message": "A sensor with this serial number may already exist."}],
            ) from exc

    async def list_sensors(self, skip: int, limit: int, current_user: AuthenticatedUser) -> list[SensorRead]:
        organization_uuid = parse_uuid(current_user.organization_id)
        sensors = await self.repository.list_sensors(organization_uuid, skip=skip, limit=limit)
        return [SensorRead.model_validate(sensor, from_attributes=True) for sensor in sensors]

    async def submit_manual_dataset(
        self,
        payload: ManualDatasetSubmissionRequest,
        current_user: AuthenticatedUser,
    ) -> DatasetSubmissionResponse:
        return await self._ingest_dataset(
            payload.dataset,
            payload.data_points,
            current_user,
            ingest_source=payload.dataset.source_type,
        )

    async def submit_uploaded_dataset(
        self,
        dataset_payload: DatasetCreate,
        file: Any, # UploadFile from fastapi
        current_user: AuthenticatedUser,
        request: Any, # Request from fastapi
    ) -> DatasetSubmissionResponse:
        import shutil
        import tempfile
        
        organization_id = self._parse_uuid(current_user.organization_id, "organization_id")
        created_by_user_id = self._parse_uuid(current_user.id, "user_id")

        os.makedirs(settings.shared_upload_dir, exist_ok=True)
        
        file_suffix = os.path.splitext(file.filename or "")[1] or ".upload"
        temp_fd, temp_path = tempfile.mkstemp(
            suffix=file_suffix,
            dir=settings.shared_upload_dir,
        )
        with os.fdopen(temp_fd, "wb") as temp_out:
            shutil.copyfileobj(file.file, temp_out)
        
        # Create pending job
        job = IngestionJob(
            organization_id=organization_id,
            source_type="file_upload",
            status="pending",
            started_at=datetime.now(timezone.utc),
            records_received=0,
            records_persisted=0,
            requested_by_user_id=created_by_user_id,
        )
        job = await self.repository.create_ingestion_job(job)
        await self.repository.commit()
        
        # Enqueue background processing via ARQ
        redis = getattr(request.app.state, "redis", None)
        if redis:
            await redis.enqueue_job("process_file_background", str(job.id), dataset_payload.model_dump_json(), temp_path, current_user.model_dump())
        else:
            job.status = "failed"
            job.error_message = "Background queue not configured."
            await self.repository.commit()
            
        return DatasetSubmissionResponse(
            dataset=DatasetRead(
                id="pending",
                organization_id=organization_id,
                code=dataset_payload.code,
                name=dataset_payload.name,
                source_type="file_upload",
                status="processing",
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            ),
            job=IngestionJobRead.model_validate(job, from_attributes=True),
            issues=[],
        )

    async def ingest_observations(
        self,
        payload: BulkObservationIngestRequest,
        current_user: AuthenticatedUser,
    ) -> IngestionJobRead:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        dataset_payload = DatasetCreate(
            code=payload.dataset_code or f"bulk-{timestamp}",
            name=payload.dataset_name or f"Bulk Submission {timestamp}",
            methodology_code=payload.methodology_code,
            source_type=payload.source_type,
        )
        submission = await self._ingest_dataset(
            dataset_payload,
            payload.observations,
            current_user,
            ingest_source=payload.source_type,
        )
        return submission.job

    async def get_job(self, job_id: str, current_user: AuthenticatedUser) -> IngestionJobRead:
        job_uuid = self._parse_uuid(job_id, "job_id")
        organization_id = self._parse_uuid(current_user.organization_id, "organization_id")
        job = await self.repository.get_job(organization_id, job_uuid)
        if job is None:
            raise IngestionNotFoundError("Ingestion job not found.")
        return IngestionJobRead.model_validate(job, from_attributes=True)

    async def get_dataset(self, dataset_id: str, current_user: AuthenticatedUser) -> DatasetRead:
        dataset_uuid = self._parse_uuid(dataset_id, "dataset_id")
        organization_id = self._parse_uuid(current_user.organization_id, "organization_id")
        dataset = await self.repository.get_dataset(organization_id, dataset_uuid)
        if dataset is None:
            raise IngestionNotFoundError("Dataset not found.")
        return DatasetRead.model_validate(dataset, from_attributes=True)

    async def _ingest_dataset(
        self,
        dataset_payload: DatasetCreate,
        observations: list[ObservationWrite],
        current_user: AuthenticatedUser,
        ingest_source: str,
    ) -> DatasetSubmissionResponse:
        organization_id = self._parse_uuid(current_user.organization_id, "organization_id")
        organization = await self.repository.get_organization(organization_id)
        if organization is None:
            raise IngestionNotFoundError("Organization not found.")

        created_by_user_id: UUID | None = None
        try:
            candidate_user_id = self._parse_uuid(current_user.id, "user_id")
            user = await self.repository.get_user(organization_id, candidate_user_id)
            if user is not None:
                created_by_user_id = candidate_user_id
        except IngestionValidationError:
            created_by_user_id = None

        job = IngestionJob(
            organization_id=organization_id,
            source_type=ingest_source,
            status="processing",
            started_at=datetime.now(timezone.utc),
            records_received=len(observations),
            records_persisted=0,
            requested_by_user_id=created_by_user_id,
        )
        job = await self.repository.create_ingestion_job(job)
        await self.repository.commit()

        try:
            methodology, normalized_observations = await self._validate_and_normalize(
                organization_id,
                dataset_payload.methodology_code,
                observations,
                job_id=str(job.id),
            )
            now = datetime.now(timezone.utc)
            dataset = Dataset(
                organization_id=organization_id,
                methodology_id=methodology.id if methodology else None,
                created_by_user_id=created_by_user_id,
                code=dataset_payload.code.strip(),
                name=dataset_payload.name.strip(),
                description=dataset_payload.description.strip() if dataset_payload.description else None,
                source_type=dataset_payload.source_type,
                status="published",
                collection_start_at=dataset_payload.collection_start_at,
                collection_end_at=dataset_payload.collection_end_at,
                attributes=dataset_payload.attributes,
                created_at=now,
                updated_at=now,
            )
            dataset = await self.repository.create_dataset(dataset)

            db_observations = [
                Observation(
                    organization_id=organization_id,
                    dataset_id=dataset.id,
                    sensor_id=item.sensor_id,
                    indicator_id=item.indicator_id,
                    methodology_id=item.methodology_id,
                    unit_id=item.unit_id,
                    observed_at=item.observed_at,
                    value_type=item.value_type,
                    numeric_value=item.numeric_value,
                    text_value=item.text_value,
                    boolean_value=item.boolean_value,
                    json_value=item.json_value,
                    quality_flag=item.quality_flag,
                    ingest_source=ingest_source,
                    payload=item.payload,
                )
                for item in normalized_observations
            ]
            await self.repository.bulk_create_observations(db_observations)
            observed_at_values = [item.observed_at for item in normalized_observations]
            await self.repository.refresh_observation_aggregates(
                min(observed_at_values),
                max(observed_at_values),
            )

            job.dataset_id = dataset.id
            job.status = "completed"
            job.completed_at = datetime.now(timezone.utc)
            job.records_persisted = len(db_observations)
            job.error_message = None
            await self.repository.commit()

            return DatasetSubmissionResponse(
                dataset=DatasetRead.model_validate(dataset, from_attributes=True),
                job=IngestionJobRead.model_validate(job, from_attributes=True),
                issues=[],
            )
        except IngestionValidationError as exc:
            await self.repository.rollback()
            job.status = "failed"
            job.completed_at = datetime.now(timezone.utc)
            job.records_persisted = 0
            job.error_message = exc.message
            await self.repository.commit()
            raise IngestionValidationError(exc.message, exc.errors, job_id=str(job.id)) from exc
        except IntegrityError as exc:
            await self.repository.rollback()
            job.status = "failed"
            job.completed_at = datetime.now(timezone.utc)
            job.records_persisted = 0
            job.error_message = "Dataset or observation persistence failed."
            await self.repository.commit()
            raise IngestionValidationError(
                "Dataset persistence failed.",
                [{"row_number": 0, "field": "dataset.code", "message": "Dataset code must be unique within the organization."}],
                job_id=str(job.id),
            ) from exc
        except Exception as exc:
            await self.repository.rollback()
            job.status = "failed"
            job.completed_at = datetime.now(timezone.utc)
            job.records_persisted = 0
            job.error_message = "Unexpected ingestion error."
            await self.repository.commit()
            raise IngestionFileError("Unexpected ingestion error.") from exc

    async def _validate_and_normalize(
        self,
        organization_id: UUID,
        dataset_methodology_code: str | None,
        observations: list[ObservationWrite],
        job_id: str,
    ) -> tuple[Any | None, list[NormalizedObservation]]:
        methodology_codes = {
            code.strip()
            for code in [dataset_methodology_code, *[item.methodology_code for item in observations]]
            if code
        }
        indicator_codes = {item.indicator_code.strip() for item in observations}
        unit_codes = {item.unit_code.strip() for item in observations if item.unit_code}
        sensor_ids = {
            self._parse_uuid(item.sensor_id, "sensor_id")
            for item in observations
            if item.sensor_id and self._looks_like_uuid(item.sensor_id)
        }
        sensor_serials = {item.sensor_serial_number.strip() for item in observations if item.sensor_serial_number}

        methodologies = await self.repository.get_methodologies_by_codes(organization_id, methodology_codes)
        indicators = await self.repository.get_indicators_by_codes(organization_id, indicator_codes)
        units = await self.repository.get_units_by_codes(organization_id, unit_codes)
        sensors_by_id = await self.repository.get_sensors_by_ids(organization_id, sensor_ids)
        sensors_by_serial = await self.repository.get_sensors_by_serials(organization_id, sensor_serials)

        dataset_methodology = None
        if dataset_methodology_code:
            dataset_methodology = methodologies.get(dataset_methodology_code.strip())
            if dataset_methodology is None:
                raise IngestionValidationError(
                    "Dataset methodology could not be found.",
                    [{"row_number": 0, "field": "dataset.methodology_code", "message": "Unknown methodology code."}],
                    job_id=job_id,
                )

        issues: list[dict] = []
        normalized: list[NormalizedObservation] = []

        for row_number, item in enumerate(observations, start=1):
            try:
                indicator = indicators.get(item.indicator_code.strip())
                if indicator is None:
                    raise ValueError("Unknown indicator code.")

                row_methodology = None
                if item.methodology_code:
                    row_methodology = methodologies.get(item.methodology_code.strip())
                    if row_methodology is None:
                        raise ValueError("Unknown row methodology code.")

                effective_methodology = row_methodology or dataset_methodology
                if indicator.methodology_id and effective_methodology and indicator.methodology_id != effective_methodology.id:
                    raise ValueError("Indicator does not belong to the supplied methodology.")

                unit = None
                if item.unit_code:
                    unit = units.get(item.unit_code.strip())
                    if unit is None:
                        raise ValueError("Unknown unit code.")
                elif indicator.default_unit_id:
                    unit = next((candidate for candidate in units.values() if candidate.id == indicator.default_unit_id), None)

                sensor = None
                if item.sensor_id:
                    sensor = sensors_by_id.get(self._parse_row_uuid(item.sensor_id, "sensor_id"))
                elif item.sensor_serial_number:
                    sensor = sensors_by_serial.get(item.sensor_serial_number.strip())
                if sensor is None:
                    raise ValueError("Unknown sensor reference.")

                normalized_value = self._normalize_value(indicator.value_type, item)
                normalized_payload = self._normalize_payload(item.payload)

                normalized.append(
                    NormalizedObservation(
                        sensor_id=sensor.id,
                        indicator_id=indicator.id,
                        methodology_id=effective_methodology.id if effective_methodology else indicator.methodology_id,
                        unit_id=unit.id if unit else indicator.default_unit_id,
                        observed_at=item.observed_at.astimezone(timezone.utc)
                        if item.observed_at.tzinfo
                        else item.observed_at.replace(tzinfo=timezone.utc),
                        value_type=indicator.value_type,
                        numeric_value=normalized_value["numeric_value"],
                        text_value=normalized_value["text_value"],
                        boolean_value=normalized_value["boolean_value"],
                        json_value=normalized_value["json_value"],
                        quality_flag=item.quality_flag.strip() if item.quality_flag else None,
                        payload=normalized_payload,
                    )
                )
            except ValueError as exc:
                issues.append({"row_number": row_number, "field": "row", "message": str(exc)})

        if issues:
            raise IngestionValidationError("Submission validation failed.", issues, job_id=job_id)

        return dataset_methodology, normalized

    def _normalize_value(self, indicator_value_type: str, item: ObservationWrite) -> dict[str, Any]:
        if indicator_value_type not in ALLOWED_VALUE_TYPES:
            raise ValueError(f"Unsupported indicator value type '{indicator_value_type}'.")

        raw_value = item.value
        if raw_value is None:
            raw_value = item.numeric_value
        if raw_value is None:
            raw_value = item.text_value
        if raw_value is None:
            raw_value = item.boolean_value
        if raw_value is None:
            raw_value = item.json_value

        if indicator_value_type == "numeric":
            try:
                numeric_value = Decimal(str(raw_value))
            except (InvalidOperation, ValueError, TypeError) as exc:
                raise ValueError("Numeric indicator requires a numeric value.") from exc
            return {
                "numeric_value": numeric_value,
                "text_value": None,
                "boolean_value": None,
                "json_value": None,
            }

        if indicator_value_type == "text":
            text_value = str(raw_value).strip()
            if not text_value:
                raise ValueError("Text indicator requires a non-empty value.")
            return {
                "numeric_value": None,
                "text_value": text_value,
                "boolean_value": None,
                "json_value": None,
            }

        if indicator_value_type == "boolean":
            return {
                "numeric_value": None,
                "text_value": None,
                "boolean_value": self._parse_boolean(raw_value),
                "json_value": None,
            }

        json_value = raw_value
        if isinstance(raw_value, str):
            try:
                json_value = json.loads(raw_value)
            except json.JSONDecodeError as exc:
                raise ValueError("JSON indicator requires a valid JSON object.") from exc
        if not isinstance(json_value, dict):
            raise ValueError("JSON indicator requires an object value.")
        return {
            "numeric_value": None,
            "text_value": None,
            "boolean_value": None,
            "json_value": json_value,
        }

    def _normalize_payload(self, payload: dict[str, Any] | str | None) -> dict[str, Any] | None:
        if payload is None:
            return None
        if isinstance(payload, dict):
            return payload
        try:
            parsed = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise ValueError("Payload must be valid JSON.") from exc
        if not isinstance(parsed, dict):
            raise ValueError("Payload must resolve to a JSON object.")
        return parsed

    def _parse_file(self, filename: str, file_obj: Any) -> list[dict[str, Any]]:
        lower_name = filename.lower()
        if lower_name.endswith(".csv"):
            import codecs
            # Stream directly from the file object
            reader = csv.DictReader(codecs.iterdecode(file_obj, "utf-8-sig"))
            rows = [self._normalize_row_keys(row) for row in reader if any(value not in (None, "") for value in row.values())]
            if not rows:
                raise IngestionFileError("The uploaded CSV is empty.")
            return rows
        if lower_name.endswith(".xlsx"):
            workbook = load_workbook(filename=file_obj, read_only=True, data_only=True)
            sheet = workbook.active
            rows = list(sheet.iter_rows(values_only=True))
            if not rows:
                raise IngestionFileError("The uploaded workbook is empty.")
            headers = [self._normalize_header_value(value) for value in rows[0]]
            normalized_rows: list[dict[str, Any]] = []
            for row in rows[1:]:
                row_dict = {headers[index]: row[index] for index in range(len(headers)) if headers[index]}
                if any(value not in (None, "") for value in row_dict.values()):
                    normalized_rows.append(self._normalize_row_keys(row_dict))
            if not normalized_rows:
                raise IngestionFileError("The uploaded workbook does not contain data rows.")
            return normalized_rows
        raise IngestionFileError("Unsupported file format. Use CSV or XLSX.")

    def _normalize_row_keys(self, row: dict[str, Any]) -> dict[str, Any]:
        normalized: dict[str, Any] = {}
        for key, value in row.items():
            if key is None:
                continue
            normalized_key = self._normalize_header_value(key)
            normalized[normalized_key] = value
        return normalized

    def _normalize_header_value(self, value: Any) -> str:
        if value is None:
            return ""
        return str(value).strip().lower().replace(" ", "_")

    def _parse_uuid(self, value: str | None, field_name: str) -> UUID:
        if not value:
            raise IngestionValidationError(
                f"Missing {field_name}.",
                [{"row_number": 0, "field": field_name, "message": "A UUID value is required."}],
            )
        try:
            return UUID(str(value))
        except ValueError as exc:
            raise IngestionValidationError(
                f"Invalid {field_name}.",
                [{"row_number": 0, "field": field_name, "message": "Value must be a valid UUID."}],
            ) from exc

    def _parse_row_uuid(self, value: str | None, field_name: str) -> UUID:
        try:
            return self._parse_uuid(value, field_name)
        except IngestionValidationError as exc:
            message = exc.errors[0]["message"] if exc.errors else exc.message
            raise ValueError(message) from exc

    def _looks_like_uuid(self, value: str | None) -> bool:
        if not value:
            return False
        try:
            UUID(str(value))
        except ValueError:
            return False
        return True

    def _parse_boolean(self, value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"true", "1", "yes", "y"}:
                return True
            if normalized in {"false", "0", "no", "n"}:
                return False
        if isinstance(value, (int, float)):
            if value == 1:
                return True
            if value == 0:
                return False
        raise ValueError("Boolean indicator requires a boolean-compatible value.")

    # CRUD for MarineZone
    async def create_zone(self, payload: ZoneCreate, current_user: AuthenticatedUser) -> ZoneRead:
        org_id = parse_uuid(current_user.organization_id)
        organization = await self.repository.get_organization(org_id)
        if organization is None:
            raise IngestionNotFoundError("Organization not found.")

        from shapely.geometry import Polygon
        from geoalchemy2.shape import from_shape
        poly = Polygon(payload.coordinates[0])
        geom = from_shape(poly, srid=4326)

        zone = MarineZone(
            organization_id=org_id,
            code=payload.code.strip(),
            name=payload.name.strip(),
            geom=geom,
            attributes=payload.attributes,
            created_at=datetime.now(timezone.utc),
        )
        try:
            zone = await self.repository.create_zone(zone)
            await self.repository.commit()
            
            from geoalchemy2.shape import to_shape
            sh_poly = to_shape(zone.geom)
            coords = [list(list(c) for c in sh_poly.exterior.coords)]
            
            return ZoneRead(
                id=zone.id,
                organization_id=zone.organization_id,
                code=zone.code,
                name=zone.name,
                coordinates=coords,
                attributes=zone.attributes,
                created_at=zone.created_at,
            )
        except Exception as e:
            await self.repository.rollback()
            raise IngestionValidationError("Zone could not be created.", [{"row_number": 0, "field": "code", "message": str(e)}])

    async def get_zone(self, zone_id: str, current_user: AuthenticatedUser) -> ZoneRead:
        org_id = parse_uuid(current_user.organization_id)
        zone_uuid = parse_uuid(zone_id)
        zone = await self.repository.get_zone(org_id, zone_uuid)
        if not zone:
            raise IngestionNotFoundError("Zone not found.")
            
        from geoalchemy2.shape import to_shape
        sh_poly = to_shape(zone.geom)
        coords = [list(list(c) for c in sh_poly.exterior.coords)]
        
        return ZoneRead(
            id=zone.id,
            organization_id=zone.organization_id,
            code=zone.code,
            name=zone.name,
            coordinates=coords,
            attributes=zone.attributes,
            created_at=zone.created_at,
        )

    async def list_zones(self, skip: int, limit: int, current_user: AuthenticatedUser) -> list[ZoneRead]:
        org_id = parse_uuid(current_user.organization_id)
        zones = await self.repository.list_zones(org_id, skip=skip, limit=limit)
        
        result = []
        from geoalchemy2.shape import to_shape
        for zone in zones:
            sh_poly = to_shape(zone.geom)
            coords = [list(list(c) for c in sh_poly.exterior.coords)]
            result.append(ZoneRead(
                id=zone.id,
                organization_id=zone.organization_id,
                code=zone.code,
                name=zone.name,
                coordinates=coords,
                attributes=zone.attributes,
                created_at=zone.created_at,
            ))
        return result

    async def delete_zone(self, zone_id: str, current_user: AuthenticatedUser) -> dict[str, str]:
        org_id = parse_uuid(current_user.organization_id)
        zone_uuid = parse_uuid(zone_id)
        try:
            success = await self.repository.delete_zone(org_id, zone_uuid)
            if not success:
                raise IngestionNotFoundError("Zone not found.")
            await self.repository.commit()
            return {"status": "success", "message": "Zone deleted successfully."}
        except Exception as e:
            await self.repository.rollback()
            raise HTTPException(status_code=400, detail=str(e))

    async def update_zone(self, zone_id: str, payload: ZoneCreate, current_user: AuthenticatedUser) -> ZoneRead:
        org_id = parse_uuid(current_user.organization_id)
        zone_uuid = parse_uuid(zone_id)
        try:
            zone = await self.repository.update_zone(org_id, zone_uuid, name=payload.name, coordinates=payload.coordinates, attributes=payload.attributes)
            if not zone:
                raise IngestionNotFoundError("Zone not found.")
            await self.repository.commit()
            
            from geoalchemy2.shape import to_shape
            sh_poly = to_shape(zone.geom)
            coords = [list(list(c) for c in sh_poly.exterior.coords)]
            
            return ZoneRead(
                id=zone.id,
                organization_id=zone.organization_id,
                code=zone.code,
                name=zone.name,
                coordinates=coords,
                attributes=zone.attributes,
                created_at=zone.created_at,
            )
        except Exception as e:
            await self.repository.rollback()
            raise HTTPException(status_code=400, detail=str(e))

    # CRUD for MarineSite deletion/update
    async def delete_site(self, site_id: str, current_user: AuthenticatedUser) -> dict[str, str]:
        org_id = parse_uuid(current_user.organization_id)
        site_uuid = parse_uuid(site_id)
        try:
            success = await self.repository.delete_site(org_id, site_uuid)
            if not success:
                raise IngestionNotFoundError("Site not found.")
            await self.repository.commit()
            return {"status": "success", "message": "Site deleted successfully."}
        except Exception as e:
            await self.repository.rollback()
            raise HTTPException(status_code=400, detail=str(e))

    async def update_site(self, site_id: str, payload: SiteCreate, current_user: AuthenticatedUser) -> SiteRead:
        org_id = parse_uuid(current_user.organization_id)
        site_uuid = parse_uuid(site_id)
        # Dominican Republic Bounding Box Validation (Lat 17.5-20.0, Lon -72.0 to -68.0)
        lat, lon = payload.latitude, payload.longitude
        if not (17.5 <= lat <= 20.0) or not (-72.0 <= lon <= -68.0):
            raise HTTPException(
                status_code=400,
                detail="Coordinates are outside the Dominican Republic bounding box."
            )

        try:
            site = await self.repository.update_site(org_id, site_uuid, name=payload.name, region=payload.region, latitude=payload.latitude, longitude=payload.longitude)
            if not site:
                raise IngestionNotFoundError("Site not found.")
            await self.repository.commit()
            return SiteRead.model_validate(site, from_attributes=True)
        except Exception as e:
            await self.repository.rollback()
            raise HTTPException(status_code=400, detail=str(e))

    # Spatial service queries
    async def find_sites_nearby(self, longitude: float, latitude: float, max_distance_meters: float, current_user: AuthenticatedUser, skip: int = 0, limit: int = 100) -> list[SiteRead]:
        org_id = parse_uuid(current_user.organization_id)
        sites = await self.repository.find_sites_nearby(org_id, longitude, latitude, max_distance_meters, skip=skip, limit=limit)
        return [SiteRead.model_validate(site, from_attributes=True) for site in sites]

    async def find_zones_containing_point(self, longitude: float, latitude: float, current_user: AuthenticatedUser) -> list[ZoneRead]:
        org_id = parse_uuid(current_user.organization_id)
        zones = await self.repository.find_zones_containing_point(org_id, longitude, latitude)
        
        result = []
        from geoalchemy2.shape import to_shape
        for zone in zones:
            sh_poly = to_shape(zone.geom)
            coords = [list(list(c) for c in sh_poly.exterior.coords)]
            result.append(ZoneRead(
                id=zone.id,
                organization_id=zone.organization_id,
                code=zone.code,
                name=zone.name,
                coordinates=coords,
                attributes=zone.attributes,
                created_at=zone.created_at,
            ))
        return result

    async def ingest_stream(
        self,
        payload: StreamObservationIngest,
        current_user: AuthenticatedUser,
        request: Any
    ) -> StreamObservationRead:
        organization_id = self._parse_uuid(current_user.organization_id, "organization_id")
        sensor_id = self._parse_uuid(payload.sensor_id, "sensor_id")
        indicator_id = self._parse_uuid(payload.indicator_id, "indicator_id")
        
        # 1. Verify sensor and get station
        sensor = await self.repository.session.get(Sensor, sensor_id)
        if not sensor or sensor.organization_id != organization_id:
            raise IngestionNotFoundError("Sensor not found or access denied.")
            
        from app.modules.ingestion.models import MonitoringStation
        station = await self.repository.session.get(MonitoringStation, sensor.station_id)
        if not station:
            raise IngestionNotFoundError("Associated monitoring station not found.")
            
        # 2. Check/create default streaming dataset
        from app.modules.ingestion.models import Dataset
        from sqlalchemy import select
        stmt = select(Dataset).where(
            Dataset.organization_id == organization_id,
            Dataset.code == "rt-streaming"
        )
        result = await self.repository.session.execute(stmt)
        dataset = result.scalar_one_or_none()
        
        if not dataset:
            now = datetime.now(timezone.utc)
            dataset = Dataset(
                organization_id=organization_id,
                code="rt-streaming",
                name="Real-Time Streaming Dataset",
                description="Default dataset for real-time sensor streaming data.",
                source_type="streaming",
                status="published",
                created_at=now,
                updated_at=now
            )
            self.repository.session.add(dataset)
            await self.repository.session.flush()
            
        # 3. Create observation
        observation = Observation(
            organization_id=organization_id,
            dataset_id=dataset.id,
            sensor_id=sensor_id,
            indicator_id=indicator_id,
            observed_at=payload.observed_at,
            value_type="numeric",
            numeric_value=Decimal(str(payload.numeric_value)),
            ingest_source="streaming",
            quality_flag="passed"
        )
        self.repository.session.add(observation)
        await self.repository.session.flush()
        await self.repository.session.commit()
        
        # 4. Publish message to Redis Pub/Sub for WebSockets
        redis = getattr(request.app.state, "redis", None)
        if redis:
            event = {
                "type": "observation_received",
                "data": {
                    "id": str(observation.id) if hasattr(observation, "id") else None,
                    "organization_id": str(organization_id),
                    "sensor_id": str(sensor_id),
                    "indicator_id": str(indicator_id),
                    "observed_at": observation.observed_at.isoformat(),
                    "numeric_value": float(payload.numeric_value)
                }
            }
            await redis.publish(
                f"org:{str(organization_id)}:observations",
                json.dumps(event)
            )
            # Enqueue alert evaluation asynchronously immediately
            await redis.enqueue_job("evaluate_alert_rules")
            
        return StreamObservationRead(
            id=getattr(observation, "id", None) or 0,
            organization_id=organization_id,
            sensor_id=sensor_id,
            indicator_id=indicator_id,
            observed_at=payload.observed_at,
            numeric_value=payload.numeric_value
        )

    # CampanaMonitoreo service CRUD
    async def create_campana(self, payload: CampanaMonitoreoCreate, current_user: AuthenticatedUser) -> CampanaMonitoreoRead:
        organization_id = parse_uuid(current_user.organization_id)
        
        # Verify idempotency/code uniqueness
        existing = await self.repository.get_campana_by_code(organization_id, payload.code.strip())
        if existing:
            raise IngestionValidationError(
                "Campaign could not be created.",
                [{"row_number": 0, "field": "code", "message": "A campaign with this code already exists for the organization."}],
            )

        campana = CampanaMonitoreo(
            organization_id=organization_id,
            code=payload.code.strip(),
            name=payload.name.strip(),
            descripcion=payload.descripcion.strip() if payload.descripcion else None,
            buzo_lider=payload.buzo_lider.strip(),
            condiciones_visibilidad=payload.condiciones_visibilidad.strip() if payload.condiciones_visibilidad else None,
            fecha_inicio=payload.fecha_inicio,
            fecha_fin=payload.fecha_fin,
            status="draft",
            created_at=datetime.utcnow()
        )
        try:
            campana = await self.repository.create_campana(campana)
            await self.repository.commit()
            return CampanaMonitoreoRead.model_validate(campana, from_attributes=True)
        except Exception as e:
            await self.repository.rollback()
            raise HTTPException(status_code=400, detail=str(e))

    async def get_campana(self, campana_id: str, current_user: AuthenticatedUser) -> CampanaMonitoreoRead:
        organization_id = parse_uuid(current_user.organization_id)
        campana_uuid = parse_uuid(campana_id)
        campana = await self.repository.get_campana(organization_id, campana_uuid)
        if not campana:
            raise IngestionNotFoundError("Campaign not found.")
        return CampanaMonitoreoRead.model_validate(campana, from_attributes=True)

    async def list_campanas(self, skip: int, limit: int, current_user: AuthenticatedUser) -> list[CampanaMonitoreoRead]:
        organization_id = parse_uuid(current_user.organization_id)
        campanas = await self.repository.list_campanas(organization_id, skip=skip, limit=limit)
        return [CampanaMonitoreoRead.model_validate(c, from_attributes=True) for c in campanas]

    async def update_campana(self, campana_id: str, payload: CampanaMonitoreoCreate, current_user: AuthenticatedUser) -> CampanaMonitoreoRead:
        organization_id = parse_uuid(current_user.organization_id)
        campana_uuid = parse_uuid(campana_id)
        try:
            campana = await self.repository.update_campana(
                organization_id,
                campana_uuid,
                name=payload.name.strip(),
                descripcion=payload.descripcion.strip() if payload.descripcion else None,
                buzo_lider=payload.buzo_lider.strip(),
                condiciones_visibilidad=payload.condiciones_visibilidad.strip() if payload.condiciones_visibilidad else None,
                fecha_inicio=payload.fecha_inicio,
                fecha_fin=payload.fecha_fin
            )
            if not campana:
                raise IngestionNotFoundError("Campaign not found.")
            await self.repository.commit()
            return CampanaMonitoreoRead.model_validate(campana, from_attributes=True)
        except IngestionNotFoundError:
            await self.repository.rollback()
            raise
        except Exception as e:
            await self.repository.rollback()
            raise HTTPException(status_code=400, detail=str(e))

    async def delete_campana(self, campana_id: str, current_user: AuthenticatedUser) -> dict[str, str]:
        organization_id = parse_uuid(current_user.organization_id)
        campana_uuid = parse_uuid(campana_id)
        try:
            success = await self.repository.delete_campana(organization_id, campana_uuid)
            if not success:
                raise IngestionNotFoundError("Campaign not found.")
            await self.repository.commit()
            return {"status": "success", "message": "Campaign deleted successfully."}
        except IngestionNotFoundError:
            await self.repository.rollback()
            raise
        except Exception as e:
            await self.repository.rollback()
            raise HTTPException(status_code=400, detail=str(e))

    # TransectoObservacion service methods
    async def create_transecto(self, payload: TransectoObservacionCreate, current_user: AuthenticatedUser) -> TransectoObservacionRead:
        organization_id = parse_uuid(current_user.organization_id)
        
        # Verify campaign exists
        campana = await self.repository.get_campana(organization_id, payload.campana_id)
        if not campana:
            raise IngestionNotFoundError("Campaign not found.")

        # Verify site exists
        site = await self.repository.get_site(organization_id, payload.sitio_id)
        if not site:
            raise IngestionNotFoundError("Site not found.")

        transecto = TransectoObservacion(
            organization_id=organization_id,
            campana_id=payload.campana_id,
            sitio_id=payload.sitio_id,
            indicator_id=payload.indicator_id,
            especie_id=payload.especie_id,
            fecha_medicion=payload.fecha_medicion,
            valor_numerico=Decimal(str(payload.valor_numerico)),
            notas=payload.notas.strip() if payload.notas else None,
            created_at=datetime.utcnow()
        )
        try:
            transecto = await self.repository.create_transecto(transecto)
            await self.repository.commit()
            return TransectoObservacionRead.model_validate(transecto, from_attributes=True)
        except IngestionNotFoundError:
            await self.repository.rollback()
            raise
        except Exception as e:
            await self.repository.rollback()
            raise HTTPException(status_code=400, detail=str(e))

    async def list_transectos_by_campana(self, campana_id: str, skip: int, limit: int, current_user: AuthenticatedUser) -> list[TransectoObservacionRead]:
        organization_id = parse_uuid(current_user.organization_id)
        campana_uuid = parse_uuid(campana_id)
        
        campana = await self.repository.get_campana(organization_id, campana_uuid)
        if not campana:
            raise IngestionNotFoundError("Campaign not found.")

        transectos = await self.repository.list_transectos_by_campana(organization_id, campana_uuid, skip=skip, limit=limit)
        return [TransectoObservacionRead.model_validate(t, from_attributes=True) for t in transectos]
