from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.modules.charts.models import Ecosistema
from app.modules.catalog.models import Protocolo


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
    ecosistema: Ecosistema | None = None
    protocolo: Protocolo | None = None
    umbral_normal: str | None = None
    umbral_advertencia: str | None = None
    umbral_critico: str | None = None
    descripcion_metodologica: str | None = None
    referencia_bibliografica: str | None = None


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
    ecosistema: Ecosistema | None = None
    protocolo: Protocolo | None = None
    umbral_normal: str | None = None
    umbral_advertencia: str | None = None
    umbral_critico: str | None = None
    descripcion_metodologica: str | None = None
    referencia_bibliografica: str | None = None
    created_at: datetime


class EspecieObservadaCreate(BaseModel):
    nombre_cientifico: str
    nombre_comun: str
    ecosistema: Ecosistema
    categoria_uicn: str = "LC"
    endemica_caribe: bool = False


class EspecieObservadaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    nombre_cientifico: str
    nombre_comun: str
    ecosistema: Ecosistema
    categoria_uicn: str
    endemica_caribe: bool
    created_at: datetime
    updated_at: datetime | None = None

