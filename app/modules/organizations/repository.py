from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select, update
import uuid
from datetime import datetime, timezone

from app.modules.organizations.schemas import OrganizationCreate, OrganizationUpdate
from app.modules.organizations.models import Organization

class OrganizationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_organizations(self, skip: int = 0, limit: int = 50) -> list[Organization]:
        stmt = select(Organization).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_organizations(self) -> int:
        stmt = select(func.count()).select_from(Organization)
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def get_by_id(self, organization_id: uuid.UUID) -> Organization | None:
        stmt = select(Organization).where(Organization.id == organization_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(self, payload: OrganizationCreate) -> Organization:
        org = Organization(
            id=uuid.uuid4(),
            slug=payload.slug,
            name=payload.name,
            country_code=payload.country_code,
            timezone=payload.timezone,
            status="active",
            settings=payload.settings,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        self.session.add(org)
        await self.session.flush()
        return org
        
    async def update(self, organization_id: uuid.UUID, payload: OrganizationUpdate) -> Organization | None:
        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            return await self.get_by_id(organization_id)
            
        update_data["updated_at"] = datetime.now(timezone.utc)
        
        stmt = (
            update(Organization)
            .where(Organization.id == organization_id)
            .values(**update_data)
        )
        await self.session.execute(stmt)
        await self.session.flush()
        return await self.get_by_id(organization_id)
