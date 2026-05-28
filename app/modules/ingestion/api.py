import json
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.ingestion.exceptions import (
    IngestionFileError,
    IngestionNotFoundError,
    IngestionValidationError,
)
from app.modules.ingestion.repository import IngestionRepository
from app.modules.ingestion.schemas import (
    BulkObservationIngestRequest,
    DatasetCreate,
    DatasetRead,
    DatasetSubmissionResponse,
    IngestionJobRead,
    ManualDatasetSubmissionRequest,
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
from app.modules.ingestion.service import IngestionService

router = APIRouter(prefix="/ingestion", tags=["ingestion"])


def get_ingestion_service(session: AsyncSession = Depends(get_db_session)) -> IngestionService:
    return IngestionService(IngestionRepository(session))


def _raise_ingestion_http_error(exc: Exception) -> None:
    if isinstance(exc, IngestionNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc
    if isinstance(exc, IngestionFileError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message) from exc
    if isinstance(exc, IngestionValidationError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": exc.message, "job_id": exc.job_id, "issues": exc.errors},
        ) from exc
    raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Unexpected ingestion error.") from exc


@router.get("/sites", response_model=list[SiteRead], status_code=status.HTTP_200_OK)
async def list_sites(
    skip: int = 0,
    limit: int = 100,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> list[SiteRead]:
    try:
        return await service.list_sites(skip, limit, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.get("/sites/{site_id}", response_model=SiteRead, status_code=status.HTTP_200_OK)
async def get_site(
    site_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> SiteRead:
    try:
        return await service.get_site(site_id, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.post("/sites", response_model=SiteRead, status_code=status.HTTP_201_CREATED)
async def create_site(
    payload: SiteCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> SiteRead:
    try:
        return await service.create_site(payload, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.get("/sensors", response_model=list[SensorRead], status_code=status.HTTP_200_OK)
async def list_sensors(
    skip: int = 0,
    limit: int = 100,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> list[SensorRead]:
    try:
        return await service.list_sensors(skip, limit, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.post("/sensors", response_model=SensorRead, status_code=status.HTTP_201_CREATED)
async def create_sensor(
    payload: SensorCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> SensorRead:
    try:
        return await service.create_sensor(payload, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.post("/datasets/manual", response_model=DatasetSubmissionResponse, status_code=status.HTTP_201_CREATED)
async def submit_dataset_manually(
    payload: ManualDatasetSubmissionRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> DatasetSubmissionResponse:
    try:
        return await service.submit_manual_dataset(payload, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.post("/datasets/upload", response_model=DatasetSubmissionResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    code: str = Form(...),
    name: str = Form(...),
    description: str | None = Form(None),
    methodology_code: str | None = Form(None),
    source_type: str = Form("file_upload"),
    collection_start_at: datetime | None = Form(None),
    collection_end_at: datetime | None = Form(None),
    attributes: str | None = Form(None),
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
    request: Request = None,
) -> DatasetSubmissionResponse:
    try:
        # Validate MIME type and file extension to ensure secure and valid format
        allowed_types = {
            "text/csv", 
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "application/vnd.ms-excel",
            "text/plain"
        }
        filename = (file.filename or "").lower()
        has_valid_ext = filename.endswith(".csv") or filename.endswith(".xlsx")
        has_valid_mime = file.content_type in allowed_types
        
        if not has_valid_ext and not has_valid_mime:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file format. Only CSV and XLSX are allowed."
            )

        parsed_attributes = json.loads(attributes) if attributes else None
        if parsed_attributes is not None and not isinstance(parsed_attributes, dict):
            raise IngestionFileError("attributes must be a JSON object.")
        dataset = DatasetCreate(
            code=code,
            name=name,
            description=description,
            methodology_code=methodology_code,
            source_type=source_type,
            collection_start_at=collection_start_at,
            collection_end_at=collection_end_at,
            attributes=parsed_attributes,
        )
        return await service.submit_uploaded_dataset(dataset, file, current_user, request)
    except json.JSONDecodeError:
        _raise_ingestion_http_error(IngestionFileError("attributes must be valid JSON."))
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.post("/observations/bulk", response_model=IngestionJobRead, status_code=status.HTTP_202_ACCEPTED)
async def bulk_ingest_observations(
    payload: BulkObservationIngestRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> IngestionJobRead:
    try:
        return await service.ingest_observations(payload, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.get("/datasets", response_model=list[DatasetRead], status_code=status.HTTP_200_OK)
async def list_datasets(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    from sqlalchemy import select
    from app.modules.ingestion.models import Dataset
    import uuid
    org_id = uuid.UUID(current_user.organization_id)
    stmt = select(Dataset).where(Dataset.organization_id == org_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/datasets/{dataset_id}", response_model=DatasetRead, status_code=status.HTTP_200_OK)
async def get_dataset(
    dataset_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> DatasetRead:

    try:
        return await service.get_dataset(dataset_id, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.get("/jobs/{job_id}", response_model=IngestionJobRead, status_code=status.HTTP_200_OK)
async def get_ingestion_job(
    job_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> IngestionJobRead:
    try:
        return await service.get_job(job_id, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.post("/jobs/{job_id}/cancel", status_code=status.HTTP_200_OK)
async def cancel_ingestion_job(
    job_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> dict:
    import uuid
    from datetime import timezone
    org_id = uuid.UUID(current_user.organization_id)
    job_uuid = uuid.UUID(job_id)
    
    job = await service.repository.get_job(org_id, job_uuid)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingestion job not found.")
        
    if job.status not in ["pending", "processing"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only pending or processing jobs can be cancelled.")
        
    job.status = "failed"
    job.error_message = "Cancelado por el usuario."
    job.completed_at = datetime.now(timezone.utc)
    
    await service.repository.commit()
    return {"message": "Job cancelled successfully.", "job_id": job_id}


@router.get("/jobs", status_code=status.HTTP_200_OK)
async def list_ingestion_jobs(
    page: int = 1,
    page_size: int = 50,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
):
    import uuid
    org_id = uuid.UUID(current_user.organization_id)
    skip = (page - 1) * page_size
    
    jobs = await service.repository.list_jobs(org_id, skip=skip, limit=page_size)
    total = await service.repository.count_jobs(org_id)
    
    import math
    total_pages = max(1, math.ceil(total / page_size))
    
    items = []
    for job in jobs:
        items.append({
            "id": str(job.id),
            "dataset_id": str(job.dataset_id) if job.dataset_id else None,
            "source_type": job.source_type,
            "status": job.status,
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "records_received": job.records_received,
            "records_persisted": job.records_persisted,
            "error_message": job.error_message,
        })
        
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages
    }



# CRUD for MarineZone
@router.post("/zones", response_model=ZoneRead, status_code=status.HTTP_201_CREATED)
async def create_zone(
    payload: ZoneCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> ZoneRead:
    try:
        return await service.create_zone(payload, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.get("/zones", response_model=list[ZoneRead], status_code=status.HTTP_200_OK)
async def list_zones(
    skip: int = 0,
    limit: int = 100,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> list[ZoneRead]:
    try:
        return await service.list_zones(skip, limit, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.get("/zones/{zone_id}", response_model=ZoneRead, status_code=status.HTTP_200_OK)
async def get_zone(
    zone_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> ZoneRead:
    try:
        return await service.get_zone(zone_id, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.put("/zones/{zone_id}", response_model=ZoneRead, status_code=status.HTTP_200_OK)
async def update_zone(
    zone_id: str,
    payload: ZoneCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> ZoneRead:
    try:
        return await service.update_zone(zone_id, payload, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.delete("/zones/{zone_id}", status_code=status.HTTP_200_OK)
async def delete_zone(
    zone_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> dict[str, str]:
    try:
        return await service.delete_zone(zone_id, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


# CRUD updates/deletes for MarineSite
@router.put("/sites/{site_id}", response_model=SiteRead, status_code=status.HTTP_200_OK)
async def update_site(
    site_id: str,
    payload: SiteCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> SiteRead:
    try:
        return await service.update_site(site_id, payload, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.delete("/sites/{site_id}", status_code=status.HTTP_200_OK)
async def delete_site(
    site_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> dict[str, str]:
    try:
        return await service.delete_site(site_id, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


# Spatial queries
@router.get("/sites/nearby", response_model=list[SiteRead], status_code=status.HTTP_200_OK)
async def find_sites_nearby(
    longitude: float,
    latitude: float,
    max_distance_meters: float,
    skip: int = 0,
    limit: int = 100,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> list[SiteRead]:
    try:
        return await service.find_sites_nearby(longitude, latitude, max_distance_meters, current_user, skip, limit)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.get("/zones/contains", response_model=list[ZoneRead], status_code=status.HTTP_200_OK)
async def find_zones_containing_point(
    longitude: float,
    latitude: float,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> list[ZoneRead]:
    try:
        return await service.find_zones_containing_point(longitude, latitude, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.post("/stream", response_model=StreamObservationRead, status_code=status.HTTP_201_CREATED)
async def ingest_streaming_observation(
    payload: StreamObservationIngest,
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> StreamObservationRead:
    try:
        return await service.ingest_stream(payload, current_user, request)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.get("/observations", status_code=status.HTTP_200_OK)
async def list_observations(
    site_id: str | None = None,
    sensor_id: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = 1,
    page_size: int = 50,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    from sqlalchemy import select, func
    from app.modules.ingestion.models import Observation, Sensor, MonitoringStation, MarineSite
    from app.modules.catalog.models import Indicator, Unit
    import math

    org_id = uuid.UUID(current_user.organization_id)

    # Base query for data
    stmt = select(
        Observation.observed_at,
        Observation.numeric_value,
        Observation.value_type,
        MarineSite.name.label("site_name"),
        Sensor.sensor_type.label("sensor_type"),
        Sensor.serial_number.label("sensor_serial"),
        Indicator.name.label("indicator_name"),
        Unit.symbol.label("unit_symbol")
    ).join(
        Sensor, Observation.sensor_id == Sensor.id
    ).join(
        MonitoringStation, Sensor.station_id == MonitoringStation.id
    ).join(
        MarineSite, MonitoringStation.site_id == MarineSite.id
    ).join(
        Indicator, Observation.indicator_id == Indicator.id
    ).outerjoin(
        Unit, Observation.unit_id == Unit.id
    ).where(
        Observation.organization_id == org_id
    )

    # Base query for count
    count_stmt = select(func.count()).select_from(Observation).join(
        Sensor, Observation.sensor_id == Sensor.id
    ).join(
        MonitoringStation, Sensor.station_id == MonitoringStation.id
    ).where(
        Observation.organization_id == org_id
    )

    # Apply filters
    if site_id:
        s_uuid = uuid.UUID(site_id)
        stmt = stmt.where(MonitoringStation.site_id == s_uuid)
        count_stmt = count_stmt.where(MonitoringStation.site_id == s_uuid)
    if sensor_id:
        sens_uuid = uuid.UUID(sensor_id)
        stmt = stmt.where(Observation.sensor_id == sens_uuid)
        count_stmt = count_stmt.where(Observation.sensor_id == sens_uuid)
    if date_from:
        stmt = stmt.where(Observation.observed_at >= date_from)
        count_stmt = count_stmt.where(Observation.observed_at >= date_from)
    if date_to:
        stmt = stmt.where(Observation.observed_at <= date_to)
        count_stmt = count_stmt.where(Observation.observed_at <= date_to)

    # Execute count
    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0

    # Paginate and execute
    skip = (page - 1) * page_size
    stmt = stmt.order_by(Observation.observed_at.desc()).offset(skip).limit(page_size)
    result = await db.execute(stmt)
    rows = result.all()

    items = []
    for r in rows:
        items.append({
            "observed_at": r.observed_at.isoformat() if r.observed_at else None,
            "site_name": r.site_name,
            "sensor_type": r.sensor_type,
            "sensor_serial": r.sensor_serial,
            "indicator_name": r.indicator_name,
            "value": float(r.numeric_value) if r.numeric_value is not None else None,
            "unit_symbol": r.unit_symbol
        })

    total_pages = max(1, math.ceil(total / page_size))

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages
    }


@router.get("/observations/export", status_code=status.HTTP_200_OK)
async def export_observations(
    site_id: str | None = None,
    sensor_id: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    from sqlalchemy import select
    from app.modules.ingestion.models import Observation, Sensor, MonitoringStation, MarineSite
    from app.modules.catalog.models import Indicator, Unit
    import csv
    from fastapi.responses import StreamingResponse

    org_id = uuid.UUID(current_user.organization_id)

    stmt = select(
        Observation.observed_at,
        Observation.numeric_value,
        MarineSite.name.label("site_name"),
        Sensor.sensor_type.label("sensor_type"),
        Sensor.serial_number.label("sensor_serial"),
        Indicator.name.label("indicator_name"),
        Unit.symbol.label("unit_symbol")
    ).join(
        Sensor, Observation.sensor_id == Sensor.id
    ).join(
        MonitoringStation, Sensor.station_id == MonitoringStation.id
    ).join(
        MarineSite, MonitoringStation.site_id == MarineSite.id
    ).join(
        Indicator, Observation.indicator_id == Indicator.id
    ).outerjoin(
        Unit, Observation.unit_id == Unit.id
    ).where(
        Observation.organization_id == org_id
    )

    if site_id:
        stmt = stmt.where(MonitoringStation.site_id == uuid.UUID(site_id))
    if sensor_id:
        stmt = stmt.where(Observation.sensor_id == uuid.UUID(sensor_id))
    if date_from:
        stmt = stmt.where(Observation.observed_at >= date_from)
    if date_to:
        stmt = stmt.where(Observation.observed_at <= date_to)

    stmt = stmt.order_by(Observation.observed_at.desc())
    result = await db.execute(stmt)
    rows = result.all()

    # Generate CSV in memory as stream
    def generate():
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Fecha", "Sitio", "Sensor", "Indicador", "Valor", "Unidad"])
        yield output.getvalue()
        output.truncate(0)
        output.seek(0)

        for r in rows:
            writer.writerow([
                r.observed_at.isoformat() if r.observed_at else "",
                r.site_name,
                f"{r.sensor_type} ({r.sensor_serial})",
                r.indicator_name,
                float(r.numeric_value) if r.numeric_value is not None else "",
                r.unit_symbol or ""
            ])
            yield output.getvalue()
            output.truncate(0)
            output.seek(0)

    import io
    return StreamingResponse(generate(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=observations.csv"})


# ── CampanaMonitoreo Endpoints ──────────────────────────────────────────────
@router.get("/campanas", response_model=list[CampanaMonitoreoRead], status_code=status.HTTP_200_OK)
async def list_campanas(
    skip: int = 0,
    limit: int = 100,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> list[CampanaMonitoreoRead]:
    try:
        return await service.list_campanas(skip, limit, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.get("/campanas/{id}", response_model=CampanaMonitoreoRead, status_code=status.HTTP_200_OK)
async def get_campana(
    id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> CampanaMonitoreoRead:
    try:
        return await service.get_campana(str(id), current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.post("/campanas", response_model=CampanaMonitoreoRead, status_code=status.HTTP_201_CREATED)
async def create_campana(
    payload: CampanaMonitoreoCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> CampanaMonitoreoRead:
    try:
        return await service.create_campana(payload, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.put("/campanas/{id}", response_model=CampanaMonitoreoRead, status_code=status.HTTP_200_OK)
async def update_campana(
    id: uuid.UUID,
    payload: CampanaMonitoreoCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> CampanaMonitoreoRead:
    try:
        return await service.update_campana(str(id), payload, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.delete("/campanas/{id}", status_code=status.HTTP_200_OK)
async def delete_campana(
    id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> dict[str, str]:
    try:
        return await service.delete_campana(str(id), current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


# ── TransectoObservacion Endpoints ──────────────────────────────────────────
@router.post("/transectos", response_model=TransectoObservacionRead, status_code=status.HTTP_201_CREATED)
async def create_transecto(
    payload: TransectoObservacionCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> TransectoObservacionRead:
    try:
        return await service.create_transecto(payload, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


@router.get("/campanas/{campana_id}/transectos", response_model=list[TransectoObservacionRead], status_code=status.HTTP_200_OK)
async def list_transectos_by_campana(
    campana_id: uuid.UUID,
    skip: int = 0,
    limit: int = 100,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: IngestionService = Depends(get_ingestion_service),
) -> list[TransectoObservacionRead]:
    try:
        return await service.list_transectos_by_campana(str(campana_id), skip, limit, current_user)
    except (IngestionNotFoundError, IngestionValidationError, IngestionFileError) as exc:
        _raise_ingestion_http_error(exc)


