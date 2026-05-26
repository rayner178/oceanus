import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db_session
from app.modules.auth.dependencies import get_current_user_with_session_check, require_org_admin
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.audit.models import AuditLog

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/logs", status_code=status.HTTP_200_OK)
async def get_organization_audit_logs(
    current_user: AuthenticatedUser = Depends(require_org_admin),
    session: AsyncSession = Depends(get_db_session),
):
    """Retrieve audit logs for the current organization (restricted to Organization Admins and Superadmins)."""
    org_uuid = uuid.UUID(current_user.organization_id)
    
    # Strict multi-tenant isolation: always filter by the actor's organization_id
    stmt = (
        select(AuditLog)
        .where(AuditLog.organization_id == org_uuid)
        .order_by(AuditLog.created_at.desc())
    )
    result = await session.execute(stmt)
    logs = result.scalars().all()
    return logs


@router.get("/logs/me", status_code=status.HTTP_200_OK)
async def get_my_audit_logs(
    current_user: AuthenticatedUser = Depends(get_current_user_with_session_check),
    session: AsyncSession = Depends(get_db_session),
):
    """Retrieve audit logs representing the current user's individual activity history."""
    org_uuid = uuid.UUID(current_user.organization_id)
    
    # Strict double-bounded multi-tenant filter: enforce organization AND individual user scope
    stmt = (
        select(AuditLog)
        .where(
            AuditLog.organization_id == org_uuid,
            AuditLog.user_id == current_user.id
        )
        .order_by(AuditLog.created_at.desc())
    )
    result = await session.execute(stmt)
    logs = result.scalars().all()
    return logs
