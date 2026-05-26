import json
import uuid
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.modules.users.models import User
from app.modules.auth.models import RefreshToken

logger = logging.getLogger("app_audit")


class GDPRService:
    """Service to handle GDPR-related requests: PII exports and right-to-be-forgotten deletes."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def export_user_data(self, user_id: uuid.UUID) -> str:
        """Compile and export all PII data associated with a user in structured JSON format."""
        stmt = select(User).where(User.id == user_id)
        result = await self.session.execute(stmt)
        user = result.scalar_one_or_none()
        if not user:
            raise ValueError("User not found.")

        # Structure all PII for clean portability
        user_pii = {
            "user_metadata": {
                "id": str(user.id),
                "organization_id": str(user.organization_id),
                "email": user.email,
                "full_name": user.full_name,
                "is_active": user.is_active,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "updated_at": user.updated_at.isoformat() if user.updated_at else None,
            }
        }

        logger.info(
            "GDPR PII data export requested",
            extra={
                "request_info": {
                    "action": "users.gdpr_export",
                    "user_id": str(user_id),
                    "organization_id": str(user.organization_id),
                }
            },
        )
        return json.dumps(user_pii, indent=2)

    async def delete_user_data(self, user_id: uuid.UUID) -> None:
        """Purge all user-related data from the system (Right to be Forgotten)."""
        stmt = select(User).where(User.id == user_id)
        result = await self.session.execute(stmt)
        user = result.scalar_one_or_none()
        if not user:
            raise ValueError("User not found.")

        org_id = user.organization_id

        # 1. Delete all active sessions/refresh tokens to instantly kick the user out everywhere
        session_stmt = delete(RefreshToken).where(RefreshToken.user_id == user_id)
        await self.session.execute(session_stmt)

        # 2. Hard-delete the user record
        user_stmt = delete(User).where(User.id == user_id)
        await self.session.execute(user_stmt)

        await self.session.flush()

        logger.warning(
            "GDPR Right-to-be-Forgotten data purge completed",
            extra={
                "request_info": {
                    "action": "users.gdpr_purge",
                    "user_id": str(user_id),
                    "organization_id": str(org_id),
                }
            },
        )
