from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class OrganizationCreate(BaseModel):
    slug: str
    name: str
    country_code: str | None = None
    timezone: str = "UTC"
    settings: dict | None = None

class OrganizationUpdate(BaseModel):
    name: str | None = None
    country_code: str | None = None
    timezone: str | None = None
    status: str | None = None
    settings: dict | None = None


class OrganizationRead(BaseModel):
    id: UUID
    slug: str
    name: str
    country_code: str | None = None
    timezone: str
    status: str
    settings: dict | None = None
    created_at: datetime
    updated_at: datetime
    
    model_config = {"from_attributes": True}


class OrganizationListResponse(BaseModel):
    items: list[OrganizationRead]
    total: int
