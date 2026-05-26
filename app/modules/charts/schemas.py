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
