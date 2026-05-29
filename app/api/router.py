from fastapi import APIRouter

from app.modules.analytics.api import router as analytics_router
from app.modules.auth.api import router as auth_router
from app.modules.catalog.api import router as catalog_router
from app.modules.ingestion.api import router as ingestion_router
from app.modules.organizations.api import router as organizations_router
from app.modules.users.api import router as users_router
from app.modules.audit.api import router as audit_router
from app.modules.charts.api import router as charts_router
from app.modules.public.router import router as public_router

api_router = APIRouter()
api_router.include_router(organizations_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(audit_router)
api_router.include_router(catalog_router)
api_router.include_router(ingestion_router)
api_router.include_router(analytics_router)
api_router.include_router(charts_router)
api_router.include_router(public_router)
