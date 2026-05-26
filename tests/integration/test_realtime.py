import asyncio
import pytest
import json
from uuid import UUID, uuid4
from fastapi import WebSocket, WebSocketDisconnect, status
from unittest.mock import AsyncMock, MagicMock, patch
from decimal import Decimal
from datetime import datetime, timezone

from app.modules.auth.schemas import AuthenticatedUser
from app.modules.ingestion.schemas import StreamObservationIngest, StreamObservationRead
from app.modules.ingestion.service import IngestionService
from app.modules.ingestion.repository import IngestionRepository
from app.modules.ingestion.models import Sensor, Observation
from app.core.websocket import manager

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

    async def get(self, model, identifier):
        if model == Sensor:
            # Mock Sensor
            sensor = Sensor(
                id=identifier,
                organization_id=uuid4(),
                station_id=uuid4(),
                sensor_type="temperature",
                status="active"
            )
            return sensor
        return None

def make_user(org_id: str) -> AuthenticatedUser:
    return AuthenticatedUser(
        id=str(uuid4()),
        organization_id=org_id,
        email="test@ngo.org",
        full_name="Realtime Tester",
        roles=["member"],
    )

@pytest.mark.anyio
async def test_websocket_manager_connect_disconnect():
    """
    Test that connection manager successfully adds and removes websockets,
    and broadcasts exclusively to the target organization (tenant isolation).
    """
    websocket_org_a = AsyncMock(spec=WebSocket)
    websocket_org_b = AsyncMock(spec=WebSocket)
    
    org_a = str(uuid4())
    org_b = str(uuid4())
    
    # 1. Connect Org A
    await manager.connect(websocket_org_a, org_a)
    assert org_a in manager.active_connections
    assert websocket_org_a in manager.active_connections[org_a]
    
    # 2. Connect Org B
    await manager.connect(websocket_org_b, org_b)
    assert org_b in manager.active_connections
    assert websocket_org_b in manager.active_connections[org_b]
    
    # 3. Broadcast to Org A - only Org A websocket should receive it
    message = {"type": "test_event", "data": "hello"}
    await manager.broadcast_to_org(org_a, message)
    websocket_org_a.send_json.assert_called_once_with(message)
    websocket_org_b.send_json.assert_not_called()
    
    # Reset mocks
    websocket_org_a.send_json.reset_mock()
    websocket_org_b.send_json.reset_mock()
    
    # 4. Disconnect Org A
    manager.disconnect(websocket_org_a, org_a)
    assert org_a not in manager.active_connections
    
    # 5. Broadcast to Org A after disconnect - no websocket should receive it
    await manager.broadcast_to_org(org_a, message)
    websocket_org_a.send_json.assert_not_called()
    websocket_org_b.send_json.assert_not_called()
    
    # Clean up Org B
    manager.disconnect(websocket_org_b, org_b)

@pytest.mark.anyio
async def test_websocket_endpoint_auth():
    """
    Test websocket endpoint authentication and routing.
    """
    from app.modules.analytics.api import websocket_endpoint
    
    websocket = AsyncMock(spec=WebSocket)
    
    # Test 1: Connection with missing token
    await websocket_endpoint(websocket, token=None)
    websocket.close.assert_called_once_with(code=status.WS_1008_POLICY_VIOLATION)
    
    websocket.close.reset_mock()
    
    # Test 2: Connection with invalid token
    with patch("app.core.security.decode_token", side_effect=Exception("Invalid token")):
        await websocket_endpoint(websocket, token="invalid-token")
        websocket.close.assert_called_once_with(code=status.WS_1008_POLICY_VIOLATION)
        
    websocket.close.reset_mock()
    
    # Test 3: Connection with valid token but missing organization_id
    with patch("app.core.security.decode_token", return_value={"user_id": "123"}):
        await websocket_endpoint(websocket, token="valid-token")
        websocket.close.assert_called_once_with(code=status.WS_1008_POLICY_VIOLATION)

@pytest.mark.anyio
async def test_ingest_stream_service_and_redis_publish():
    """
    Test streaming ingestion service, database persistence, and Redis Pub/Sub publishing.
    """
    session = DummySession()
    repo = IngestionRepository(session)
    service = IngestionService(repo)
    
    org_id = uuid4()
    sensor_id = uuid4()
    station_id = uuid4()
    site_id = uuid4()
    indicator_id = uuid4()
    
    user = make_user(str(org_id))
    
    # Mock Sensor
    sensor = Sensor(
        id=sensor_id,
        organization_id=org_id,
        station_id=station_id,
        sensor_type="temperature",
        status="active"
    )
    
    # Mock MonitoringStation
    from app.modules.ingestion.models import MonitoringStation
    station = MonitoringStation(
        id=station_id,
        organization_id=org_id,
        site_id=site_id,
        name="Test Station"
    )
    
    # Mock database session calls
    async def mock_get(model, identifier):
        if model == Sensor:
            return sensor
        if model == MonitoringStation:
            return station
        return None
    
    session.get = mock_get
    
    # Mock executing select on Dataset to return None first, then mock Dataset create
    mock_execute_result = MagicMock()
    mock_execute_result.scalar_one_or_none.return_value = None
    session.execute = AsyncMock(return_value=mock_execute_result)
    
    payload = StreamObservationIngest(
        sensor_id=str(sensor_id),
        indicator_id=str(indicator_id),
        observed_at=datetime.now(timezone.utc),
        numeric_value=24.5
    )
    
    request = MagicMock()
    redis_mock = AsyncMock()
    request.app.state.redis = redis_mock
    
    # Mock commit to avoid error
    session.commit = AsyncMock()
    
    result = await service.ingest_stream(payload, user, request)
    
    # Assertions
    assert result.organization_id == org_id
    assert result.sensor_id == sensor_id
    assert result.indicator_id == indicator_id
    assert result.numeric_value == 24.5
    
    # Verify Redis publish was called with correct channel and event format
    redis_mock.publish.assert_called_once()
    channel = redis_mock.publish.call_args[0][0]
    event_str = redis_mock.publish.call_args[0][1]
    
    assert channel == f"org:{org_id}:observations"
    event = json.loads(event_str)
    assert event["type"] == "observation_received"
    assert event["data"]["sensor_id"] == str(sensor_id)
    assert event["data"]["indicator_id"] == str(indicator_id)
    assert event["data"]["numeric_value"] == 24.5
    
    # Verify alert rule evaluation was triggered
    redis_mock.enqueue_job.assert_called_once_with("evaluate_alert_rules")
