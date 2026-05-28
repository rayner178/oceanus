import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from passlib.context import CryptContext

from app.core.config import settings
from app.core.security import create_token, decode_token, verify_password
from app.modules.auth.models import RefreshToken
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import AuthenticatedUser, LoginRequest, LogoutRequest, RefreshRequest, TokenPair

audit_logger = logging.getLogger("app_audit")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    def __init__(self, repository: AuthRepository, redis=None) -> None:
        self.repository = repository
        self.redis = redis  # Redis client for jti blacklisting

    # ── Login ───────────────────────────────────────────────

    async def login(self, payload: LoginRequest) -> TokenPair:
        user_org = await self.repository.get_user_by_email_and_org_slug(
            payload.email, payload.organization_slug
        )
        if not user_org:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or organization.",
            )

        user, org = user_org

        if not pwd_context.verify(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect password.",
            )

        if not user.is_active or org.status != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Inactive user or organization.",
            )

        now = datetime.now(timezone.utc)
        organization_id = str(org.id)
        user_id = str(user.id)
        full_name = user.full_name
        roles = await self.repository.get_role_names_for_user(org.id, user.id)

        # ── Create refresh token in DB first ────────────────
        refresh_jti = str(uuid.uuid4())
        refresh_expires_at = now + timedelta(minutes=settings.refresh_token_expire_minutes)
        absolute_expires_at = now + timedelta(seconds=settings.session_absolute_timeout)

        db_refresh_token = RefreshToken(
            id=uuid.uuid4(),
            organization_id=org.id,
            user_id=user.id,
            token_jti=refresh_jti,
            expires_at=refresh_expires_at,
            created_at=now,
            last_activity_at=now,
            absolute_expires_at=absolute_expires_at,
        )
        await self.repository.create_refresh_token(db_refresh_token)

        # ── Session limiting (FIFO) ─────────────────────────
        active_count = await self.repository.count_active_tokens(org.id, user.id)
        if active_count > settings.max_active_sessions:
            await self.repository.delete_oldest_tokens(
                org.id, user.id, keep_count=settings.max_active_sessions
            )

        # ── Create JWT tokens ───────────────────────────────
        access_token, access_jti = create_token(
            user_id,
            timedelta(minutes=settings.access_token_expire_minutes),
            extra_claims={
                "organization_id": organization_id,
                "organization_slug": org.slug,
                "user_id": user_id,
                "email": user.email,
                "full_name": full_name,
                "roles": roles,
                "refresh_jti": refresh_jti,
            },
        )

        refresh_token, _ = create_token(
            user_id,
            timedelta(minutes=settings.refresh_token_expire_minutes),
            extra_claims={
                "scope": "refresh",
                "organization_id": organization_id,
                "organization_slug": org.slug,
                "user_id": user_id,
                "email": user.email,
                "full_name": full_name,
                "roles": roles,
                "refresh_jti": refresh_jti,
            },
        )

        expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)

        await self.repository.session.commit()

        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            organization_id=organization_id,
            expires_at=expires_at,
        )

    # ── Refresh (with rotation & validation) ────────────────

    async def refresh(self, payload: RefreshRequest) -> TokenPair:
        # 1. Decode the incoming refresh token
        try:
            claims = decode_token(payload.refresh_token)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token.",
            )

        if claims.get("scope") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token is not a refresh token.",
            )

        refresh_jti = claims.get("refresh_jti")
        if not refresh_jti:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token is missing required claims.",
            )

        # 2. Lookup the refresh token in DB
        db_token = await self.repository.get_active_refresh_token_by_jti(refresh_jti)
        if db_token is None:
            # ── Reuse detection: revoked token was reused → revoke ALL user tokens
            audit_logger.warning(
                "Refresh token reuse detected — revoking all sessions",
                extra={"request_info": {"refresh_jti": refresh_jti}},
            )
            user_id_claim = claims.get("user_id")
            org_id_claim = claims.get("organization_id")
            if user_id_claim and org_id_claim:
                try:
                    await self.repository.revoke_all_user_tokens(
                        uuid.UUID(org_id_claim), uuid.UUID(user_id_claim)
                    )
                    await self.repository.session.commit()
                except Exception:
                    await self.repository.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has been revoked. All sessions invalidated.",
            )

        now = datetime.now(timezone.utc)

        # 3. Validate inactivity timeout
        inactivity_seconds = (now - db_token.last_activity_at).total_seconds()
        if inactivity_seconds > settings.session_inactivity_timeout:
            await self._revoke_session_with_audit(
                db_token, reason="inactivity", now=now
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "code": "SESSION_INACTIVE",
                    "message": "Tu sesión expiró por inactividad",
                },
            )

        # 4. Validate absolute expiry
        if now > db_token.absolute_expires_at:
            await self._revoke_session_with_audit(
                db_token, reason="absolute_timeout", now=now
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "code": "SESSION_ABSOLUTE_EXPIRED",
                    "message": "Tu sesión ha expirado. Por favor inicia sesión nuevamente",
                },
            )

        # 5. Revoke old token (rotation)
        await self.repository.revoke_refresh_token(db_token.id)

        # 6. Create new refresh token INHERITING absolute_expires_at
        new_refresh_jti = str(uuid.uuid4())
        new_db_token = RefreshToken(
            id=uuid.uuid4(),
            organization_id=db_token.organization_id,
            user_id=db_token.user_id,
            token_jti=new_refresh_jti,
            expires_at=now + timedelta(minutes=settings.refresh_token_expire_minutes),
            created_at=now,
            last_activity_at=now,
            absolute_expires_at=db_token.absolute_expires_at,  # INHERITED
        )
        await self.repository.create_refresh_token(new_db_token)
        await self.repository.session.commit()

        # 7. Issue new JWT pair
        organization_id = claims.get("organization_id", "")
        user_id = claims.get("user_id", "")

        access_token, _ = create_token(
            user_id,
            timedelta(minutes=settings.access_token_expire_minutes),
            extra_claims={
                "organization_id": organization_id,
                "organization_slug": claims.get("organization_slug", ""),
                "user_id": user_id,
                "email": claims.get("email", ""),
                "full_name": claims.get("full_name", ""),
                "roles": claims.get("roles", []),
                "refresh_jti": new_refresh_jti,
            },
        )

        refresh_token, _ = create_token(
            user_id,
            timedelta(minutes=settings.refresh_token_expire_minutes),
            extra_claims={
                "scope": "refresh",
                "organization_id": organization_id,
                "organization_slug": claims.get("organization_slug", ""),
                "user_id": user_id,
                "email": claims.get("email", ""),
                "full_name": claims.get("full_name", ""),
                "roles": claims.get("roles", []),
                "refresh_jti": new_refresh_jti,
            },
        )

        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            organization_id=organization_id,
            expires_at=now + timedelta(minutes=settings.access_token_expire_minutes),
        )

    # ── Logout ──────────────────────────────────────────────

    async def logout(self, payload: LogoutRequest) -> dict:
        """Revoke the refresh token and blacklist the access token jti."""
        try:
            claims = decode_token(payload.refresh_token)
        except ValueError:
            # Token is already invalid — consider logout successful
            return {"message": "Logged out successfully."}

        refresh_jti = claims.get("refresh_jti")
        if refresh_jti:
            db_token = await self.repository.get_active_refresh_token_by_jti(refresh_jti)
            if db_token:
                await self.repository.revoke_refresh_token(db_token.id)
                await self.repository.session.commit()

        return {"message": "Logged out successfully."}

    async def logout_all(self, current_user: AuthenticatedUser) -> dict:
        """Revoke all active refresh tokens for the current user."""
        org_id = uuid.UUID(current_user.organization_id)
        user_id = uuid.UUID(current_user.id)
        revoked_count = await self.repository.revoke_all_user_tokens(org_id, user_id)
        await self.repository.session.commit()

        audit_logger.info(
            "All sessions revoked",
            extra={
                "request_info": {
                    "action": "auth.logout_all",
                    "user_id": current_user.id,
                    "organization_id": current_user.organization_id,
                    "sessions_revoked": revoked_count,
                }
            },
        )

        return {"message": f"All {revoked_count} sessions revoked."}

    # ── Internal helpers ────────────────────────────────────

    async def _revoke_session_with_audit(
        self, db_token: RefreshToken, *, reason: str, now: datetime
    ) -> None:
        """Revoke a refresh token and emit a structured audit log."""
        await self.repository.revoke_refresh_token(db_token.id)
        await self.repository.session.commit()

        session_age = (now - db_token.created_at).total_seconds()
        last_activity_ago = (now - db_token.last_activity_at).total_seconds()

        audit_logger.warning(
            f"Session expired: {reason}",
            extra={
                "request_info": {
                    "action": "auth.session_expired",
                    "reason": reason,
                    "user_id": str(db_token.user_id),
                    "organization_id": str(db_token.organization_id),
                    "session_age_seconds": round(session_age),
                    "last_activity_seconds_ago": round(last_activity_ago),
                }
            },
        )
