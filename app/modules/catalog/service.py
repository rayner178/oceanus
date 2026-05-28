import uuid
from fastapi import HTTPException, status
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.catalog.repository import CatalogRepository
from app.modules.catalog.schemas import (
    IndicatorCreate,
    IndicatorRead,
    MethodologyCreate,
    MethodologyRead,
    UnitCreate,
    UnitRead,
    EspecieObservadaCreate,
    EspecieObservadaRead,
)
from app.core.utils import parse_uuid

class CatalogService:
    def __init__(self, repository: CatalogRepository) -> None:
        self.repository = repository

    async def list_methodologies(self, skip: int, limit: int, current_user: AuthenticatedUser) -> list[MethodologyRead]:
        org_id = parse_uuid(current_user.organization_id)
        items = await self.repository.list_methodologies(org_id, skip=skip, limit=limit)
        return [MethodologyRead.model_validate(item) for item in items]

    async def create_methodology(self, payload: MethodologyCreate, current_user: AuthenticatedUser) -> MethodologyRead:
        org_id = parse_uuid(current_user.organization_id)
        try:
            item = await self.repository.create_methodology(org_id, payload)
            await self.repository.session.commit()
            return MethodologyRead.model_validate(item)
        except Exception as e:
            await self.repository.session.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    async def list_units(self, skip: int, limit: int, current_user: AuthenticatedUser) -> list[UnitRead]:
        org_id = parse_uuid(current_user.organization_id)
        items = await self.repository.list_units(org_id, skip=skip, limit=limit)
        return [UnitRead.model_validate(item) for item in items]

    async def create_unit(self, payload: UnitCreate, current_user: AuthenticatedUser) -> UnitRead:
        org_id = parse_uuid(current_user.organization_id)
        try:
            item = await self.repository.create_unit(org_id, payload)
            await self.repository.session.commit()
            return UnitRead.model_validate(item)
        except Exception as e:
            await self.repository.session.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    async def list_indicators(self, skip: int, limit: int, current_user: AuthenticatedUser) -> list[IndicatorRead]:
        org_id = parse_uuid(current_user.organization_id)
        items = await self.repository.list_indicators(org_id, skip=skip, limit=limit)
        return [IndicatorRead.model_validate(item) for item in items]

    async def create_indicator(self, payload: IndicatorCreate, current_user: AuthenticatedUser) -> IndicatorRead:
        org_id = parse_uuid(current_user.organization_id)
        try:
            item = await self.repository.create_indicator(org_id, payload)
            await self.repository.session.commit()
            return IndicatorRead.model_validate(item)
        except Exception as e:
            await self.repository.session.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    async def list_especies_observadas(self, skip: int, limit: int, current_user: AuthenticatedUser) -> list[EspecieObservadaRead]:
        org_id = parse_uuid(current_user.organization_id)
        items = await self.repository.list_especies_observadas(org_id, skip=skip, limit=limit)
        return [EspecieObservadaRead.model_validate(item) for item in items]

    async def get_especie_observada(self, id: uuid.UUID, current_user: AuthenticatedUser) -> EspecieObservadaRead:
        org_id = parse_uuid(current_user.organization_id)
        item = await self.repository.get_especie_observada(org_id, id)
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Especie no encontrada")
        return EspecieObservadaRead.model_validate(item)

    async def create_especie_observada(self, payload: EspecieObservadaCreate, current_user: AuthenticatedUser) -> EspecieObservadaRead:
        org_id = parse_uuid(current_user.organization_id)
        try:
            item = await self.repository.create_especie_observada(org_id, payload)
            await self.repository.session.commit()
            return EspecieObservadaRead.model_validate(item)
        except Exception as e:
            await self.repository.session.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    async def update_especie_observada(self, id: uuid.UUID, payload: EspecieObservadaCreate, current_user: AuthenticatedUser) -> EspecieObservadaRead:
        org_id = parse_uuid(current_user.organization_id)
        try:
            item = await self.repository.update_especie_observada(org_id, id, payload)
            if not item:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Especie no encontrada")
            await self.repository.session.commit()
            return EspecieObservadaRead.model_validate(item)
        except HTTPException:
            raise
        except Exception as e:
            await self.repository.session.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    async def delete_especie_observada(self, id: uuid.UUID, current_user: AuthenticatedUser) -> dict:
        org_id = parse_uuid(current_user.organization_id)
        try:
            success = await self.repository.delete_especie_observada(org_id, id)
            if not success:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Especie no encontrada")
            await self.repository.session.commit()
            return {"status": "success", "message": "Especie eliminada exitosamente"}
        except HTTPException:
            raise
        except Exception as e:
            await self.repository.session.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

