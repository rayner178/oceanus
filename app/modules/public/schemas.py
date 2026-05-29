import re
from pydantic import BaseModel, Field, field_validator

class ContactSubmissionCreate(BaseModel):
    name: str = Field(..., max_length=255)
    email: str = Field(..., max_length=255)
    organization: str | None = Field(None, max_length=255)
    message: str
    org_slug: str = Field(..., max_length=100)

    @field_validator('email')
    @classmethod
    def validate_email(cls, v: str) -> str:
        regex = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
        if not re.match(regex, v):
            raise ValueError('Dirección de correo electrónico inválida')
        return v

class ContactSubmissionResponse(BaseModel):
    success: bool
    message: str

class BlueCarbonEstimateUpdate(BaseModel):
    mangrove_hectares: float = Field(..., ge=0.0)
    seagrass_hectares: float = Field(..., ge=0.0)
    restoration_years: int = Field(10, ge=1)

class BlueCarbonEstimateResponse(BaseModel):
    mangrove_hectares: float
    seagrass_hectares: float
    restoration_years: int
    total_co2_sequestered: float


class KPIDeltas(BaseModel):
    sites_monitored: int = 0
    sites_monitored_delta_pct: float = 0.0
    live_coral_cover_pct: float = 0.0
    live_coral_cover_pct_delta_pct: float = 0.0
    co2_sequestered_tonnes: float = 0.0
    co2_sequestered_tonnes_delta_pct: float = 0.0
    hectares_restored: float = 0.0
    hectares_restored_delta_pct: float = 0.0
    ecological_alerts: int = 0
    ecological_alerts_delta_pct: float = 0.0
    species_observed: int = 0
    species_observed_delta_pct: float = 0.0

class CoralTrendPoint(BaseModel):
    year: int
    mean: float
    ci_low: float
    ci_high: float

class CarbonEcosystemPoint(BaseModel):
    year: int
    mangroves: float
    seagrass: float

class WQIDistribution(BaseModel):
    excellent: int = 0
    good: int = 0
    poor: int = 0
    critical: int = 0

class PrioritySitePoint(BaseModel):
    name: str
    region: str
    coral_pct: float
    wqi_label: str
    dhw: float
    status: str  # "normal" | "warning" | "critical"
    temp_sparkline: list[float]

class RestorationGoal(BaseModel):
    name_es: str
    name_en: str
    current: float
    target: float
    unit: str

class CarbonProjectionPoint(BaseModel):
    year: int
    optimistic: float
    base: float
    conservative: float

class ImpactReportResponse(BaseModel):
    kpis: KPIDeltas
    coral_trend: list[CoralTrendPoint]
    carbon_by_ecosystem: list[CarbonEcosystemPoint]
    wqi_distribution: WQIDistribution
    priority_sites: list[PrioritySitePoint]
    restoration_goals: list[RestorationGoal]
    carbon_projection: list[CarbonProjectionPoint]
