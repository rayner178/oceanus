from datetime import datetime, timezone

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import RefreshToken
from app.modules.users.models import User
from app.modules.users.models import Role, user_roles
from app.modules.organizations.models import Organization


class AuthRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ── Token CRUD ──────────────────────────────────────────

    async def create_refresh_token(self, refresh_token: RefreshToken) -> RefreshToken:
        self.session.add(refresh_token)
        await self.session.flush()
        return refresh_token

    async def get_active_refresh_token_by_jti(self, jti: str) -> RefreshToken | None:
        """Lookup a non-revoked refresh token by its jti."""
        stmt = (
            select(RefreshToken)
            .where(RefreshToken.token_jti == jti, RefreshToken.revoked_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def revoke_refresh_token(self, token_id) -> None:
        """Revoke a single refresh token by setting revoked_at."""
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.id == token_id)
            .values(revoked_at=datetime.now(timezone.utc))
        )
        await self.session.execute(stmt)
        await self.session.flush()

    async def revoke_all_user_tokens(self, organization_id, user_id) -> int:
        """Bulk-revoke all active refresh tokens for a user. Returns count revoked."""
        stmt = (
            update(RefreshToken)
            .where(
                RefreshToken.organization_id == organization_id,
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now(timezone.utc))
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.rowcount  # type: ignore[return-value]

    # ── Session limiting (FIFO) ─────────────────────────────

    async def count_active_tokens(self, organization_id, user_id) -> int:
        stmt = (
            select(func.count())
            .select_from(RefreshToken)
            .where(
                RefreshToken.organization_id == organization_id,
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
            )
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def delete_oldest_tokens(self, organization_id, user_id, keep_count: int) -> int:
        """Delete oldest active tokens exceeding keep_count (FIFO eviction)."""
        # Subquery: get IDs of the newest `keep_count` tokens to keep
        keep_subq = (
            select(RefreshToken.id)
            .where(
                RefreshToken.organization_id == organization_id,
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
            )
            .order_by(RefreshToken.created_at.desc())
            .limit(keep_count)
            .scalar_subquery()
        )
        stmt = (
            delete(RefreshToken)
            .where(
                RefreshToken.organization_id == organization_id,
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.id.not_in(keep_subq),
            )
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.rowcount  # type: ignore[return-value]

    # ── Activity tracking ───────────────────────────────────

    async def update_last_activity(self, token_id) -> None:
        """Update last_activity_at timestamp for a refresh token."""
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.id == token_id)
            .values(last_activity_at=datetime.now(timezone.utc))
        )
        await self.session.execute(stmt)
        await self.session.flush()

    # ── Cleanup (for ARQ task) ──────────────────────────────

    async def cleanup_expired_tokens(self, inactivity_cutoff: datetime, now: datetime) -> int:
        """Delete tokens that expired by inactivity or absolute timeout."""
        stmt = (
            delete(RefreshToken)
            .where(
                (RefreshToken.last_activity_at < inactivity_cutoff)
                | (RefreshToken.absolute_expires_at < now)
                | (RefreshToken.revoked_at.is_not(None))
            )
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.rowcount  # type: ignore[return-value]

    # ── User / Role lookups (unchanged) ─────────────────────

    async def get_user_by_email_and_org_slug(self, email: str, slug: str) -> tuple[User, Organization] | None:
        stmt = (
            select(User, Organization)
            .join(Organization, User.organization_id == Organization.id)
            .where(User.email == email, Organization.slug == slug)
        )
        result = await self.session.execute(stmt)
        return result.first()

    async def get_role_names_for_user(self, organization_id, user_id) -> list[str]:
        stmt = (
            select(Role.name)
            .select_from(user_roles.join(Role, user_roles.c.role_id == Role.id))
            .where(
                user_roles.c.organization_id == organization_id,
                user_roles.c.user_id == user_id,
            )
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
