import json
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

