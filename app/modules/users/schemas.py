from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class UserCreate(BaseModel):
    email: str
    full_name: str
    password: str

class UserInvite(BaseModel):
    email: str
    full_name: str
    role_id: str | None = None


class UserUpdate(BaseModel):
    full_name: str | None = None
    is_active: bool | None = None

class UserRoleUpdate(BaseModel):
    role_id: str


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    email: str
    full_name: str
    is_active: bool
    created_at: datetime


class UserListResponse(BaseModel):
    items: list[UserRead]
    total: int
