import uuid
import secrets
from datetime import datetime, timezone
from fastapi import HTTPException, status
from app.core.security import hash_password
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserCreate, UserListResponse, UserRead, UserUpdate, UserInvite, UserRoleUpdate
from app.core.utils import parse_uuid

class UserService:
    def __init__(self, repository: UserRepository) -> None:
        self.repository = repository

    def _is_superadmin(self, current_user: AuthenticatedUser) -> bool:
        return "superadmin" in current_user.roles

    def _is_org_admin(self, current_user: AuthenticatedUser) -> bool:
        return self._is_superadmin(current_user) or "admin" in current_user.roles

    def _require_org_admin(self, current_user: AuthenticatedUser) -> None:
        if not self._is_org_admin(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin or superadmin role required.",
            )

    async def list_users(
        self,
        current_user: AuthenticatedUser,
        organization_id: str | None = None,
        skip: int = 0,
        limit: int = 25,
    ) -> UserListResponse:
        if organization_id:
            if not self._is_superadmin(current_user):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Superadmin access required.")
            org_id = parse_uuid(organization_id)
        else:
            org_id = parse_uuid(current_user.organization_id)

        users = await self.repository.list_users(org_id, skip=skip, limit=limit)
        total = await self.repository.count_users(org_id)
        items = [UserRead.model_validate(u) for u in users]
        return UserListResponse(items=items, total=total)

    async def get_user(self, user_id: str, current_user: AuthenticatedUser) -> UserRead:
        org_id = parse_uuid(current_user.organization_id)
        if user_id == "me":
            u_id = parse_uuid(current_user.id)
        else:
            u_id = parse_uuid(user_id)
            
        user = await self.repository.get_by_id(org_id, u_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        return UserRead.model_validate(user)

    async def invite_user(self, payload: UserInvite, current_user: AuthenticatedUser) -> dict:
        self._require_org_admin(current_user)
        org_id = parse_uuid(current_user.organization_id)
        existing_user = await self.repository.get_by_email(payload.email)
        if existing_user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered.")
            
        # Generate a secure random password for the invite (user will reset it later)
        temp_password = secrets.token_urlsafe(16)
        password_hash = hash_password(temp_password)
        
        # Generate the invite token
        invite_token = secrets.token_urlsafe(32)
        from datetime import timedelta
        invite_expires_at = datetime.now(timezone.utc) + timedelta(days=7)
        
        try:
            user = await self.repository.create(
                org_id, 
                payload, 
                password_hash,
                invite_token=invite_token,
                invite_expires_at=invite_expires_at
            )
            if payload.role_id:
                role_uuid = parse_uuid(payload.role_id)
                await self.repository.assign_role(org_id, user.id, role_uuid)
                
            await self.repository.session.commit()
            
            if hasattr(self.repository.session, 'scalar'):
                org_stmt = select(Organization).where(Organization.id == org_id)
                org = await self.repository.session.scalar(org_stmt)
                org_name = org.name if org else "MONITOREA Organization"
            else:
                org_name = "MONITOREA Organization"

            # Dispatch invitation email via EmailService
            from app.core.email import EmailService
            await EmailService.send_invite_email(payload.email, invite_token, org_name)
            
            return {
                "message": "User invited successfully",
                "user": UserRead.model_validate(user).model_dump(),
                "invite_token": invite_token
            }
        except Exception as e:
            await self.repository.session.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    async def update_user(self, user_id: str, payload: UserUpdate, current_user: AuthenticatedUser) -> UserRead:
        self._require_org_admin(current_user)
        org_id = parse_uuid(current_user.organization_id)
        u_id = parse_uuid(user_id)
        
        try:
            user = await self.repository.update(org_id, u_id, payload)
            if not user:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
            await self.repository.session.commit()
            return UserRead.model_validate(user)
        except Exception as e:
            await self.repository.session.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
            
    async def assign_role(self, user_id: str, payload: UserRoleUpdate, current_user: AuthenticatedUser) -> dict:
        self._require_org_admin(current_user)
        org_id = parse_uuid(current_user.organization_id)
        u_id = parse_uuid(user_id)
        role_uuid = parse_uuid(payload.role_id)

        try:
            # Check if user exists in the tenant
            user = await self.repository.get_by_id(org_id, u_id)
            if not user:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
                
            await self.repository.assign_role(org_id, u_id, role_uuid)
            await self.repository.session.commit()
            return {"message": "Role assigned successfully."}
        except Exception as e:
            await self.repository.session.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Failed to assign role. Maybe role does not exist.")
