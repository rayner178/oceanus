import json
import os
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status, Response
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.charts.service import ChartService
from app.modules.charts.repository import ChartRepository
from app.modules.charts.schemas import ChartUploadMetadata, ChartRead
from app.modules.charts.models import ChartType

router = APIRouter(prefix="/charts", tags=["charts"])


def get_chart_service(session: AsyncSession = Depends(get_db_session)) -> ChartService:
    return ChartService(ChartRepository(session))


@router.post("/upload", response_model=ChartRead, status_code=status.HTTP_201_CREATED)
async def upload_chart(
    response: Response,
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str | None = Form(None),
    tags: str | None = Form(None),
    dataset_id: uuid.UUID | None = Form(None),
    r_package: str | None = Form(None),
    is_interactive: bool = Form(False),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChartService = Depends(get_chart_service),
) -> ChartRead:
    parsed_tags = []
    if tags:
        try:
            parsed_tags = json.loads(tags)
            if not isinstance(parsed_tags, list):
                parsed_tags = [str(parsed_tags)]
        except Exception:
            parsed_tags = [t.strip() for t in tags.split(",") if t.strip()]

    metadata = ChartUploadMetadata(
        title=title,
        description=description,
        tags=parsed_tags,
        dataset_id=dataset_id,
        r_package=r_package,
        is_interactive=is_interactive,
    )

    file_bytes = await file.read()
    chart, is_duplicate = await service.upload_chart(
        file_bytes=file_bytes,
        filename=file.filename or "",
        content_type=file.content_type or "application/octet-stream",
        metadata=metadata,
        current_user=current_user,
    )
    if is_duplicate:
        response.status_code = status.HTTP_200_OK
        response.headers["X-Duplicate"] = "true"
    return chart


@router.get("", response_model=list[ChartRead], status_code=status.HTTP_200_OK)
async def list_charts(
    chart_type: ChartType | None = None,
    tags: str | None = None,
    dataset_id: uuid.UUID | None = None,
    r_package: str | None = None,
    uploaded_by: uuid.UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    skip: int = 0,
    limit: int = 100,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChartService = Depends(get_chart_service),
) -> list[ChartRead]:
    parsed_tags = [t.strip() for t in tags.split(",") if t.strip()] if tags else None
    return await service.list_charts(
        current_user=current_user,
        chart_type=chart_type,
        tags=parsed_tags,
        dataset_id=dataset_id,
        r_package=r_package,
        uploaded_by=uploaded_by,
        date_from=date_from,
        date_to=date_to,
        skip=skip,
        limit=limit,
    )


@router.get("/tags", response_model=list[str], status_code=status.HTTP_200_OK)
async def get_unique_tags(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChartService = Depends(get_chart_service),
) -> list[str]:
    return await service.get_unique_tags(current_user)


@router.get("/{chart_id}", response_model=ChartRead, status_code=status.HTTP_200_OK)
async def get_chart(
    chart_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChartService = Depends(get_chart_service),
) -> ChartRead:
    return await service.get_chart_metadata_and_url(chart_id, current_user)


@router.delete("/{chart_id}", status_code=status.HTTP_200_OK)
async def delete_chart(
    chart_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChartService = Depends(get_chart_service),
) -> dict:
    await service.delete_chart(chart_id, current_user)
    return {"status": "success", "message": "Chart deleted successfully."}


@router.get("/{chart_id}/download", status_code=status.HTTP_200_OK)
async def download_chart(
    chart_id: uuid.UUID,
    expires: int,
    signature: str,
    service: ChartService = Depends(get_chart_service),
) -> FileResponse:
    # Verify signed URL
    is_valid = service.verify_signed_url(chart_id, expires, signature)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or expired download link."
        )

    chart = await service.get_chart_by_id_unrestricted(chart_id)
    if not chart:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chart not found."
        )

    media_types = {
        ChartType.PNG: "image/png",
        ChartType.SVG: "image/svg+xml",
        ChartType.HTML: "text/html",
        ChartType.PDF: "application/pdf",
    }
    media_type = media_types.get(chart.chart_type, "application/octet-stream")

    return FileResponse(
        path=chart.storage_url,
        media_type=media_type,
        filename=os.path.basename(chart.storage_url),
    )
