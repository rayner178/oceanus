import pytest
from uuid import UUID, uuid4
from fastapi import HTTPException
from decimal import Decimal
from unittest.mock import AsyncMock
from shapely.geometry import Point, Polygon

from app.modules.auth.schemas import AuthenticatedUser
from app.modules.ingestion.schemas import SiteCreate, ZoneCreate
from app.modules.ingestion.service import IngestionService
from app.modules.ingestion.repository import IngestionRepository
from app.modules.ingestion.models import MarineSite, MarineZone


class DummySession:
    def __init__(self):
        self.added = []
        self.committed = False
        self.rolled_back = False

    def add(self, entity):
        self.added.append(entity)

    async def flush(self) -> None:
        return None

    async def commit(self) -> None:
        self.committed = True
        return None

    async def rollback(self) -> None:
        self.rolled_back = True
        return None

    async def refresh(self, entity) -> None:
        if not entity.id:
            entity.id = uuid4()
        return None

    async def get(self, model, identifier):
        return None


def make_user(org_id: str) -> AuthenticatedUser:
    return AuthenticatedUser(
        id=str(uuid4()),
        organization_id=org_id,
        email="test@ngo.org",
        full_name="GIS Scientist",
        roles=["scientist"],
    )


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_create_and_get_zone():
    """
    Test 1: Verify that a MarineZone (Protected Area) polygon is successfully 
    created with shapely coordinates and maps back to GeoJSON-like rings.
    """
    session = DummySession()
    repo = IngestionRepository(session)
    service = IngestionService(repo)

    org_id = str(uuid4())
    user = make_user(org_id)

    # Mock get_organization to return something (not None)
    async def mock_get_org(organization_id):
        return AsyncMock()
    repo.get_organization = mock_get_org

    # Simulate repo create_zone returning the zone
    async def mock_create_zone(zone):
        zone.id = uuid4()
        zone.created_at = pytest.importorskip("datetime").datetime.now()
        return zone
    repo.create_zone = mock_create_zone

    # coordinates: 4 vertices polygon ring (square)
    coords = [[[0.0, 0.0], [0.0, 10.0], [10.0, 10.0], [10.0, 0.0], [0.0, 0.0]]]
    payload = ZoneCreate(
        code="MPA-1",
        name="Coral Sanctuary",
        coordinates=coords,
        attributes={"type": "no-take-zone"}
    )

    # Execute creation
    result = await service.create_zone(payload, user)

    # Assertions
    assert result.code == "MPA-1"
    assert result.name == "Coral Sanctuary"
    assert len(result.coordinates[0]) == 5
    assert result.attributes == {"type": "no-take-zone"}
    assert session.committed is True


@pytest.mark.anyio
async def test_nearby_sites_search_scoping():
    """
    Test 2: Verify that nearby sites search passes exact coordinates and radius
    to repository spatial filters and returns matching records.
    """
    session = DummySession()
    repo = IngestionRepository(session)
    service = IngestionService(repo)

    org_id = uuid4()
    user = make_user(str(org_id))

    captured_org_id = None
    captured_lng = None
    captured_lat = None
    captured_distance = None

    async def mock_find_sites_nearby(organization_id, longitude, latitude, max_distance_meters, skip, limit):
        nonlocal captured_org_id, captured_lng, captured_lat, captured_distance
        captured_org_id = organization_id
        captured_lng = longitude
        captured_lat = latitude
        captured_distance = max_distance_meters
        return [
            MarineSite(
                id=uuid4(),
                organization_id=organization_id,
                code="SITE-A",
                name="Seeded Site A",
                region="Caribbean",
                latitude=Decimal("18.2"),
                longitude=Decimal("-69.9"),
                created_at=pytest.importorskip("datetime").datetime.now()
            )
        ]

    repo.find_sites_nearby = mock_find_sites_nearby

    # Run query
    results = await service.find_sites_nearby(
        longitude=-69.95,
        latitude=18.25,
        max_distance_meters=5000.0,
        current_user=user
    )

    # Assertions
    assert len(results) == 1
    assert results[0].code == "SITE-A"
    assert captured_org_id == org_id
    assert captured_lng == -69.95
    assert captured_lat == 18.25
    assert captured_distance == 5000.0


@pytest.mark.anyio
async def test_gis_multi_tenant_isolation():
    """
    Test 3: Verify that spatial queries strictly respect organization boundaries 
    and do not leak data across distinct NGO tenants.
    """
    session = DummySession()
    repo = IngestionRepository(session)
    service = IngestionService(repo)

    org_a_id = uuid4()
    org_b_id = uuid4()

    # User from Org A
    user_a = make_user(str(org_a_id))

    # Mock list_zones to only return for corresponding organization
    async def mock_list_zones(organization_id, skip=0, limit=100):
        assert organization_id == org_a_id
        from geoalchemy2.shape import from_shape
        poly = Polygon([(0,0), (0,1), (1,1), (1,0), (0,0)])
        return [
            MarineZone(
                id=uuid4(),
                organization_id=organization_id,
                code="ZONE-A",
                name="Org A Zone",
                geom=from_shape(poly, srid=4326),
                created_at=pytest.importorskip("datetime").datetime.now()
            )
        ]

    repo.list_zones = mock_list_zones

    # Fetch zones for User A
    zones_a = await service.list_zones(skip=0, limit=10, current_user=user_a)
    assert len(zones_a) == 1
    assert zones_a[0].code == "ZONE-A"
    assert zones_a[0].organization_id == org_a_id
