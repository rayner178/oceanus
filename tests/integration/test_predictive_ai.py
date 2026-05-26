import pytest
import json
from uuid import UUID, uuid4
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

from app.modules.auth.schemas import AuthenticatedUser
from app.modules.analytics.schemas import BleachingPredictTrigger, WaterQualityPredictTrigger
from app.modules.analytics.service import AnalyticsService
from app.modules.analytics.repository import AnalyticsRepository
from app.modules.analytics.models import CoralBleachingPrediction, WaterQualityAnalysis
from app.modules.ingestion.models import Sensor, Observation
from app.modules.catalog.models import Indicator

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
        full_name="AI Scientist",
        roles=["scientist"],
    )

@pytest.mark.anyio
async def test_predict_coral_bleaching_math():
    """
    Test the DHW heat stress calculation and ecological risk classification.
    """
    from app.modules.analytics.algorithms_ai import predict_coral_bleaching
    
    # 1. Warm climatology maximum monthly mean (MMM)
    mmm = 28.0
    
    # 2. Case A: Normal temperatures, no stress
    now = datetime.now(timezone.utc)
    dates_normal = [now - timedelta(days=i) for i in range(30)]
    temps_normal = [27.0 for _ in range(30)]
    
    res_normal = predict_coral_bleaching(dates_normal, temps_normal, mmm_threshold=mmm)
    assert res_normal["degree_heating_weeks"] == 0.0
    assert res_normal["risk_level"] == "no_stress"
    assert res_normal["sst_anomaly"] == 0.0
    
    # 3. Case B: High heat stress accumulation (alert level 2)
    # We simulate 12 weeks (84 days) of high temperatures at 30 °C (2.0 °C anomaly)
    dates_hot = [now - timedelta(days=i) for i in range(84)]
    temps_hot = [30.0 for _ in range(84)]
    
    res_hot = predict_coral_bleaching(dates_hot, temps_hot, mmm_threshold=mmm)
    
    # Anomaly = 2.0 °C. It is >= 1.0, so daily stress = 2.0 / 7 = 0.2857 °C-weeks per day
    # Over 84 days, DHW = 84 * (2.0 / 7) = 24.0 °C-weeks
    assert res_hot["degree_heating_weeks"] == 24.0
    assert res_hot["risk_level"] == "alert_level_2"
    assert res_hot["sst_anomaly"] == 2.0
    assert res_hot["confidence_score"] == 100.0

@pytest.mark.anyio
async def test_calculate_water_quality_index_math():
    """
    Test WQI calculations and dynamic sub-index weighting.
    """
    from app.modules.analytics.algorithms_ai import calculate_water_quality_index
    
    # 1. Case A: Perfect parameters (Excellent WQI)
    res_excellent = calculate_water_quality_index(
        dissolved_oxygen=8.5,
        ph=7.2,
        turbidity=2.0,
        temperature=22.0
    )
    assert res_excellent["wqi_score"] == 100.0
    assert res_excellent["wqi_class"] == "excellent"
    assert res_excellent["is_pollution_event"] is False
    
    # 2. Case B: Heavily polluted parameters (Very Poor WQI)
    res_poor = calculate_water_quality_index(
        dissolved_oxygen=1.5,   # sub-index = 10
        ph=4.2,                 # sub-index = 20
        turbidity=60.0,         # sub-index = 10
        temperature=12.0        # sub-index = 30
    )
    assert res_poor["wqi_score"] < 25.0
    assert res_poor["wqi_class"] == "very_poor"
    assert res_poor["is_pollution_event"] is True

@pytest.mark.anyio
async def test_list_bleaching_predictions_isolation():
    """
    Verify that query and visual lists are scoped strictly by organization (tenant isolation).
    """
    session = DummySession()
    repo = AnalyticsRepository(session)
    service = AnalyticsService(repo)
    
    org_a = uuid4()
    org_b = uuid4()
    
    prediction_a = CoralBleachingPrediction(
        id=uuid4(),
        organization_id=org_a,
        sensor_id=uuid4(),
        prediction_date=datetime.now(timezone.utc),
        degree_heating_weeks=Decimal("3.5"),
        sst_anomaly=Decimal("1.2"),
        risk_level="warning",
        confidence_score=Decimal("95.0"),
        generated_at=datetime.now(timezone.utc)
    )
    
    # Mock repository call to enforce isolation mapping
    async def mock_list_bleaching_predictions(organization_id, sensor_id=None, limit=100):
        if organization_id == org_a:
            return [prediction_a]
        return []
        
    repo.list_bleaching_predictions = mock_list_bleaching_predictions
    
    user_a = make_user(str(org_a))
    user_b = make_user(str(org_b))
    
    # Query for User A
    results_a = await service.list_bleaching_predictions(None, 10, user_a)
    assert len(results_a) == 1
    assert results_a[0].organization_id == org_a
    assert results_a[0].risk_level == "warning"
    
    # Query for User B
    results_b = await service.list_bleaching_predictions(None, 10, user_b)
    assert len(results_b) == 0

@pytest.mark.anyio
async def test_list_water_quality_analyses_isolation():
    """
    Verify WQI analysis listings are tenant isolated.
    """
    session = DummySession()
    repo = AnalyticsRepository(session)
    service = AnalyticsService(repo)
    
    org_a = uuid4()
    org_b = uuid4()
    
    analysis_a = WaterQualityAnalysis(
        id=uuid4(),
        organization_id=org_a,
        sensor_id=uuid4(),
        analysis_date=datetime.now(timezone.utc),
        wqi_score=Decimal("85.5"),
        wqi_class="good",
        is_pollution_event=False,
        generated_at=datetime.now(timezone.utc)
    )
    
    async def mock_list_water_quality_analyses(organization_id, sensor_id=None, limit=100):
        if organization_id == org_a:
            return [analysis_a]
        return []
        
    repo.list_water_quality_analyses = mock_list_water_quality_analyses
    
    user_a = make_user(str(org_a))
    user_b = make_user(str(org_b))
    
    results_a = await service.list_water_quality_analyses(None, 10, user_a)
    assert len(results_a) == 1
    assert results_a[0].organization_id == org_a
    assert results_a[0].wqi_class == "good"
    assert results_a[0].is_pollution_event is False
    
    results_b = await service.list_water_quality_analyses(None, 10, user_b)
    assert len(results_b) == 0
