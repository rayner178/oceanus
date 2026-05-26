import asyncio
import io
import uuid
import uuid as uuid_pkg
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import get_db_session
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.ingestion.models import Dataset, Observation, IngestionJob, MarineSite, MonitoringStation, Sensor
from app.modules.ingestion.repository import IngestionRepository
from app.modules.ingestion.schemas import (
    DatasetCreate,
    ManualDatasetSubmissionRequest,
    ObservationWrite,
    SiteCreate,
)
from app.modules.ingestion.service import IngestionService

# A pseudo-test script simulating End-To-End manual and CSV upload directly against the service layer.
# In a true CI environment, we would use FastAPI TestClient or HTTPX. This is to ensure the database
# logic, validation, and integrity constraints hold up flawlessly.

DATABASE_URL = "postgresql+asyncpg://marine_user:marine_password@localhost:5432/marine_monitoring"

async def run_e2e():
    print("Starting End-to-End Ingestion Validation...")
    
    engine = create_async_engine(DATABASE_URL, echo=False)
    SessionLocal = sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    
    # We will simulate an authenticated user
    org_id = uuid.uuid4()
    user_id = uuid.uuid4()
    current_user = AuthenticatedUser(id=str(user_id), email="test@ocean.org", organization_id=str(org_id), roles=["admin"])
    
    async with SessionLocal() as session:
        # Quick setup of organization and user to satisfy FK constraints
        try:
            await session.execute(
                f"INSERT INTO organizations (id, slug, name, timezone, status, created_at, updated_at) "
                f"VALUES ('{org_id}', 'test-org-{org_id}', 'Test Org', 'UTC', 'active', NOW(), NOW())"
            )
            await session.execute(
                f"INSERT INTO users (id, organization_id, email, full_name, password_hash, created_at, updated_at) "
                f"VALUES ('{user_id}', '{org_id}', 'test@ocean.org', 'Test User', 'hash', NOW(), NOW())"
            )
            
            # Setup Methodology, Indicator, Sensor
            methodology_id = uuid.uuid4()
            indicator_id = uuid.uuid4()
            site_id = uuid.uuid4()
            station_id = uuid.uuid4()
            sensor_id = uuid.uuid4()
            
            await session.execute(
                f"INSERT INTO methodologies (id, organization_id, code, name, created_at, updated_at) "
                f"VALUES ('{methodology_id}', '{org_id}', 'METH01', 'Test Methodology', NOW(), NOW())"
            )
            await session.execute(
                f"INSERT INTO indicators (id, organization_id, methodology_id, code, name, domain, value_type, created_at, updated_at) "
                f"VALUES ('{indicator_id}', '{org_id}', '{methodology_id}', 'TEMP', 'Temperature', 'physical', 'numeric', NOW(), NOW())"
            )
            await session.execute(
                f"INSERT INTO marine_sites (id, organization_id, code, name, region, latitude, longitude, created_at) "
                f"VALUES ('{site_id}', '{org_id}', 'S01', 'Site 01', 'Caribbean', 18.0, -70.0, NOW())"
            )
            await session.execute(
                f"INSERT INTO monitoring_stations (id, organization_id, site_id, name, station_type, latitude, longitude, status) "
                f"VALUES ('{station_id}', '{org_id}', '{site_id}', 'Station A', 'buoy', 18.0, -70.0, 'active')"
            )
            await session.execute(
                f"INSERT INTO sensors (id, organization_id, station_id, sensor_type, status) "
                f"VALUES ('{sensor_id}', '{org_id}', '{station_id}', 'thermometer', 'active')"
            )
            await session.commit()
            print("✓ Base database entities created for tenant isolation.")
        except Exception as e:
            print(f"Entities might already exist or error: {e}")
            await session.rollback()

        repo = IngestionRepository(session)
        service = IngestionService(repo)

        # 1. Manual Submission Test
        dataset_req = DatasetCreate(
            code="DS-MANUAL-001",
            name="Manual E2E Dataset",
            source_type="manual",
            methodology_code="METH01"
        )
        data_points = [
            ObservationWrite(
                sensor_id=str(sensor_id),
                indicator_code="TEMP",
                observed_at=datetime.now(timezone.utc),
                numeric_value=28.5
            )
        ]
        
        req = ManualDatasetSubmissionRequest(dataset=dataset_req, data_points=data_points)
        try:
            res = await service.submit_manual_dataset(req, current_user)
            print(f"✓ Manual submission successful! Dataset ID: {res.dataset.id}")
        except Exception as e:
            print(f"✗ Manual submission failed: {e}")

        # 2. CSV Upload Test
        csv_content = f"sensor_id,indicator_code,observed_at,numeric_value\\n{sensor_id},TEMP,2026-05-04T12:00:00Z,29.1\\n"
        csv_file = io.BytesIO(csv_content.encode("utf-8"))
        # Mock UploadFile structure
        class MockFile:
            def __init__(self, filename, file_obj):
                self.filename = filename
                self.file = file_obj
                
        dataset_upload_req = DatasetCreate(
            code="DS-CSV-001",
            name="CSV E2E Dataset",
            source_type="file_upload",
            methodology_code="METH01"
        )
        
        try:
            res_csv = await service.submit_uploaded_dataset(dataset_upload_req, MockFile("test.csv", csv_file), current_user)
            print(f"✓ CSV Upload successful! Dataset ID: {res_csv.dataset.id}")
        except Exception as e:
            print(f"✗ CSV Upload failed: {e}")
            
    await engine.dispose()
    print("End-to-End Validation Complete.")

if __name__ == "__main__":
    asyncio.run(run_e2e())
