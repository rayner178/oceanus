import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint, Enum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ChartType(str, enum.Enum):
    PNG = "png"
    SVG = "svg"
    HTML = "html"
    PDF = "pdf"


class Chart(Base):
    __tablename__ = "charts"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_charts_org_id"),
        UniqueConstraint("organization_id", "file_hash", name="uq_charts_org_hash"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    chart_type: Mapped[ChartType] = mapped_column(Enum(ChartType), nullable=False)
    storage_url: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False)  # SHA256 checksum
    tags: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    dataset_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    r_package: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_interactive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, onupdate=datetime.utcnow)


class Ecosistema(str, enum.Enum):
    CORAL = "coral"
    PASTO = "pasto"
    MANGLAR = "manglar"


class TipoInforme(str, enum.Enum):
    CAMPAÑA_SITIO = "campana_sitio"
    ESTADO_NACIONAL = "estado_nacional"
    SERIE_TEMPORAL = "serie_temporal"
    CARBONO_AZUL = "carbono_azul"
    COMPARATIVO_REGIONAL = "comparativo_regional"


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_reports_org_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    tipo: Mapped[TipoInforme] = mapped_column(Enum(TipoInforme), nullable=False)
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    ecosistemas_incluidos: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    sitios_incluidos: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    rango_fechas_inicio: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rango_fechas_fin: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    formato_salida: Mapped[str] = mapped_column(String(50), nullable=False, default="html_interactivo")
    archivo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    firma_hmac: Mapped[str | None] = mapped_column(String(256), nullable=True)
    expira_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    generado_con: Mapped[str] = mapped_column(String(100), default="R 4.3 + ggplot2 + plotly", nullable=False)
    creado_por: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)
    error_message: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

