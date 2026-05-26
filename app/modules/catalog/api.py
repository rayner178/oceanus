from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import AuthenticatedUser
from app.db.session import get_db_session
from app.modules.catalog.repository import CatalogRepository
from app.modules.catalog.schemas import (
    IndicatorCreate,
    IndicatorRead,
    MethodologyCreate,
    MethodologyRead,
    UnitCreate,
    UnitRead,
)
from app.modules.catalog.service import CatalogService

router = APIRouter(prefix="/catalog", tags=["catalog"])


def get_catalog_service(session: AsyncSession = Depends(get_db_session)) -> CatalogService:
    return CatalogService(CatalogRepository(session))


@router.get("/methodologies", response_model=list[MethodologyRead], status_code=status.HTTP_200_OK)
async def list_methodologies(
    skip: int = 0,
    limit: int = 100,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CatalogService = Depends(get_catalog_service),
) -> list[MethodologyRead]:
    return await service.list_methodologies(skip, limit, current_user)


@router.post("/methodologies", response_model=MethodologyRead, status_code=status.HTTP_201_CREATED)
async def create_methodology(
    payload: MethodologyCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CatalogService = Depends(get_catalog_service),
) -> MethodologyRead:
    return await service.create_methodology(payload, current_user)


@router.get("/units", response_model=list[UnitRead], status_code=status.HTTP_200_OK)
async def list_units(
    skip: int = 0,
    limit: int = 100,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CatalogService = Depends(get_catalog_service),
) -> list[UnitRead]:
    return await service.list_units(skip, limit, current_user)


@router.post("/units", response_model=UnitRead, status_code=status.HTTP_201_CREATED)
async def create_unit(
    payload: UnitCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CatalogService = Depends(get_catalog_service),
) -> UnitRead:
    return await service.create_unit(payload, current_user)


@router.get("/indicators", response_model=list[IndicatorRead], status_code=status.HTTP_200_OK)
async def list_indicators(
    skip: int = 0,
    limit: int = 100,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CatalogService = Depends(get_catalog_service),
) -> list[IndicatorRead]:
    return await service.list_indicators(skip, limit, current_user)


@router.post("/indicators", response_model=IndicatorRead, status_code=status.HTTP_201_CREATED)
async def create_indicator(
    payload: IndicatorCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CatalogService = Depends(get_catalog_service),
) -> IndicatorRead:
    return await service.create_indicator(payload, current_user)
