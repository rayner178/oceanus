from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select, update
import uuid
from datetime import datetime, timezone

from app.modules.users.models import User, user_roles
from app.modules.users.schemas import UserCreate, UserUpdate, UserInvite

class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_users(self, organization_id: uuid.UUID, skip: int = 0, limit: int = 50) -> list[User]:
        stmt = select(User).where(User.organization_id == organization_id).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_users(self, organization_id: uuid.UUID) -> int:
        stmt = select(func.count()).select_from(User).where(User.organization_id == organization_id)
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def get_by_id(self, organization_id: uuid.UUID, user_id: uuid.UUID) -> User | None:
        stmt = select(User).where(User.organization_id == organization_id, User.id == user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self, 
        organization_id: uuid.UUID, 
        payload: UserInvite, 
        password_hash: str,
        invite_token: str | None = None,
        invite_expires_at: datetime | None = None
    ) -> User:
        user = User(
            id=uuid.uuid4(),
            organization_id=organization_id,
            email=payload.email,
            full_name=payload.full_name,
            password_hash=password_hash,
            is_active=True,
            invite_token=invite_token,
            invite_expires_at=invite_expires_at,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        self.session.add(user)
        await self.session.flush()
        return user

    async def assign_role(self, organization_id: uuid.UUID, user_id: uuid.UUID, role_id: uuid.UUID) -> None:
        from sqlalchemy import insert
        stmt = insert(user_roles).values(
            organization_id=organization_id,
            user_id=user_id,
            role_id=role_id
        )
        await self.session.execute(stmt)
        await self.session.flush()

    async def update(self, organization_id: uuid.UUID, user_id: uuid.UUID, payload: UserUpdate) -> User | None:
        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            return await self.get_by_id(organization_id, user_id)
            
        update_data["updated_at"] = datetime.now(timezone.utc)
        stmt = (
            update(User)
            .where(User.organization_id == organization_id, User.id == user_id)
            .values(**update_data)
        )
        await self.session.execute(stmt)
        await self.session.flush()
        return await self.get_by_id(organization_id, user_id)
