# tests/integration/test_monitorea_catalog.py
# Integration tests for catalog expansion and EspecieObservada CRUD.

import pytest
import uuid
from datetime import datetime, timezone
from fastapi import HTTPException, status
from unittest.mock import AsyncMock, MagicMock

from app.modules.auth.schemas import AuthenticatedUser
from app.modules.catalog.models import Indicator, EspecieObservada, Protocolo
from app.modules.charts.models import Ecosistema
from app.modules.catalog.schemas import IndicatorCreate, EspecieObservadaCreate
from app.modules.catalog.repository import CatalogRepository
from app.modules.catalog.service import CatalogService


@pytest.fixture
def anyio_backend():
    return "asyncio"


class DummySession:
    def __init__(self):
        self.added = []
        self.deleted = []
        self.committed = False
        self.rolled_back = False

    def add(self, entity):
        self.added.append(entity)

    async def delete(self, entity):
        self.deleted.append(entity)

    async def flush(self) -> None:
        return None

    async def commit(self) -> None:
        self.committed = True
        return None

    async def rollback(self) -> None:
        self.rolled_back = True
        return None

    async def execute(self, stmt, params=None):
        return AsyncMock()


def make_user(org_id: str, user_id: str = None) -> AuthenticatedUser:
    return AuthenticatedUser(
        id=user_id or str(uuid.uuid4()),
        organization_id=org_id,
        email="cientifico@fundemar.org",
        full_name="Scientist FUNDEMAR",
        roles=["scientist"],
    )


# ── Test 1: Scope of EspecieObservada Creation ──────────────────────────────
@pytest.mark.anyio
async def test_create_especie_observada_tenant_scoped():
    session = DummySession()
    repo = CatalogRepository(session)
    service = CatalogService(repo)

    org_a = str(uuid.uuid4())
    user_a = make_user(org_id=org_a)

    payload = EspecieObservadaCreate(
        nombre_cientifico="Acropora palmata",
        nombre_comun="Coral cuerno de alce",
        ecosistema=Ecosistema.CORAL,
        categoria_uicn="CR",
        endemica_caribe=True
    )

    result = await service.create_especie_observada(payload, user_a)

    assert result.organization_id == uuid.UUID(org_a)
    assert result.nombre_cientifico == "Acropora palmata"
    assert result.nombre_comun == "Coral cuerno de alce"
    assert result.ecosistema == Ecosistema.CORAL
    assert result.categoria_uicn == "CR"
    assert result.endemica_caribe is True
    assert len(session.added) == 1
    assert isinstance(session.added[0], EspecieObservada)
    assert session.added[0].organization_id == uuid.UUID(org_a)
    assert session.committed is True


# ── Test 2: Strict Tenant isolation for species list ──────────────────────
@pytest.mark.anyio
async def test_list_especies_observadas_segregation():
    session = DummySession()
    repo = CatalogRepository(session)
    service = CatalogService(repo)

    org_a = uuid.uuid4()
    org_b = uuid.uuid4()

    especie_a = EspecieObservada(
        id=uuid.uuid4(),
        organization_id=org_a,
        nombre_cientifico="Acropora cervicornis",
        nombre_comun="Coral cuerno de ciervo",
        ecosistema=Ecosistema.CORAL,
        categoria_uicn="CR",
        endemica_caribe=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )

    # Mock list method on repository to check parameter scoping
    async def mock_list_especies(organization_id, skip=0, limit=100):
        if organization_id == org_a:
            return [especie_a]
        return []

    repo.list_especies_observadas = mock_list_especies

    user_a = make_user(org_id=str(org_a))
    user_b = make_user(org_id=str(org_b))

    # User A gets species A
    res_a = await service.list_especies_observadas(0, 100, user_a)
    assert len(res_a) == 1
    assert res_a[0].nombre_cientifico == "Acropora cervicornis"
    assert res_a[0].organization_id == org_a

    # User B from another tenant gets empty list (segregation works)
    res_b = await service.list_especies_observadas(0, 100, user_b)
    assert len(res_b) == 0


# ── Test 3: EspecieObservada Details, Update, Delete Scoping ─────────────────
@pytest.mark.anyio
async def test_especie_observada_crud_segregation():
    session = DummySession()
    repo = CatalogRepository(session)
    service = CatalogService(repo)

    org_a = uuid.uuid4()
    org_b = uuid.uuid4()
    especie_id = uuid.uuid4()

    especie_a = EspecieObservada(
        id=especie_id,
        organization_id=org_a,
        nombre_cientifico="Thalassia testudinum",
        nombre_comun="Hierba de tortuga",
        ecosistema=Ecosistema.PASTO,
        categoria_uicn="LC",
        endemica_caribe=False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )

    # Mock get and update/delete behaviors on repository
    async def mock_get_especie(organization_id, id):
        if organization_id == org_a and id == especie_id:
            return especie_a
        return None

    repo.get_especie_observada = mock_get_especie

    async def mock_update_especie(organization_id, id, payload):
        esp = await repo.get_especie_observada(organization_id, id)
        if not esp:
            return None
        esp.nombre_comun = payload.nombre_comun
        return esp

    repo.update_especie_observada = mock_update_especie

    async def mock_delete_especie(organization_id, id):
        esp = await repo.get_especie_observada(organization_id, id)
        if not esp:
            return False
        session.deleted.append(esp)
        return True

    repo.delete_especie_observada = mock_delete_especie

    user_a = make_user(org_id=str(org_a))
    user_b = make_user(org_id=str(org_b))

    # 1. Fetching
    res_fetch = await service.get_especie_observada(especie_id, user_a)
    assert res_fetch.nombre_cientifico == "Thalassia testudinum"

    with pytest.raises(HTTPException) as exc:
        await service.get_especie_observada(especie_id, user_b)
    assert exc.value.status_code == status.HTTP_404_NOT_FOUND

    # 2. Updating
    update_payload = EspecieObservadaCreate(
        nombre_cientifico="Thalassia testudinum",
        nombre_comun="Hierba de tortuga marina",
        ecosistema=Ecosistema.PASTO,
        categoria_uicn="LC",
        endemica_caribe=False
    )

    res_update = await service.update_especie_observada(especie_id, update_payload, user_a)
    assert res_update.nombre_comun == "Hierba de tortuga marina"

    with pytest.raises(HTTPException) as exc:
        await service.update_especie_observada(especie_id, update_payload, user_b)
    assert exc.value.status_code == status.HTTP_404_NOT_FOUND

    # 3. Deleting
    res_delete = await service.delete_especie_observada(especie_id, user_a)
    assert res_delete["status"] == "success"
    assert len(session.deleted) == 1

    with pytest.raises(HTTPException) as exc:
        await service.delete_especie_observada(especie_id, user_b)
    assert exc.value.status_code == status.HTTP_404_NOT_FOUND


# ── Test 4: Verify advanced MONITOREA indicator fields ─────────────────────
@pytest.mark.anyio
async def test_indicator_monitorea_fields():
    session = DummySession()
    repo = CatalogRepository(session)
    service = CatalogService(repo)

    org_a = str(uuid.uuid4())
    user_a = make_user(org_id=org_a)

    payload = IndicatorCreate(
        code="cobertura_coral",
        name="Cobertura de Coral Vivo",
        domain="ecologia_arrecifal",
        value_type="numeric",
        description="Porcentaje de cobertura",
        ecosistema=Ecosistema.CORAL,
        protocolo=Protocolo.AGRRA,
        umbral_normal="> 10.0",
        umbral_advertencia="5.0 - 10.0",
        umbral_critico="< 5.0",
        descripcion_metodologica="Metodología detallada de AGRRA",
        referencia_bibliografica="AGRRA V5.5"
    )

    result = await service.create_indicator(payload, user_a)

    assert result.organization_id == uuid.UUID(org_a)
    assert result.code == "cobertura_coral"
    assert result.ecosistema == Ecosistema.CORAL
    assert result.protocolo == Protocolo.AGRRA
    assert result.umbral_normal == "> 10.0"
    assert result.umbral_advertencia == "5.0 - 10.0"
    assert result.umbral_critico == "< 5.0"
    assert result.descripcion_metodologica == "Metodología detallada de AGRRA"
    assert result.referencia_bibliografica == "AGRRA V5.5"
    assert isinstance(session.added[0], Indicator)
    assert session.added[0].ecosistema == Ecosistema.CORAL
    assert session.added[0].protocolo == Protocolo.AGRRA
