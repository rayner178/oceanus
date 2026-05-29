import logging
import json
from datetime import datetime, timezone
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.core.email import EmailService
from app.core.config import settings
from app.modules.public.schemas import (
    ContactSubmissionCreate,
    ContactSubmissionResponse,
    ImpactReportResponse,
    BlueCarbonEstimateUpdate,
    BlueCarbonEstimateResponse,
)
from app.modules.public.models import ContactSubmission, BlueCarbonEstimate
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.public.queries import (
    get_org_id_by_slug,
    get_impact_kpis,
    get_coral_trend,
    get_carbon_by_ecosystem,
    get_wqi_distribution,
    get_priority_sites,
    get_restoration_goals,
    get_carbon_projection,
)

logger = logging.getLogger("app.public")
router = APIRouter(prefix="/public", tags=["public"])

# Dynamic org name helper for fallback
def _resolve_org_name(slug: str) -> str:
    if slug == "fundemar":
        return "FUNDEMAR"
    elif slug == "tnc":
        return "TNC"
    return slug.upper()

@router.get("/impact-report", response_model=ImpactReportResponse, status_code=status.HTTP_200_OK)
async def get_impact_report(
    org: str,
    request: Request,
    db: AsyncSession = Depends(get_db_session)
) -> dict:
    org_slug = org.strip().lower()
    if not org_slug:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El parámetro 'org' es requerido."
        )

    # 1. Look up organization ID by slug
    org_id = await get_org_id_by_slug(db, org_slug)
    if not org_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organización no encontrada."
        )

    # 2. Redis Caching layer with fallback
    redis_client = getattr(request.app.state, "blacklist_redis", None)
    cache_key = f"public:impact:{org_slug}"
    
    if redis_client:
        try:
            cached_data = await redis_client.get(cache_key)
            if cached_data:
                logger.info(f"Cache hit for public impact report of org {org_slug}")
                return json.loads(cached_data)
        except Exception as e:
            logger.error(f"Failed to read from Redis cache: {e}. Falling back to database directly.")

    # 3. Fetch data from TimescaleDB and relations
    try:
        kpis = await get_impact_kpis(db, org_id)
        coral_trend = await get_coral_trend(db, org_id)
        carbon_by_ecosystem = await get_carbon_by_ecosystem(db, org_id)
        wqi_dist = await get_wqi_distribution(db, org_id)
        priority_sites = await get_priority_sites(db, org_id)
        goals = get_restoration_goals(org_slug)
        
        # Calculate projection based on the current estimated CO2
        co2_total = kpis.get("co2_sequestered_tonnes", 6318.0)
        projection = get_carbon_projection(co2_total)

        response_data = {
            "kpis": kpis,
            "coral_trend": coral_trend,
            "carbon_by_ecosystem": carbon_by_ecosystem,
            "wqi_distribution": wqi_dist,
            "priority_sites": priority_sites,
            "restoration_goals": goals,
            "carbon_projection": projection
        }

        # 4. Cache in Redis
        if redis_client:
            try:
                await redis_client.setex(cache_key, 3600, json.dumps(response_data))
                logger.info(f"Cached public impact report for org {org_slug} in Redis (TTL=3600)")
            except Exception as e:
                logger.error(f"Failed to write to Redis cache: {e}")

        return response_data

    except Exception as e:
        logger.error(f"Error compiling public impact report for org {org_slug}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor al procesar el reporte de impacto."
        )

@router.post("/contact", response_model=ContactSubmissionResponse, status_code=status.HTTP_201_CREATED)
async def submit_contact(
    payload: ContactSubmissionCreate,
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_session)
) -> dict:
    ip = request.client.host if request.client else "unknown"
    org_slug = payload.org_slug.strip().lower()

    # 1. Distributed Redis Rate Limiting (5 requests per hour per IP)
    redis_client = getattr(request.app.state, "blacklist_redis", None)
    if redis_client:
        rate_key = f"rate:contact:{ip}"
        try:
            current_hits = await redis_client.get(rate_key)
            if current_hits and int(current_hits) >= 5:
                logger.warning(f"Rate limit exceeded for contact submission from IP {ip}")
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Límite de mensajes de contacto excedido (máximo 5 por hora)."
                )
            
            # Increment and set TTL if new key
            async with redis_client.pipeline() as pipe:
                await pipe.incr(rate_key)
                if not current_hits:
                    await pipe.expire(rate_key, 3600)
                await pipe.execute()
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Redis rate limiting error: {e}. Allowing request to proceed as fallback.")

    # 2. Look up organization ID by slug
    org_id = await get_org_id_by_slug(db, org_slug)
    if not org_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organización no encontrada."
        )

    # 3. Create ContactSubmission record in Postgres
    try:
        contact_sub = ContactSubmission(
            organization_id=org_id,
            name=payload.name,
            email=payload.email,
            organization=payload.organization,
            message=payload.message,
            ip_address=ip,
            created_at=datetime.now(timezone.utc)
        )
        db.add(contact_sub)
        await db.commit()

        # 4. Send bilingual confirmation email in the background
        org_name = _resolve_org_name(org_slug)
        background_tasks.add_task(
            EmailService.send_contact_confirmation_email,
            to_email=payload.email,
            name=payload.name,
            org_name=org_name
        )

        return {
            "success": True,
            "message": "¡Mensaje de contacto recibido con éxito! Te hemos enviado un correo de confirmación."
        }

    except Exception as e:
        logger.error(f"Failed to process contact submission: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno al procesar su solicitud de contacto."
        )

@router.get("/admin/carbon-estimate", response_model=BlueCarbonEstimateResponse, status_code=status.HTTP_200_OK)
async def get_admin_carbon_estimate(
    db: AsyncSession = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    org_id = uuid.UUID(current_user.organization_id)
    stmt = select(BlueCarbonEstimate).where(BlueCarbonEstimate.organization_id == org_id).order_by(BlueCarbonEstimate.created_at.desc())
    res = await db.execute(stmt)
    estimate = res.scalars().first()
    
    if not estimate:
        # Realistic seeded defaults
        return {
            "mangrove_hectares": 45.0,
            "seagrass_hectares": 120.0,
            "restoration_years": 10,
            "total_co2_sequestered": 6318.0,
            "created_at": datetime.now(timezone.utc)
        }
        
    return {
        "mangrove_hectares": float(estimate.mangrove_hectares),
        "seagrass_hectares": float(estimate.seagrass_hectares),
        "restoration_years": int(estimate.restoration_years),
        "total_co2_sequestered": float(estimate.total_co2_sequestered),
        "created_at": estimate.created_at
    }

@router.post("/admin/carbon-estimate", response_model=BlueCarbonEstimateResponse, status_code=status.HTTP_200_OK)
async def update_admin_carbon_estimate(
    payload: BlueCarbonEstimateUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    org_id = uuid.UUID(current_user.organization_id)
    
    # Coefficients: 10.2 for mangroves, 1.44 for seagrasses
    m_coef = 10.2
    s_coef = 1.44
    total_co2 = (payload.mangrove_hectares * m_coef * payload.restoration_years) + \
                (payload.seagrass_hectares * s_coef * payload.restoration_years)
                
    estimate = BlueCarbonEstimate(
        organization_id=org_id,
        mangrove_hectares=payload.mangrove_hectares,
        seagrass_hectares=payload.seagrass_hectares,
        restoration_years=payload.restoration_years,
        total_co2_sequestered=total_co2,
        created_at=datetime.now(timezone.utc)
    )
    
    try:
        db.add(estimate)
        await db.commit()
        await db.refresh(estimate)
        
        # 3. Invalidate Redis Caching layer for this org slug
        from app.modules.organizations.models import Organization
        org_stmt = select(Organization.slug).where(Organization.id == org_id)
        org_res = await db.execute(org_stmt)
        org_slug = org_res.scalar_one_or_none()
        
        if org_slug:
            redis_client = getattr(request.app.state, "blacklist_redis", None)
            if redis_client:
                cache_key = f"public:impact:{org_slug}"
                try:
                    await redis_client.delete(cache_key)
                    logger.info(f"Invalidated Redis cache key: {cache_key} due to estimate update.")
                except Exception as cache_err:
                    logger.error(f"Failed to invalidate cache key {cache_key}: {cache_err}")
                    
        return {
            "mangrove_hectares": float(estimate.mangrove_hectares),
            "seagrass_hectares": float(estimate.seagrass_hectares),
            "restoration_years": int(estimate.restoration_years),
            "total_co2_sequestered": float(estimate.total_co2_sequestered),
            "created_at": estimate.created_at
        }
    except Exception as e:
        logger.error(f"Failed to save blue carbon estimate: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno al guardar las estimaciones de carbono."
        )

