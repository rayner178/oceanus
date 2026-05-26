import pytest
from uuid import UUID, uuid4
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock

from app.modules.auth.schemas import AuthenticatedUser
from app.modules.analytics.models import Anomaly, ForecastSeries
from app.modules.analytics.schemas import AnomalyTrigger, ForecastTrigger
from app.modules.analytics.service import AnalyticsService
from app.modules.analytics.repository import AnalyticsRepository
from app.modules.analytics.algorithms import detect_anomalies_zscore, compute_time_series_forecast


class DummySession:
    def __init__(self):
        self.added = []
        self.committed = False
        self.rolled_back = False

    def add(self, entity):
        self.added.append(entity)

    def add_all(self, entities):
        self.added.extend(entities)

    async def flush(self) -> None:
        return None

    async def commit(self) -> None:
        self.committed = True
        return None

    async def rollback(self) -> None:
        self.rolled_back = True
        return None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        return None


def make_user(org_id: str) -> AuthenticatedUser:
    return AuthenticatedUser(
        id=str(uuid4()),
        organization_id=org_id,
        email="test@ngo.org",
        full_name="Ocean Scientist",
        roles=["scientist"],
    )


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_anomaly_detection_algorithm():
    """
    Test 1: Verify the Z-score anomaly detection algorithm identifies spikes.
    """
    now = datetime.now(timezone.utc)
    timestamps = [now - timedelta(days=i) for i in range(10)]
    timestamps.reverse()
    
    # 9 normal points (around 10) and 1 extreme spike (100)
    values = [10.0, 10.2, 9.8, 10.1, 9.9, 10.0, 10.3, 9.7, 10.0, 100.0]
    
    # Run with threshold 2.0 (spike is far away, so it should trigger easily)
    anomalies = detect_anomalies_zscore(timestamps, values, threshold=2.0)
    
    assert len(anomalies) == 1
    assert anomalies[0]["value"] == 100.0
    assert anomalies[0]["time"] == timestamps[-1]
    assert anomalies[0]["z_score"] > 2.0


@pytest.mark.anyio
async def test_forecasting_algorithm():
    """
    Test 2: Verify time-series forecasting projects a linear trend forward with error bounds.
    """
    now = datetime.now(timezone.utc)
    timestamps = [now - timedelta(days=i) for i in range(5)]
    timestamps.reverse()
    
    # Linear upward trend: 10, 11, 12, 13, 14
    values = [10.0, 11.0, 12.0, 13.0, 14.0]
    
    # Project 7 steps forward
    forecast = compute_time_series_forecast(timestamps, values, steps=7)
    
    assert len(forecast) == 7
    # The first forecasted point should be higher than 14.0
    assert forecast[0]["predicted_value"] > 14.0
    assert forecast[0]["confidence_upper"] > forecast[0]["predicted_value"]
    assert forecast[0]["confidence_lower"] < forecast[0]["predicted_value"]
    # Check that predictions continue to grow
    assert forecast[-1]["predicted_value"] > forecast[0]["predicted_value"]


@pytest.mark.anyio
async def test_service_list_anomalies_tenant_scoped():
    """
    Test 3: Verify AnalyticsService.list_anomalies segregates access by organization_id.
    """
    session = DummySession()
    repo = AnalyticsRepository(session)
    service = AnalyticsService(repo)

    org_a = uuid4()
    org_b = uuid4()
    
    anomaly_a = Anomaly(
        id=uuid4(),
        organization_id=org_a,
        indicator_id=uuid4(),
        observation_time=datetime.now(timezone.utc),
        observed_value=Decimal("50.0"),
        deviation=Decimal("4.2"),
        anomaly_type="z_score",
        created_at=datetime.now(timezone.utc)
    )

    async def mock_list_anomalies(organization_id, indicator_id=None, site_id=None, limit=100, offset=0):
        if organization_id == org_a:
            return [anomaly_a]
        return []

    repo.list_anomalies = mock_list_anomalies

    user_a = make_user(str(org_a))
    user_b = make_user(str(org_b))

    # User A retrieves their anomalies
    results_a = await service.list_anomalies(None, None, 100, 0, user_a)
    assert len(results_a) == 1
    assert results_a[0].organization_id == org_a
    assert results_a[0].observed_value == Decimal("50.0")

    # User B retrieves their anomalies (should get none)
    results_b = await service.list_anomalies(None, None, 100, 0, user_b)
    assert len(results_b) == 0


@pytest.mark.anyio
async def test_service_trigger_jobs_enqueue():
    """
    Test 4: Verify trigger_anomaly_detection and trigger_forecasting successfully enqueue jobs via Redis.
    """
    session = DummySession()
    repo = AnalyticsRepository(session)
    service = AnalyticsService(repo)

    org_id = uuid4()
    indicator_id = uuid4()
    user = make_user(str(org_id))

    # Mock Redis client
    mock_redis = AsyncMock()
    mock_redis.enqueue_job = AsyncMock()

    # Trigger anomaly detection
    resp_anom = await service.trigger_anomaly_detection(
        str(indicator_id), None, 3.0, user, mock_redis
    )
    assert resp_anom["status"] == "accepted"
    mock_redis.enqueue_job.assert_called_with(
        "run_anomaly_detection_job",
        str(org_id),
        str(indicator_id),
        None,
        3.0
    )

    # Trigger forecasting
    resp_fc = await service.trigger_forecasting(
        str(indicator_id), None, 14, user, mock_redis
    )
    assert resp_fc["status"] == "accepted"
    mock_redis.enqueue_job.assert_called_with(
        "run_forecasting_job",
        str(org_id),
        str(indicator_id),
        None,
        14
    )


@pytest.mark.anyio
async def test_worker_run_anomaly_detection_job():
    """
    Test 5: Verify run_anomaly_detection_job workflow (fetches obs, runs alg, clears, inserts).
    """
    org_id = uuid4()
    indicator_id = uuid4()
    sensor_id = uuid4()
    site_id = uuid4()
    station_id = uuid4()

    obs_data = [
        {"observed_at": datetime.now(timezone.utc) - timedelta(minutes=10), "numeric_value": 15.0, "site_id": site_id, "station_id": station_id, "sensor_id": sensor_id},
        {"observed_at": datetime.now(timezone.utc) - timedelta(minutes=5), "numeric_value": 15.2, "site_id": site_id, "station_id": station_id, "sensor_id": sensor_id},
        # Extreme spike!
        {"observed_at": datetime.now(timezone.utc), "numeric_value": 100.0, "site_id": site_id, "station_id": station_id, "sensor_id": sensor_id},
    ]

    from app.worker import run_anomaly_detection_job
    from unittest.mock import patch

    # Mock SessionLocal and AnalyticsRepository methods
    mock_session = DummySession()
    mock_session.execute = AsyncMock()
    
    mock_repo = AsyncMock()
    mock_repo.fetch_historical_observations = AsyncMock(return_value=obs_data)
    mock_repo.clear_anomalies = AsyncMock()
    mock_repo.bulk_insert_anomalies = AsyncMock()
    mock_repo.commit = AsyncMock()

    with patch("app.worker.SessionLocal", return_value=mock_session), \
         patch("app.worker.AnalyticsRepository", return_value=mock_repo):
        
        await run_anomaly_detection_job(
            ctx={},
            organization_id=str(org_id),
            indicator_id=str(indicator_id),
            sensor_id=str(sensor_id),
            threshold=1.0 # low threshold to ensure spike is caught
        )

        mock_repo.fetch_historical_observations.assert_called_once()
        mock_repo.clear_anomalies.assert_called_with(org_id, indicator_id, sensor_id)
        mock_repo.bulk_insert_anomalies.assert_called_once()
        mock_repo.commit.assert_called_once()
        
        # Verify that bulk_insert_anomalies was called with list containing the anomaly
        inserted_anoms = mock_repo.bulk_insert_anomalies.call_args[0][0]
        assert len(inserted_anoms) == 1
        assert inserted_anoms[0].observed_value == Decimal("100.0")
        assert inserted_anoms[0].organization_id == org_id
