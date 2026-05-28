import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

from app.modules.charts.models import ChartType


class ChartUploadMetadata(BaseModel):
    title: str = Field(..., max_length=200)
    description: str | None = Field(None, max_length=1000)
    tags: list[str] = Field(default_factory=list)
    dataset_id: uuid.UUID | None = None
    r_package: str | None = Field(None, max_length=100)
    is_interactive: bool = False


class ChartRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    uploaded_by: uuid.UUID
    title: str
    description: str | None
    chart_type: ChartType
    storage_url: str
    file_size_bytes: int
    file_hash: str
    tags: list[str]
    dataset_id: uuid.UUID | None
    r_package: str | None
    is_interactive: bool
    created_at: datetime
    updated_at: datetime | None
    signed_url: str | None = None


from app.modules.charts.models import Ecosistema, TipoInforme

class ReportCreate(BaseModel):
    titulo: str = Field(..., max_length=200)
    tipo: TipoInforme
    ecosistemas_incluidos: list[Ecosistema] = Field(default_factory=list)
    sitios_incluidos: list[uuid.UUID] = Field(default_factory=list)
    rango_fechas_inicio: datetime | None = None
    rango_fechas_fin: datetime | None = None
    formato_salida: str = Field("html_interactivo", pattern="^(html_interactivo|pdf|png)$")


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    tipo: TipoInforme
    titulo: str
    ecosistemas_incluidos: list[Ecosistema]
    sitios_incluidos: list[uuid.UUID]
    rango_fechas_inicio: datetime | None
    rango_fechas_fin: datetime | None
    formato_salida: str
    archivo_url: str | None
    generado_con: str
    creado_por: uuid.UUID
    status: str
    error_message: str | None
    created_at: datetime
    signed_url: str | None = None

