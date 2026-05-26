from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid
from datetime import datetime, timezone

from app.modules.catalog.models import Methodology, Unit, Indicator
from app.modules.catalog.schemas import IndicatorCreate, MethodologyCreate, UnitCreate

class CatalogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_methodologies(self, organization_id: uuid.UUID, skip: int = 0, limit: int = 100) -> list[Methodology]:
        stmt = select(Methodology).where(Methodology.organization_id == organization_id).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_methodology(self, organization_id: uuid.UUID, payload: MethodologyCreate) -> Methodology:
        methodology = Methodology(
            id=uuid.uuid4(),
            organization_id=organization_id,
            code=payload.code,
            name=payload.name,
            version=payload.version,
            description=payload.description,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        self.session.add(methodology)
        await self.session.flush()
        return methodology

    async def list_units(self, organization_id: uuid.UUID, skip: int = 0, limit: int = 100) -> list[Unit]:
        stmt = select(Unit).where(Unit.organization_id == organization_id).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_unit(self, organization_id: uuid.UUID, payload: UnitCreate) -> Unit:
        unit = Unit(
            id=uuid.uuid4(),
            organization_id=organization_id,
            code=payload.code,
            name=payload.name,
            symbol=payload.symbol,
            dimension=payload.dimension,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        self.session.add(unit)
        await self.session.flush()
        return unit

    async def list_indicators(self, organization_id: uuid.UUID, skip: int = 0, limit: int = 100) -> list[Indicator]:
        stmt = select(Indicator).where(Indicator.organization_id == organization_id).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_indicator(self, organization_id: uuid.UUID, payload: IndicatorCreate) -> Indicator:
        from app.core.utils import parse_uuid
        
        indicator = Indicator(
            id=uuid.uuid4(),
            organization_id=organization_id,
            methodology_id=parse_uuid(payload.methodology_id) if payload.methodology_id else None,
            default_unit_id=parse_uuid(payload.default_unit_id) if payload.default_unit_id else None,
            code=payload.code,
            name=payload.name,
            domain=payload.domain,
            value_type=payload.value_type,
            description=payload.description,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        self.session.add(indicator)
        await self.session.flush()
        return indicator

