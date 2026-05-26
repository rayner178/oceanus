import asyncio
import pytest
from uuid import UUID, uuid4
from fastapi import HTTPException, status
from types import SimpleNamespace
from decimal import Decimal
from unittest.mock import AsyncMock

from app.modules.auth.schemas import AuthenticatedUser
from app.modules.analytics.schemas import AlertRuleCreate, MetricQuery
from app.modules.analytics.service import AnalyticsService
from app.modules.analytics.repository import AnalyticsRepository
from app.modules.analytics.models import AlertRule, AlertEvent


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

    async def execute(self, stmt, params=None):
        # We can subclass or mock this in specific tests
        return AsyncMock()


def make_user(org_id: str, user_id: str = None) -> AuthenticatedUser:
    return AuthenticatedUser(
        id=user_id or str(uuid4()),
        organization_id=org_id,
        email="test@ngo.org",
        full_name="NGO User",
        roles=["member"],
    )


@pytest.mark.anyio
async def test_alert_rule_creation_tenant_scoped():
    """
    Test 1: Verify that when an alert rule is created, the organization_id 
    is strictly extracted from the JWT user context and saved in the rule.
    """
    session = DummySession()
    repo = AnalyticsRepository(session)
    service = AnalyticsService(repo)

    org_a_id = str(uuid4())
    user_a = make_user(org_id=org_a_id)

    payload = AlertRuleCreate(
        name="High Temperature Alert",
        indicator_id=str(uuid4()),
        operator=">",
        threshold=28.5,
        sensor_id=str(uuid4())
    )

    # Invoke service to create alert rule
    result = await service.create_alert_rule(payload, user_a)

    # Assertions
    assert result.organization_id == UUID(org_a_id)
    assert result.name == "High Temperature Alert"
    assert result.operator == ">"
    assert result.threshold == 28.5
    assert len(session.added) == 1
    assert isinstance(session.added[0], AlertRule)
    assert session.added[0].organization_id == UUID(org_a_id)
    assert session.committed is True


@pytest.mark.anyio
async def test_list_alert_events_segregation():
    """
    Test 2: Verify that querying alert events strictly filters by the organization_id
    associated with the authenticated user context.
    """
    session = DummySession()
    repo = AnalyticsRepository(session)
    service = AnalyticsService(repo)

    org_a_id = uuid4()
    org_b_id = uuid4()

    # Simulate some DB alert events
    event_1 = AlertEvent(
        id=uuid4(),
        organization_id=org_a_id,
        rule_id=uuid4(),
        indicator_id=uuid4(),
        observed_value=29.1,
        triggered_at=pytest.importorskip("datetime").datetime.now(),
        severity="high",
        status="open"
    )

    # We mock repository list_alert_events to simulate DB segregation
    async def mock_list_alert_events(organization_id):
        if organization_id == org_a_id:
            return [event_1]
        return []

    repo.list_alert_events = mock_list_alert_events

    user_a = make_user(org_id=str(org_a_id))
    user_b = make_user(org_id=str(org_b_id))

    # Retrieve events for user A
    events_a = await service.list_alert_events(user_a)
    assert len(events_a) == 1
    assert events_a[0].organization_id == org_a_id

    # Retrieve events for user B
    events_b = await service.list_alert_events(user_b)
    assert len(events_b) == 0


@pytest.mark.anyio
async def test_analytics_series_segregation():
    """
    Test 3: Verify that querying metric/indicator series strictly passes the 
    user's organization_id into the repository query, protecting historical data boundaries.
    """
    session = DummySession()
    repo = AnalyticsRepository(session)
    service = AnalyticsService(repo)

    org_a_id = uuid4()
    indicator_id = uuid4()

    # Query input
    query = MetricQuery(
        indicator_id=str(indicator_id),
        start_at=pytest.importorskip("datetime").datetime(2026, 5, 20),
        end_at=pytest.importorskip("datetime").datetime(2026, 5, 25),
        aggregation="avg"
    )

    captured_org_id = None
    captured_query = None

    # Mock repository method to verify parameter scoping
    async def mock_query_metric_series(organization_id, q):
        nonlocal captured_org_id, captured_query
        captured_org_id = organization_id
        captured_query = q
        return [{"bucket": q.start_at, "value": 15.4}]

    repo.query_metric_series = mock_query_metric_series

    user_a = make_user(org_id=str(org_a_id))

    # Run query
    result = await service.get_metric_series(query, user_a)

    # Assertions
    assert captured_org_id == org_a_id
    assert captured_query == query
    assert UUID(str(result.organization_id)) == org_a_id
    assert len(result.points) == 1
    assert result.points[0].value == Decimal("15.4")
