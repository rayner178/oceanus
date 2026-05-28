# tests/integration/test_monitorea_ingestion.py
# Integration tests for campaign monitoring, transects, and DR bounding box.

import pytest
import uuid
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock

from app.modules.auth.schemas import AuthenticatedUser
from app.modules.ingestion.models import MarineSite, CampanaMonitoreo, TransectoObservacion
from app.modules.ingestion.schemas import (
    SiteCreate,
    CampanaMonitoreoCreate,
    TransectoObservacionCreate,
)
from app.modules.ingestion.repository import IngestionRepository
from app.modules.ingestion.service import IngestionService
from app.modules.ingestion.exceptions import IngestionValidationError, IngestionNotFoundError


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


# ── Test 1: Dominican Republic Bounding Box Coordinates Validation ───────────
@pytest.mark.anyio
async def test_dr_bounding_box_validation():
    session = DummySession()
    repo = IngestionRepository(session)
    service = IngestionService(repo)

    org_a = str(uuid.uuid4())
    user_a = make_user(org_id=org_a)

    async def mock_get_org(organization_id):
        return AsyncMock()
    repo.get_organization = mock_get_org

    async def mock_create_site(site):
        site.id = uuid.uuid4()
        session.add(site)
        return site
    repo.create_site = mock_create_site

    # 1. Invalid coordinates (Outside Dominican Republic)
    invalid_payload = SiteCreate(
        code="BELIZE-01",
        name="Lighthouse Reef Belize",
        region="Belize",
        latitude=17.2, # below 17.5
        longitude=-87.6
    )

    with pytest.raises(IngestionValidationError) as exc:
        await service.create_site(invalid_payload, user_a)
    assert "Dominican Republic bounding box" in exc.value.errors[0]["message"]

    # 2. Valid coordinates (Inside Dominican Republic - e.g., Bayahibe)
    valid_payload = SiteCreate(
        code="BAYAHIBE-01",
        name="Arrecife El Limón",
        region="Bayahibe, RD",
        latitude=18.35, # between 17.5 and 20.0
        longitude=-68.82 # between -72.0 and -68.0
    )

    result = await service.create_site(valid_payload, user_a)
    assert result.code == "BAYAHIBE-01"
    assert result.latitude == 18.35
    assert result.longitude == -68.82
    assert len(session.added) == 1


# ── Test 2: CampanaMonitoreo CRUD with Tenant Isolation ─────────────────────
@pytest.mark.anyio
async def test_campana_monitoreo_crud_isolation():
    session = DummySession()
    repo = IngestionRepository(session)
    service = IngestionService(repo)

    org_a = uuid.uuid4()
    org_b = uuid.uuid4()
    campana_id = uuid.uuid4()

    campana_a = CampanaMonitoreo(
        id=campana_id,
        organization_id=org_a,
        code="CAMP-2024-Q1",
        name="Campaña Primavera 2024",
        buzo_lider="Rita Sellares",
        fecha_inicio=datetime.now(timezone.utc),
        fecha_fin=datetime.now(timezone.utc) + timedelta(days=5),
        status="draft",
        created_at=datetime.now(timezone.utc)
    )

    # Repository Mocks
    async def mock_get_campana(organization_id, id):
        if organization_id == org_a and id == campana_id:
            return campana_a
        return None

    repo.get_campana = mock_get_campana

    async def mock_get_campana_by_code(organization_id, code):
        if organization_id == org_a and code == "CAMP-2024-Q1":
            return campana_a
        return None

    repo.get_campana_by_code = mock_get_campana_by_code

    async def mock_list_campanas(organization_id, skip=0, limit=100):
        if organization_id == org_a:
            return [campana_a]
        return []

    repo.list_campanas = mock_list_campanas

    async def mock_update_campana(organization_id, id, **kwargs):
        c = await repo.get_campana(organization_id, id)
        if not c:
            return None
        if "name" in kwargs and kwargs["name"]:
            c.name = kwargs["name"]
        return c

    repo.update_campana = mock_update_campana

    async def mock_delete_campana(organization_id, id):
        c = await repo.get_campana(organization_id, id)
        if not c:
            return False
        session.deleted.append(c)
        return True

    repo.delete_campana = mock_delete_campana

    user_a = make_user(org_id=str(org_a))
    user_b = make_user(org_id=str(org_b))

    # 1. Fetching
    res_fetch = await service.get_campana(str(campana_id), user_a)
    assert res_fetch.name == "Campaña Primavera 2024"

    with pytest.raises(IngestionNotFoundError):
        await service.get_campana(str(campana_id), user_b)

    # 2. Listing
    list_a = await service.list_campanas(0, 100, user_a)
    assert len(list_a) == 1
    assert list_a[0].code == "CAMP-2024-Q1"

    list_b = await service.list_campanas(0, 100, user_b)
    assert len(list_b) == 0

    # 3. Updating
    update_payload = CampanaMonitoreoCreate(
        code="CAMP-2024-Q1",
        name="Campaña Primavera 2024 Editada",
        buzo_lider="Rita Sellares",
        fecha_inicio=datetime.now(timezone.utc),
        fecha_fin=datetime.now(timezone.utc) + timedelta(days=5),
        descripcion="Nueva descripcion"
    )

    res_update = await service.update_campana(str(campana_id), update_payload, user_a)
    assert res_update.name == "Campaña Primavera 2024 Editada"

    with pytest.raises(IngestionNotFoundError):
        await service.update_campana(str(campana_id), update_payload, user_b)

    # 4. Deleting
    res_delete = await service.delete_campana(str(campana_id), user_a)
    assert res_delete["status"] == "success"
    assert len(session.deleted) == 1

    with pytest.raises(IngestionNotFoundError):
        await service.delete_campana(str(campana_id), user_b)


# ── Test 3: TransectoObservacion Scoping and Validation ──────────────────────
@pytest.mark.anyio
async def test_transecto_observacion_creation_and_scoping():
    session = DummySession()
    repo = IngestionRepository(session)
    service = IngestionService(repo)

    org_a = uuid.uuid4()
    campana_id = uuid.uuid4()
    site_id = uuid.uuid4()
    indicator_id = uuid.uuid4()

    campana_a = CampanaMonitoreo(
        id=campana_id,
        organization_id=org_a,
        code="CAMP-01",
        name="Campaña Test",
        buzo_lider="Rita Sellares",
        fecha_inicio=datetime.now(timezone.utc),
        fecha_fin=datetime.now(timezone.utc),
        status="draft"
    )

    site_a = MarineSite(
        id=site_id,
        organization_id=org_a,
        code="SITE-01",
        name="Sitio Test",
        region="Samaná",
        latitude=19.2,
        longitude=-69.3
    )

    # Repository Mocks
    async def mock_get_campana(organization_id, id):
        if organization_id == org_a and id == campana_id:
            return campana_a
        return None
    repo.get_campana = mock_get_campana

    async def mock_get_site(organization_id, id):
        if organization_id == org_a and id == site_id:
            return site_a
        return None
    repo.get_site = mock_get_site

    async def mock_create_transecto(t):
        t.id = uuid.uuid4()
        session.add(t)
        return t
    repo.create_transecto = mock_create_transecto

    async def mock_list_transectos(organization_id, campana_id_val, skip=0, limit=100):
        if organization_id == org_a and campana_id_val == campana_id:
            transecto = TransectoObservacion(
                id=uuid.uuid4(),
                organization_id=org_a,
                campana_id=campana_id,
                sitio_id=site_id,
                indicator_id=indicator_id,
                especie_id=None,
                fecha_medicion=datetime.now(timezone.utc),
                valor_numerico=14.5,
                created_at=datetime.now(timezone.utc)
            )
            return [transecto]
        return []
    repo.list_transectos_by_campana = mock_list_transectos

    user_a = make_user(org_id=str(org_a))
    user_b = make_user(org_id=str(uuid.uuid4()))

    payload = TransectoObservacionCreate(
        campana_id=campana_id,
        sitio_id=site_id,
        indicator_id=indicator_id,
        especie_id=None,
        fecha_medicion=datetime.now(timezone.utc),
        valor_numerico=12.8,
        notas="Transecto coral vivo"
    )

    # 1. Correct creation
    result = await service.create_transecto(payload, user_a)
    assert result.valor_numerico == 12.8
    assert result.organization_id == org_a
    assert len(session.added) == 1

    # 2. Access denied for another tenant (raises IngestionNotFoundError)
    with pytest.raises(IngestionNotFoundError):
        await service.create_transecto(payload, user_b)

    # 3. Listing transects by campaign
    list_t = await service.list_transectos_by_campana(str(campana_id), 0, 100, user_a)
    assert len(list_t) == 1
    assert list_t[0].valor_numerico == 14.5

    with pytest.raises(IngestionNotFoundError):
        await service.list_transectos_by_campana(str(campana_id), 0, 100, user_b)
