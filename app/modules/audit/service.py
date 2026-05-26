import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from app.db.session import SessionLocal
from app.modules.audit.models import AuditLog

logger = logging.getLogger("app_audit")


class AuditService:
    """Asynchronous fire-and-forget audit trail service."""

    @staticmethod
    def log_action_background(
        organization_id: str,
        user_id: str,
        action: str,
        status: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Schedule audit logging asynchronously without delaying the response or interrupting the main execution flow."""
        asyncio.create_task(
            AuditService._write_audit_log_safe(
                organization_id=organization_id,
                user_id=user_id,
                action=action,
                status=status,
                ip_address=ip_address,
                user_agent=user_agent,
                details=details,
            )
        )

    @staticmethod
    async def _write_audit_log_safe(
        organization_id: str,
        user_id: str,
        action: str,
        status: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Perform database write inside a dedicated session, fully isolated from other transactions."""
        try:
            async with SessionLocal() as session:
                audit_entry = AuditLog(
                    id=uuid.uuid4(),
                    organization_id=uuid.UUID(organization_id),
                    user_id=user_id,
                    action=action,
                    status=status,
                    ip_address=ip_address,
                    user_agent=user_agent,
                    details=details,
                    created_at=datetime.now(timezone.utc),
                )
                session.add(audit_entry)
                await session.commit()
        except Exception as exc:
            # Audit failures must be trapped, logged, and must never disrupt the client experience
            logger.error(
                f"AUDIT TRAIL FAIL-SAFE INVOCATION ERROR: {exc}. Payload: action={action}, user={user_id}"
            )
Definition = AuditService
