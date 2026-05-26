"""ARQ task: cleanup expired refresh tokens.

Runs every hour via cron. Uses a Redis distributed lock to prevent
parallel execution if the previous run is still in progress.
"""

import logging
from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.db.session import SessionLocal
from app.modules.auth.repository import AuthRepository

logger = logging.getLogger("app_audit")

LOCK_KEY = "lock:cleanup_sessions"
LOCK_TTL_SECONDS = 3600  # 1 hour — matches the cron interval


async def cleanup_expired_sessions(ctx) -> None:
    """Delete refresh tokens that expired by inactivity or absolute timeout.
    
    Acquires a Redis lock with 1-hour TTL to guarantee only one instance
    runs at a time, even across multiple workers.
    """
    redis = ctx.get("redis")
    if not redis:
        logger.error("Redis client not available in worker context — skipping cleanup.")
        return

    # ── Acquire distributed lock ────────────────────────
    acquired = await redis.set(LOCK_KEY, "1", ex=LOCK_TTL_SECONDS, nx=True)
    if not acquired:
        logger.info("Cleanup task skipped — another instance is still running.")
        return

    try:
        now = datetime.now(timezone.utc)
        inactivity_cutoff = now - timedelta(seconds=settings.session_inactivity_timeout)

        async with SessionLocal() as session:
            repo = AuthRepository(session)
            deleted_count = await repo.cleanup_expired_tokens(inactivity_cutoff, now)
            await session.commit()

        logger.info(
            "Session cleanup completed",
            extra={
                "request_info": {
                    "action": "system.session_cleanup",
                    "tokens_deleted": deleted_count,
                    "inactivity_cutoff": inactivity_cutoff.isoformat(),
                    "absolute_cutoff": now.isoformat(),
                }
            },
        )
    except Exception as exc:
        logger.error(f"Session cleanup task failed: {exc}")
    finally:
        # ── Release lock ────────────────────────────────
        try:
            await redis.delete(LOCK_KEY)
        except Exception:
            pass
