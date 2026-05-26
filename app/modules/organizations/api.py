from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.modules.organizations.repository import OrganizationRepository
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.auth.dependencies import get_current_user, require_superadmin
from app.modules.organizations.schemas import (
    OrganizationCreate,
    OrganizationListResponse,
    OrganizationRead,
    OrganizationUpdate,
)
from app.modules.organizations.service import OrganizationService

router = APIRouter(prefix="/organizations", tags=["organizations"])

def get_organization_service(session: AsyncSession = Depends(get_db_session)) -> OrganizationService:
    return OrganizationService(OrganizationRepository(session))

@router.get("", response_model=OrganizationListResponse, status_code=status.HTTP_200_OK)
async def list_organizations(
    skip: int = 0,
    limit: int = 25,
    current_user: AuthenticatedUser = Depends(require_superadmin),
    service: OrganizationService = Depends(get_organization_service),
) -> OrganizationListResponse:
    data = await service.list_organizations(skip=skip, limit=limit, current_user=current_user)
    return OrganizationListResponse(**data)

@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
async def create_organization(
    payload: OrganizationCreate,
    current_user: AuthenticatedUser = Depends(require_superadmin),
    service: OrganizationService = Depends(get_organization_service),
) -> OrganizationRead:
    return await service.create_organization(payload, current_user)

@router.get("/{organization_id}", response_model=OrganizationRead, status_code=status.HTTP_200_OK)
async def get_organization(
    organization_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> OrganizationRead:
    return await service.get_organization(organization_id, current_user)

@router.patch("/{organization_id}", response_model=OrganizationRead, status_code=status.HTTP_200_OK)
async def update_organization(
    organization_id: str,
    payload: OrganizationUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> OrganizationRead:
    return await service.update_organization(organization_id, payload, current_user)
