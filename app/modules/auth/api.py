from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.modules.auth.dependencies import get_current_user, get_current_user_with_session_check
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import (
    AuthenticatedUser,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    TokenPair,
)
from app.modules.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


def get_auth_service(session: AsyncSession = Depends(get_db_session)) -> AuthService:
    return AuthService(AuthRepository(session))


@router.post("/login", response_model=TokenPair, status_code=status.HTTP_200_OK)
async def login(payload: LoginRequest, service: AuthService = Depends(get_auth_service)) -> TokenPair:
    return await service.login(payload)


@router.post("/refresh", response_model=TokenPair, status_code=status.HTTP_200_OK)
async def refresh(payload: RefreshRequest, service: AuthService = Depends(get_auth_service)) -> TokenPair:
    return await service.refresh(payload)


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(
    payload: LogoutRequest,
    service: AuthService = Depends(get_auth_service),
) -> dict:
    return await service.logout(payload)


@router.post("/logout-all", status_code=status.HTTP_200_OK)
async def logout_all(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> dict:
    return await service.logout_all(current_user)


@router.get("/me", response_model=AuthenticatedUser, status_code=status.HTTP_200_OK)
async def get_me(
    current_user: AuthenticatedUser = Depends(get_current_user_with_session_check),
) -> AuthenticatedUser:
    return current_user
