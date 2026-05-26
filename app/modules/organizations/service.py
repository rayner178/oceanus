import uuid
from fastapi import HTTPException, status
from app.modules.organizations.repository import OrganizationRepository
from app.modules.organizations.schemas import OrganizationCreate, OrganizationRead, OrganizationUpdate
from app.modules.auth.schemas import AuthenticatedUser
from app.core.utils import parse_uuid

class OrganizationService:
    def __init__(self, repository: OrganizationRepository) -> None:
        self.repository = repository

    def _is_superadmin(self, current_user: AuthenticatedUser) -> bool:
        return "superadmin" in current_user.roles

    def _require_superadmin(self, current_user: AuthenticatedUser) -> None:
        if not self._is_superadmin(current_user):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Superadmin access required.")

    async def list_organizations(self, skip: int, limit: int, current_user: AuthenticatedUser):
        self._require_superadmin(current_user)

        orgs = await self.repository.list_organizations(skip=skip, limit=limit)
        total = await self.repository.count_organizations()
        return {"items": [OrganizationRead.model_validate(org) for org in orgs], "total": total}

    async def get_organization(self, organization_id: str, current_user: AuthenticatedUser) -> OrganizationRead:
        if not self._is_superadmin(current_user) and current_user.organization_id != organization_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this organization.")
            
        org_uuid = parse_uuid(organization_id)
            
        org = await self.repository.get_by_id(org_uuid)
        if not org:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")
            
        return OrganizationRead.model_validate(org)

    async def create_organization(self, payload: OrganizationCreate, current_user: AuthenticatedUser) -> OrganizationRead:
        self._require_superadmin(current_user)
        try:
            org = await self.repository.create(payload)
            await self.repository.session.commit()
            return OrganizationRead.model_validate(org)
        except Exception as e:
            await self.repository.session.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
            
    async def update_organization(self, organization_id: str, payload: OrganizationUpdate, current_user: AuthenticatedUser) -> OrganizationRead:
        if not self._is_superadmin(current_user) and current_user.organization_id != organization_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this organization.")
            
        org_uuid = parse_uuid(organization_id)
            
        try:
            org = await self.repository.update(org_uuid, payload)
            if not org:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")
            await self.repository.session.commit()
            return OrganizationRead.model_validate(org)
        except Exception as e:
            await self.repository.session.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
