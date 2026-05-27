from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserCreate, UserListResponse, UserRead, UserUpdate, UserInvite, UserRoleUpdate
from app.modules.users.service import UserService

router = APIRouter(prefix="/users", tags=["users"])

def get_user_service(session: AsyncSession = Depends(get_db_session)) -> UserService:
    return UserService(UserRepository(session))

@router.get("", response_model=UserListResponse, status_code=status.HTTP_200_OK)
async def list_users(
    organization_id: str | None = None,
    skip: int = 0,
    limit: int = 25,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserListResponse:
    return await service.list_users(current_user, organization_id=organization_id, skip=skip, limit=limit)

@router.post("/invite", status_code=status.HTTP_201_CREATED)
async def invite_user(
    payload: UserInvite,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> dict:
    return await service.invite_user(payload, current_user)

@router.get("/roles", status_code=status.HTTP_200_OK)
async def list_roles(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    from app.modules.users.models import Role
    from sqlalchemy import select
    import uuid
    org_id = uuid.UUID(current_user.organization_id)
    stmt = select(Role).where(Role.organization_id == org_id)
    result = await db.execute(stmt)
    roles = result.scalars().all()
    return [{"id": str(r.id), "name": r.name, "description": r.description} for r in roles]


@router.get("/{user_id}", response_model=UserRead, status_code=status.HTTP_200_OK)
async def get_user(
    user_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserRead:
    return await service.get_user(user_id, current_user)

@router.patch("/{user_id}", response_model=UserRead, status_code=status.HTTP_200_OK)
async def update_user(
    user_id: str,
    payload: UserUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserRead:
    return await service.update_user(user_id, payload, current_user)

@router.patch("/{user_id}/role", status_code=status.HTTP_200_OK)
async def assign_role(
    user_id: str,
    payload: UserRoleUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> dict:
    return await service.assign_role(user_id, payload, current_user)
