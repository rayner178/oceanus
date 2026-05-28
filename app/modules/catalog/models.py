import uuid
import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, ForeignKeyConstraint, String, Text, UniqueConstraint, Enum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.modules.charts.models import Ecosistema



class Methodology(Base):
    __tablename__ = "methodologies"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_methodologies_org_id"),
        UniqueConstraint("organization_id", "code", name="uq_methodologies_org_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    attributes: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Unit(Base):
    __tablename__ = "units"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_units_org_id"),
        UniqueConstraint("organization_id", "code", name="uq_units_org_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    symbol: Mapped[str] = mapped_column(String(50), nullable=False)
    dimension: Mapped[str] = mapped_column(String(100), nullable=False)
    attributes: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Protocolo(str, enum.Enum):
    AGRRA = "agrra"
    GCRMN = "gcrmn"
    CBMM = "cbmm"


class Indicator(Base):
    __tablename__ = "indicators"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_indicators_org_id"),
        UniqueConstraint("organization_id", "code", name="uq_indicators_org_code"),
        ForeignKeyConstraint(
            ["organization_id", "methodology_id"],
            ["methodologies.organization_id", "methodologies.id"],
            ondelete="SET NULL",
        ),
        ForeignKeyConstraint(
            ["organization_id", "default_unit_id"],
            ["units.organization_id", "units.id"],
            ondelete="SET NULL",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    methodology_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    default_unit_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    code: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)
    value_type: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    validation_rules: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    attributes: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    
    # Nuevos campos de MONITOREA
    ecosistema: Mapped[Ecosistema | None] = mapped_column(Enum(Ecosistema), nullable=True)
    protocolo: Mapped[Protocolo | None] = mapped_column(Enum(Protocolo), nullable=True)
    umbral_normal: Mapped[str | None] = mapped_column(String(255), nullable=True)
    umbral_advertencia: Mapped[str | None] = mapped_column(String(255), nullable=True)
    umbral_critico: Mapped[str | None] = mapped_column(String(255), nullable=True)
    descripcion_metodologica: Mapped[str | None] = mapped_column(Text, nullable=True)
    referencia_bibliografica: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class EspecieObservada(Base):
    __tablename__ = "especies_observadas"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_especies_observadas_org_id"),
        UniqueConstraint("organization_id", "nombre_cientifico", name="uq_especies_observadas_org_nombre"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    nombre_cientifico: Mapped[str] = mapped_column(String(255), nullable=False)
    nombre_comun: Mapped[str] = mapped_column(String(255), nullable=False)
    ecosistema: Mapped[Ecosistema] = mapped_column(Enum(Ecosistema), nullable=False)
    categoria_uicn: Mapped[str] = mapped_column(String(50), nullable=False, default="LC")
    endemica_caribe: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, onupdate=datetime.utcnow)

