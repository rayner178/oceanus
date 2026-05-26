import pytest
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException, status

from app.core.config import settings
from app.modules.auth.models import RefreshToken
from app.modules.auth.repository import AuthRepository
from app.modules.auth.service import AuthService
from app.modules.auth.schemas import RefreshRequest, AuthenticatedUser
from app.modules.auth.dependencies import get_current_user_with_session_check
from app.core.tasks.cleanup_sessions import cleanup_expired_sessions

@pytest.fixture
def anyio_backend():
    return "asyncio"

class DummySession:
    async def commit(self) -> None:
        return None
    async def rollback(self) -> None:
        return None
    async def flush(self) -> None:
        return None
    async def execute(self, stmt) -> MagicMock:
        return MagicMock()

@pytest.mark.anyio
async def test_session_inactivity_expiry():
    """
    Test 1: Verify refresh flow raises SESSION_INACTIVE when last_activity_at is beyond threshold.
    """
    session = DummySession()
    repo = AuthRepository(session)
    service = AuthService(repo)

    now = datetime.now(timezone.utc)
    # last_activity_at is 31 minutes ago (threshold is 30 mins)
    last_activity = now - timedelta(seconds=settings.session_inactivity_timeout + 60)
    absolute_expiry = now + timedelta(seconds=settings.session_absolute_timeout)

    db_token = RefreshToken(
        id=uuid4(),
        organization_id=uuid4(),
        user_id=uuid4(),
        token_jti="old-jti",
        expires_at=now + timedelta(days=1),
        created_at=now - timedelta(hours=1),
        last_activity_at=last_activity,
        absolute_expires_at=absolute_expiry
    )

    claims = {
        "scope": "refresh",
        "refresh_jti": "old-jti",
        "user_id": str(db_token.user_id),
        "organization_id": str(db_token.organization_id),
        "organization_slug": "ngo",
        "email": "scientist@ngo.org",
        "full_name": "Ocean Scientist",
        "roles": ["scientist"]
    }

    # Mock token decoding, DB lookup, and revocation
    with patch("app.modules.auth.service.decode_token", return_value=claims), \
         patch.object(repo, "get_active_refresh_token_by_jti", return_value=db_token), \
         patch.object(repo, "revoke_refresh_token", return_value=None) as mock_revoke:

        payload = RefreshRequest(refresh_token="mock-refresh-token")
        
        with pytest.raises(HTTPException) as exc:
            await service.refresh(payload)
        
        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
        assert exc.value.detail["code"] == "SESSION_INACTIVE"
        mock_revoke.assert_called_once_with(db_token.id)

@pytest.mark.anyio
async def test_session_absolute_expiry():
    """
    Test 2: Verify refresh flow raises SESSION_ABSOLUTE_EXPIRED when absolute_expires_at is past,
    even if last_activity_at is very recent.
    """
    session = DummySession()
    repo = AuthRepository(session)
    service = AuthService(repo)

    now = datetime.now(timezone.utc)
    # last_activity is 1 minute ago, but absolute_expires_at is 1 second ago
    last_activity = now - timedelta(minutes=1)
    absolute_expiry = now - timedelta(seconds=1)

    db_token = RefreshToken(
        id=uuid4(),
        organization_id=uuid4(),
        user_id=uuid4(),
        token_jti="old-jti",
        expires_at=now + timedelta(days=1),
        created_at=now - timedelta(hours=8),
        last_activity_at=last_activity,
        absolute_expires_at=absolute_expiry
    )

    claims = {
        "scope": "refresh",
        "refresh_jti": "old-jti",
        "user_id": str(db_token.user_id),
        "organization_id": str(db_token.organization_id),
        "organization_slug": "ngo",
        "email": "scientist@ngo.org",
        "full_name": "Ocean Scientist",
        "roles": ["scientist"]
    }

    # Mock token decoding, DB lookup, and revocation
    with patch("app.modules.auth.service.decode_token", return_value=claims), \
         patch.object(repo, "get_active_refresh_token_by_jti", return_value=db_token), \
         patch.object(repo, "revoke_refresh_token", return_value=None) as mock_revoke:

        payload = RefreshRequest(refresh_token="mock-refresh-token")
        
        with pytest.raises(HTTPException) as exc:
            await service.refresh(payload)
        
        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
        assert exc.value.detail["code"] == "SESSION_ABSOLUTE_EXPIRED"
        mock_revoke.assert_called_once_with(db_token.id)

@pytest.mark.anyio
async def test_refresh_token_rotation_inheritance():
    """
    Test 3: Verify token rotation issues a new token pair and inherits absolute_expires_at.
    """
    session = DummySession()
    repo = AuthRepository(session)
    service = AuthService(repo)

    now = datetime.now(timezone.utc)
    last_activity = now - timedelta(minutes=5)
    absolute_expiry = now + timedelta(hours=4) # original 8 hour absolute expiry with 4 hours left

    db_token = RefreshToken(
        id=uuid4(),
        organization_id=uuid4(),
        user_id=uuid4(),
        token_jti="old-jti",
        expires_at=now + timedelta(days=1),
        created_at=now - timedelta(hours=4),
        last_activity_at=last_activity,
        absolute_expires_at=absolute_expiry
    )

    claims = {
        "scope": "refresh",
        "refresh_jti": "old-jti",
        "user_id": str(db_token.user_id),
        "organization_id": str(db_token.organization_id),
        "organization_slug": "ngo",
        "email": "scientist@ngo.org",
        "full_name": "Ocean Scientist",
        "roles": ["scientist"]
    }

    # Mock token decoding, DB lookup, creation, security token functions, and commit
    with patch("app.modules.auth.service.decode_token", return_value=claims), \
         patch.object(repo, "get_active_refresh_token_by_jti", return_value=db_token), \
         patch.object(repo, "revoke_refresh_token", return_value=None) as mock_revoke, \
         patch.object(repo, "create_refresh_token", AsyncMock()) as mock_create, \
         patch("app.modules.auth.service.create_token", side_effect=lambda sub, exp, extra_claims: (f"mock-token-{extra_claims.get('refresh_jti')}", "mock-jti")), \
         patch.object(session, "commit", AsyncMock()):

        payload = RefreshRequest(refresh_token="mock-refresh-token")
        result = await service.refresh(payload)
        
        # Verify old token was revoked
        mock_revoke.assert_called_once_with(db_token.id)
        
        # Verify new DB RefreshToken was created and inherited the original absolute_expires_at
        created_token = mock_create.call_args[0][0]
        assert created_token.absolute_expires_at == absolute_expiry
        assert created_token.token_jti != "old-jti" # got a new generated UUID
        
        # Verify returned pair
        assert result.access_token == f"mock-token-{created_token.token_jti}"
        assert result.refresh_token == f"mock-token-{created_token.token_jti}"

@pytest.mark.anyio
async def test_get_current_user_with_session_check_inactive():
    """
    Test 4: Verify async dependency get_current_user_with_session_check throws SESSION_INACTIVE.
    """
    now = datetime.now(timezone.utc)
    last_activity = now - timedelta(seconds=settings.session_inactivity_timeout + 60)
    absolute_expiry = now + timedelta(seconds=settings.session_absolute_timeout)

    db_token = RefreshToken(
        id=uuid4(),
        organization_id=uuid4(),
        user_id=uuid4(),
        token_jti="session-check-jti",
        expires_at=now + timedelta(days=1),
        created_at=now - timedelta(hours=1),
        last_activity_at=last_activity,
        absolute_expires_at=absolute_expiry
    )

    claims = {
        "jti": "access-jti",
        "refresh_jti": "session-check-jti",
        "user_id": str(db_token.user_id),
        "organization_id": str(db_token.organization_id),
        "email": "scientist@ngo.org",
        "full_name": "Ocean Scientist",
        "roles": ["scientist"]
    }

    class DummyRequest:
        def __init__(self):
            class App:
                state = MagicMock()
            self.app = App()
            self.state = MagicMock()

    request = DummyRequest()
    request.app.state.blacklist_redis = AsyncMock()
    request.app.state.blacklist_redis.get.return_value = None
    request.app.state.blacklist_redis.setex = AsyncMock()

    class DummyCredentials:
        scheme = "Bearer"
        credentials = "mock-access-token"

    credentials = DummyCredentials()

    with patch("app.modules.auth.dependencies.decode_token", return_value=claims), \
         patch("app.modules.auth.dependencies.SessionLocal") as mock_session_local:
        
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result
        mock_session_local.return_value.__aenter__.return_value = mock_session
        
        repo_mock = AsyncMock()
        repo_mock.get_active_refresh_token_by_jti.return_value = db_token
        repo_mock.revoke_refresh_token = AsyncMock()
        
        with patch("app.modules.auth.dependencies.AuthRepository", return_value=repo_mock):
            with pytest.raises(HTTPException) as exc:
                await get_current_user_with_session_check(request, credentials)
                
            assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
            assert exc.value.detail["code"] == "SESSION_INACTIVE"
            repo_mock.revoke_refresh_token.assert_called_once_with(db_token.id)

@pytest.mark.anyio
async def test_arq_cleanup_expired_sessions_with_redis_lock():
    """
    Test 5: Verify ARQ cleanup task correctly executes only if the lock is acquired, and deletes expired tokens.
    """
    redis_mock = AsyncMock()
    
    # 1. Lock acquisition succeeds
    redis_mock.set.return_value = True
    redis_mock.delete = AsyncMock()
    ctx = {"redis": redis_mock}

    # Mock SessionLocal and AuthRepository
    with patch("app.core.tasks.cleanup_sessions.SessionLocal") as mock_session_local:
        mock_session = AsyncMock()
        mock_session_local.return_value.__aenter__.return_value = mock_session
        
        repo_mock = AsyncMock()
        repo_mock.cleanup_expired_tokens.return_value = 5 # 5 tokens cleaned up
        
        with patch("app.core.tasks.cleanup_sessions.AuthRepository", return_value=repo_mock):
            await cleanup_expired_sessions(ctx)
            
            # Verify lock acquired and released
            redis_mock.set.assert_called_once_with("lock:cleanup_sessions", "1", ex=3600, nx=True)
            redis_mock.delete.assert_called_once_with("lock:cleanup_sessions")
            
            # Verify repo cleanup called
            repo_mock.cleanup_expired_tokens.assert_called_once()
            mock_session.commit.assert_called_once()

    # 2. Lock acquisition fails (another job running)
    redis_mock.reset_mock()
    redis_mock.set.return_value = False
    
    with patch("app.core.tasks.cleanup_sessions.SessionLocal") as mock_session_local:
        await cleanup_expired_sessions(ctx)
        
        # Verify lock check was made, but execution skipped
        redis_mock.set.assert_called_once_with("lock:cleanup_sessions", "1", ex=3600, nx=True)
        redis_mock.delete.assert_not_called()
        mock_session_local.assert_not_called()
