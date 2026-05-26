import pytest
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException, status

from app.modules.auth.schemas import LoginRequest, TokenPair
from app.modules.auth.service import AuthService
from app.modules.auth.repository import AuthRepository
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import RefreshToken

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

@pytest.mark.anyio
async def test_auth_login_validation():
    """
    Test 1: Verify auth login service processes login credentials and returns token pair.
    """
    session = DummySession()
    repo = AuthRepository(session)
    service = AuthService(repo)
    
    org_id = uuid4()
    user_id = uuid4()
    
    # Simulate a user and organization in the repository
    class DummyUser:
        def __init__(self):
            self.id = user_id
            self.organization_id = org_id
            self.email = "scientist@ngo.org"
            self.password_hash = "hashed_pass"
            self.full_name = "Ocean Scientist"
            self.is_active = True
            
    class DummyOrg:
        def __init__(self):
            self.id = org_id
            self.slug = "ngo"
            self.status = "active"

    dummy_user = DummyUser()
    dummy_org = DummyOrg()
    
    async def mock_get_user_by_email_and_org_slug(email, slug):
        if email == "scientist@ngo.org" and slug == "ngo":
            return dummy_user, dummy_org
        return None
        
    repo.get_user_by_email_and_org_slug = mock_get_user_by_email_and_org_slug
    repo.get_role_names_for_user = AsyncMock(return_value=["scientist"])
    repo.create_refresh_token = AsyncMock()
    repo.count_active_tokens = AsyncMock(return_value=1)
    
    # Mock password verification and token generation
    with patch("app.modules.auth.service.pwd_context.verify", return_value=True), \
         patch("app.modules.auth.service.create_token", side_effect=[("mock-access", "access-jti"), ("mock-refresh", "refresh-jti")]):
         
        payload = LoginRequest(organization_slug="ngo", email="scientist@ngo.org", password="correct_password")
        result = await service.login(payload)
        
        assert result.access_token == "mock-access"
        assert result.refresh_token == "mock-refresh"
        assert result.token_type == "bearer"

@pytest.mark.anyio
async def test_get_current_user_dependency():
    """
    Test 2: Verify dependency get_current_user correctly parses valid JWT bearer claims.
    """
    user_id = uuid4()
    org_id = uuid4()
    
    # Create valid dummy claims
    claims = {
        "user_id": str(user_id),
        "organization_id": str(org_id),
        "email": "scientist@ngo.org",
        "full_name": "Ocean Scientist",
        "roles": ["scientist"],
        "jti": "mock-jti",
        "refresh_jti": "mock-refresh-jti"
    }
    
    class DummyCredentials:
        scheme = "Bearer"
        credentials = "mock-valid-token"
        
    class DummyRequest:
        def __init__(self):
            class App:
                state = MagicMock()
            self.app = App()
            self.state = MagicMock()

    credentials = DummyCredentials()
    request = DummyRequest()
    request.app.state.blacklist_redis = None
    
    with patch("app.modules.auth.dependencies.decode_token", return_value=claims):
        user = get_current_user(request, credentials)
        assert user.id == str(user_id)
        assert user.organization_id == str(org_id)
        assert user.email == "scientist@ngo.org"
        assert "scientist" in user.roles

@pytest.mark.anyio
async def test_get_current_user_invalid_claims():
    """
    Test 3: Verify get_current_user raises 401 UNAUTHORIZED when crucial claims are missing.
    """
    # Missing organization_id claim
    claims = {
        "user_id": str(uuid4()),
        "email": "scientist@ngo.org",
        "roles": ["scientist"]
    }
    
    class DummyCredentials:
        scheme = "Bearer"
        credentials = "mock-invalid-token"
        
    class DummyRequest:
        def __init__(self):
            class App:
                state = MagicMock()
            self.app = App()
            self.state = MagicMock()

    credentials = DummyCredentials()
    request = DummyRequest()
    request.app.state.blacklist_redis = None
    
    with patch("app.modules.auth.dependencies.decode_token", return_value=claims):
        with pytest.raises(HTTPException) as exc:
            get_current_user(request, credentials)
        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
