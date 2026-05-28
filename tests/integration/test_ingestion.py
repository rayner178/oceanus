import pytest
from uuid import UUID, uuid4
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException, status, UploadFile

from app.modules.auth.schemas import AuthenticatedUser
from app.modules.ingestion.schemas import SiteCreate, SensorCreate, DatasetCreate
from app.modules.ingestion.service import IngestionService
from app.modules.ingestion.repository import IngestionRepository
from app.modules.ingestion.models import MarineSite, Sensor, Dataset
from app.modules.ingestion.exceptions import IngestionValidationError

@pytest.fixture
def anyio_backend():
    return "asyncio"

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

def make_user(org_id: str) -> AuthenticatedUser:
    return AuthenticatedUser(
        id=str(uuid4()),
        organization_id=org_id,
        email="test@ngo.org",
        full_name="GIS Ingestionist",
        roles=["member"],
    )

@pytest.mark.anyio
async def test_create_site_validation():
    """
    Test 1: Verify that creating a site parses geographic coordinates correctly.
    """
    session = DummySession()
    repo = IngestionRepository(session)
    service = IngestionService(repo)
    
    org_id = uuid4()
    user = make_user(str(org_id))
    
    async def mock_get_org(organization_id):
        return AsyncMock()
    repo.get_organization = mock_get_org
    
    async def mock_create_site(site):
        site.id = uuid4()
        session.add(site)
        return site
    repo.create_site = mock_create_site
    
    payload = SiteCreate(
        code="SITE-1",
        name="Arrecife Norte Test",
        region="Dominican Republic",
        latitude=18.5,
        longitude=-69.8
    )
    
    result = await service.create_site(payload, user)
    assert result.code == "SITE-1"
    assert result.latitude == 18.5
    assert result.longitude == -69.8
    assert len(session.added) == 1
    assert isinstance(session.added[0], MarineSite)
    assert session.added[0].organization_id == org_id

@pytest.mark.anyio
async def test_create_sensor_validation():
    """
    Test 2: Verify creating a sensor registers correctly under an organization station.
    """
    session = DummySession()
    repo = IngestionRepository(session)
    service = IngestionService(repo)
    
    org_id = uuid4()
    station_id = uuid4()
    user = make_user(str(org_id))
    
    async def mock_get_org(organization_id):
        return AsyncMock()
    repo.get_organization = mock_get_org
    
    async def mock_create_sensor(sensor):
        sensor.id = uuid4()
        session.add(sensor)
        return sensor
    repo.create_sensor = mock_create_sensor
    
    payload = SensorCreate(
        station_id=str(station_id),
        sensor_type="salinity",
        serial_number="SAL-0099",
        configuration={"frequency": "hourly"}
    )
    
    result = await service.create_sensor(payload, user)
    assert result.sensor_type == "salinity"
    assert result.serial_number == "SAL-0099"
    assert result.station_id == station_id
    assert len(session.added) == 1
    assert isinstance(session.added[0], Sensor)
    assert session.added[0].organization_id == org_id

@pytest.mark.anyio
async def test_file_upload_format_validation():
    """
    Test 3: Verify upload API endpoint rejects invalid formats (MIME or extension).
    """
    from app.modules.ingestion.api import upload_dataset
    
    file_mock = MagicMock(spec=UploadFile)
    file_mock.filename = "malicious_script.sh"
    file_mock.content_type = "application/x-sh"
    
    user = make_user(str(uuid4()))
    
    with pytest.raises(HTTPException) as exc:
        await upload_dataset(
            code="FAIL",
            name="Fail Ingestion",
            description=None,
            methodology_code=None,
            source_type="file_upload",
            collection_start_at=None,
            collection_end_at=None,
            attributes=None,
            file=file_mock,
            current_user=user,
            service=MagicMock(),
            request=MagicMock()
        )
    assert exc.value.status_code == status.HTTP_400_BAD_REQUEST
    assert "Unsupported file format" in exc.value.detail
