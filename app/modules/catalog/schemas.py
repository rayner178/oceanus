from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class MethodologyCreate(BaseModel):
    code: str
    name: str
    version: str | None = None
    description: str | None = None


class MethodologyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    code: str
    name: str
    version: str | None = None
    description: str | None = None
    created_at: datetime


class UnitCreate(BaseModel):
    code: str
    name: str
    symbol: str
    dimension: str


class UnitRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    code: str
    name: str
    symbol: str
    dimension: str
    created_at: datetime


class IndicatorCreate(BaseModel):
    methodology_id: str | None = None
    default_unit_id: str | None = None
    code: str
    name: str
    domain: str
    value_type: str
    description: str | None = None


class IndicatorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    methodology_id: UUID | None = None
    default_unit_id: UUID | None = None
    code: str
    name: str
    domain: str
    value_type: str
    description: str | None = None
    is_active: bool
    created_at: datetime
