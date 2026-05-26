import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException, status

from app.modules.auth.schemas import AuthenticatedUser
from app.modules.organizations.schemas import OrganizationCreate
from app.modules.organizations.service import OrganizationService
from app.modules.users.schemas import UserInvite, UserRoleUpdate, UserUpdate
from app.modules.users.service import UserService


class DummySession:
    async def commit(self) -> None:
        return None

    async def rollback(self) -> None:
        return None


class DummyOrganizationRepository:
    def __init__(self) -> None:
        self.session = DummySession()

    async def create(self, payload: OrganizationCreate):
        return SimpleNamespace(
            id="aaaaaaaa-1111-1111-1111-111111111111",
            slug=payload.slug,
            name=payload.name,
            country_code=payload.country_code,
            timezone=payload.timezone,
            status="active",
            settings=payload.settings,
            created_at="2026-01-01T00:00:00Z",
            updated_at="2026-01-01T00:00:00Z",
        )


class DummyUserRepository:
    def __init__(self) -> None:
        self.session = DummySession()

    async def get_by_email(self, email: str):
        return None

    async def create(self, organization_id, payload, password_hash, invite_token=None, invite_expires_at=None):
        return SimpleNamespace(
            id="bbbbbbbb-1111-1111-1111-111111111111",
            organization_id=str(organization_id),
            email=payload.email,
            full_name=payload.full_name,
            is_active=True,
            created_at="2026-01-01T00:00:00Z",
        )

    async def assign_role(self, organization_id, user_id, role_id) -> None:
        return None

    async def update(self, organization_id, user_id, payload):
        return SimpleNamespace(
            id=str(user_id),
            organization_id=str(organization_id),
            email="test@example.org",
            full_name=payload.full_name or "Updated User",
            is_active=True if payload.is_active is None else payload.is_active,
            created_at="2026-01-01T00:00:00Z",
        )

    async def get_by_id(self, organization_id, user_id):
        return SimpleNamespace(
            id=str(user_id),
            organization_id=str(organization_id),
            email="member@example.org",
            full_name="Member",
            is_active=True,
            created_at="2026-01-01T00:00:00Z",
        )

def make_user(*roles: str) -> AuthenticatedUser:
    return AuthenticatedUser(
        id="11111111-1111-1111-1111-111111111111",
        organization_id="22222222-2222-2222-2222-222222222222",
        email="admin@example.org",
        full_name="Admin User",
        roles=list(roles),
    )


def test_create_organization_requires_superadmin() -> None:
    service = OrganizationService(DummyOrganizationRepository())

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            service.create_organization(
                OrganizationCreate(slug="ngo-a", name="NGO A"),
                make_user("admin"),
            )
        )

    assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN


def test_create_organization_allows_superadmin() -> None:
    service = OrganizationService(DummyOrganizationRepository())

    result = asyncio.run(
        service.create_organization(
            OrganizationCreate(slug="ngo-a", name="NGO A"),
            make_user("superadmin"),
        )
    )

    assert result.slug == "ngo-a"


@pytest.mark.parametrize(
    ("method_name", "args"),
    [
        ("invite_user", (UserInvite(email="new@example.org", full_name="New User"),)),
        ("update_user", ("33333333-3333-3333-3333-333333333333", UserUpdate(full_name="Updated"))),
        ("assign_role", ("33333333-3333-3333-3333-333333333333", UserRoleUpdate(role_id="44444444-4444-4444-4444-444444444444"))),
    ],
)
def test_user_admin_actions_require_admin_role(method_name: str, args: tuple) -> None:
    service = UserService(DummyUserRepository())
    actor = make_user("viewer")

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(getattr(service, method_name)(*args, actor))

    assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN


def test_user_invite_allows_admin() -> None:
    service = UserService(DummyUserRepository())

    result = asyncio.run(
        service.invite_user(
            UserInvite(email="new@example.org", full_name="New User"),
            make_user("admin"),
        )
    )

    assert result["message"] == "User invited successfully"
