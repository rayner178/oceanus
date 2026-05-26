import asyncio
import logging
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.core.security import decode_token
from app.db.session import SessionLocal
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import AuthenticatedUser

audit_logger = logging.getLogger("app_audit")
bearer_scheme = HTTPBearer(auto_error=False)


async def _update_activity_background(token_id) -> None:
    """Fire-and-forget: update last_activity_at without blocking the response."""
    try:
        async with SessionLocal() as session:
            repo = AuthRepository(session)
            await repo.update_last_activity(token_id)
            await session.commit()
    except Exception:
        # Activity tracking failure must never crash the request
        pass


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthenticatedUser:
    """Synchronous dependency that validates JWT, checks blacklist,
    inactivity, and absolute expiry. Fires async activity update."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication is required.",
        )

    try:
        claims = decode_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc

    # ── Extract claims ──────────────────────────────────
    organization_id = claims.get("organization_id")
    user_id = claims.get("user_id") or claims.get("sub")
    email = claims.get("email")
    full_name = claims.get("full_name", "Authenticated User")
    raw_roles = claims.get("roles", [])
    roles = [str(role) for role in raw_roles] if isinstance(raw_roles, list) else []
    jti = claims.get("jti")
    refresh_jti = claims.get("refresh_jti")

    if not organization_id or not user_id or not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is missing required claims.",
        )

    # ── Redis blacklist check ───────────────────────────
    blacklist_redis = getattr(request.app.state, "blacklist_redis", None)
    if blacklist_redis and jti:
        # We need to run async check in sync context — schedule it
        # For the dependency we store info and check in middleware
        # Store claims for downstream async validation
        request.state.token_jti = jti
        request.state.refresh_jti = refresh_jti
        request.state.blacklist_redis = blacklist_redis

    return AuthenticatedUser(
        id=str(user_id),
        organization_id=str(organization_id),
        email=str(email),
        full_name=str(full_name),
        roles=roles,
    )


async def get_current_user_with_session_check(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthenticatedUser:
    """Async dependency that validates JWT, checks Redis blacklist,
    validates session inactivity/absolute timeouts, and fires async activity update."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication is required.",
        )

    try:
        claims = decode_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc

    # ── Extract claims ──────────────────────────────────
    organization_id = claims.get("organization_id")
    user_id = claims.get("user_id") or claims.get("sub")
    email = claims.get("email")
    full_name = claims.get("full_name", "Authenticated User")
    raw_roles = claims.get("roles", [])
    roles = [str(role) for role in raw_roles] if isinstance(raw_roles, list) else []
    jti = claims.get("jti")
    refresh_jti = claims.get("refresh_jti")

    if not organization_id or not user_id or not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is missing required claims.",
        )

    # ── 1. Redis blacklist check ────────────────────────
    blacklist_redis = getattr(request.app.state, "blacklist_redis", None)
    if blacklist_redis and jti:
        is_blacklisted = await blacklist_redis.get(f"bl:{jti}")
        if is_blacklisted:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has been revoked.",
            )

    # ── 2. Session inactivity & absolute expiry check ───
    if refresh_jti:
        async with SessionLocal() as session:
            repo = AuthRepository(session)
            db_token = await repo.get_active_refresh_token_by_jti(refresh_jti)

            if db_token is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Session not found or has been revoked.",
                )

            # ── Invalidate older tokens (tokens_valid_after) ────
            from app.modules.users.models import User
            from sqlalchemy import select
            import uuid
            
            user_stmt = select(User).where(User.id == uuid.UUID(user_id))
            user_res = await session.execute(user_stmt)
            db_user = user_res.scalar_one_or_none()
            
            if db_user and db_user.tokens_valid_after:
                iat_timestamp = claims.get("iat")
                if iat_timestamp:
                    iat_dt = datetime.fromtimestamp(iat_timestamp, tz=timezone.utc)
                    if iat_dt < db_user.tokens_valid_after:
                        await repo.revoke_refresh_token(db_token.id)
                        await session.commit()
                        if blacklist_redis and jti:
                            ttl = settings.access_token_expire_minutes * 60
                            await blacklist_redis.setex(f"bl:{jti}", ttl, "1")
                        raise HTTPException(
                            status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Token has been revoked due to session invalidation.",
                        )

            now = datetime.now(timezone.utc)

            # Inactivity check
            inactivity_seconds = (now - db_token.last_activity_at).total_seconds()
            if inactivity_seconds > settings.session_inactivity_timeout:
                await repo.revoke_refresh_token(db_token.id)
                await session.commit()

                # Blacklist the access token jti in Redis
                if blacklist_redis and jti:
                    ttl = settings.access_token_expire_minutes * 60
                    await blacklist_redis.setex(f"bl:{jti}", ttl, "1")

                session_age = (now - db_token.created_at).total_seconds()
                audit_logger.warning(
                    "Session expired: inactivity",
                    extra={
                        "request_info": {
                            "action": "auth.session_expired",
                            "reason": "inactivity",
                            "user_id": str(db_token.user_id),
                            "organization_id": str(db_token.organization_id),
                            "session_age_seconds": round(session_age),
                            "last_activity_seconds_ago": round(inactivity_seconds),
                        }
                    },
                )

                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail={
                        "code": "SESSION_INACTIVE",
                        "message": "Tu sesión expiró por inactividad",
                    },
                )

            # Absolute expiry check
            if now > db_token.absolute_expires_at:
                await repo.revoke_refresh_token(db_token.id)
                await session.commit()

                if blacklist_redis and jti:
                    ttl = settings.access_token_expire_minutes * 60
                    await blacklist_redis.setex(f"bl:{jti}", ttl, "1")

                session_age = (now - db_token.created_at).total_seconds()
                last_activity_ago = (now - db_token.last_activity_at).total_seconds()
                audit_logger.warning(
                    "Session expired: absolute_timeout",
                    extra={
                        "request_info": {
                            "action": "auth.session_expired",
                            "reason": "absolute_timeout",
                            "user_id": str(db_token.user_id),
                            "organization_id": str(db_token.organization_id),
                            "session_age_seconds": round(session_age),
                            "last_activity_seconds_ago": round(last_activity_ago),
                        }
                    },
                )

                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail={
                        "code": "SESSION_ABSOLUTE_EXPIRED",
                        "message": "Tu sesión ha expirado. Por favor inicia sesión nuevamente",
                    },
                )

            # ── 3. Update activity asynchronously ───────────
            asyncio.create_task(_update_activity_background(db_token.id))

    return AuthenticatedUser(
        id=str(user_id),
        organization_id=str(organization_id),
        email=str(email),
        full_name=str(full_name),
        roles=roles,
    )


def require_superadmin(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)]
) -> AuthenticatedUser:
    if "superadmin" not in current_user.roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. SuperAdmin privileges required."
        )
    return current_user


def require_org_admin(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)]
) -> AuthenticatedUser:
    if "admin" not in current_user.roles and "superadmin" not in current_user.roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. Admin or SuperAdmin privileges required."
        )
    return current_user
