import hashlib
import hmac
import logging
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import bleach
from fastapi import HTTPException, status

from app.core.config import settings
from app.modules.audit.service import AuditService
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.charts.models import Chart, ChartType
from app.modules.charts.repository import ChartRepository
from app.modules.charts.schemas import ChartUploadMetadata

logger = logging.getLogger("app_audit")

ALLOWED_MIME_TYPES = {
    "image/png": ChartType.PNG,
    "image/svg+xml": ChartType.SVG,
    "text/html": ChartType.HTML,
    "application/pdf": ChartType.PDF,
}

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10MB


class ChartService:
    def __init__(self, repository: ChartRepository) -> None:
        self.repository = repository

    async def upload_chart(
        self,
        file_bytes: bytes,
        filename: str,
        content_type: str,
        metadata: ChartUploadMetadata,
        current_user: AuthenticatedUser,
    ) -> tuple[Chart, bool]:
        """Validate, sanitize, persist, and audit chart files upload."""
        # ── 1. Validate MIME type ──
        if content_type not in ALLOWED_MIME_TYPES:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"Unsupported media type: '{content_type}'. Allowed: png, svg, html, pdf",
            )
        chart_type = ALLOWED_MIME_TYPES[content_type]

        # ── 2. Validate maximum file size (10MB) ──
        file_size = len(file_bytes)
        if file_size > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="File size exceeds the maximum limit of 10MB.",
            )

        # ── 3. Calculate SHA256 checksum ──
        file_hash = hashlib.sha256(file_bytes).hexdigest()
        org_id = uuid.UUID(current_user.organization_id)

        # ── 4. Verify duplicate inside the same organization ──
        existing = await self.repository.get_chart_by_hash(org_id, file_hash)
        if existing:
            # Generate the signed URL for the existing chart
            existing.signed_url = self.generate_signed_url(existing.id)
            return existing, True

        # ── 5. HTML sanitization with Bleach & plot.ly / cloudflare / jsdelivr domain checks ──
        if chart_type == ChartType.HTML:
            try:
                html_str = file_bytes.decode("utf-8")
                sanitized_html = self.sanitize_html_content(html_str)
                file_bytes = sanitized_html.encode("utf-8")
                file_size = len(file_bytes)
            except Exception as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Failed to process or sanitize HTML content: {exc}",
                )

        # ── 6. Save to local storage: /{org_id}/charts/{year}/{month}/{chart_id}.{ext} ──
        chart_id = uuid.uuid4()
        now = datetime.now(timezone.utc)
        year = str(now.year)
        month = f"{now.month:02d}"
        ext = chart_type.value

        upload_root = Path(settings.shared_upload_dir)
        dest_dir = upload_root / str(org_id) / "charts" / year / month
        dest_dir.mkdir(parents=True, exist_ok=True)
        file_path = dest_dir / f"{chart_id}.{ext}"

        try:
            with open(file_path, "wb") as f:
                f.write(file_bytes)
        except Exception as exc:
            logger.error(f"Failed to write chart file to storage: {exc}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to save chart file to local storage.",
            )

        # ── 7. Persist metadata in database ──
        db_chart = Chart(
            id=chart_id,
            organization_id=org_id,
            uploaded_by=uuid.UUID(current_user.id),
            title=metadata.title,
            description=metadata.description,
            chart_type=chart_type,
            storage_url=str(file_path),
            file_size_bytes=file_size,
            file_hash=file_hash,
            tags=metadata.tags,
            dataset_id=metadata.dataset_id,
            r_package=metadata.r_package,
            is_interactive=metadata.is_interactive or (chart_type == ChartType.HTML),
            is_deleted=False,
            created_at=now,
        )

        created_chart = await self.repository.create_chart(db_chart)
        await self.repository.session.commit()

        # Generate signed URL
        created_chart.signed_url = self.generate_signed_url(created_chart.id)

        # ── 8. Register in audit log ──
        AuditService.log_action_background(
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            action="ingestion.chart_uploaded",
            status="success",
            details={
                "chart_id": str(chart_id),
                "chart_type": chart_type.value,
                "file_size_bytes": file_size,
                "r_package": metadata.r_package,
                "dataset_id": str(metadata.dataset_id) if metadata.dataset_id else None,
            },
        )

        return created_chart, False

    async def get_chart_metadata_and_url(
        self, chart_id: uuid.UUID, current_user: AuthenticatedUser
    ) -> Chart:
        """Fetch chart metadata and populate signed URL, enforcing tenant isolation."""
        org_id = uuid.UUID(current_user.organization_id)
        chart = await self.repository.get_chart_by_id(org_id, chart_id)
        if not chart:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chart not found or access denied.",
            )

        # Populate signed URL
        chart.signed_url = self.generate_signed_url(chart.id)

        # Audit view if HTML/Interactive
        if chart.chart_type == ChartType.HTML:
            AuditService.log_action_background(
                organization_id=current_user.organization_id,
                user_id=current_user.id,
                action="analytics.chart_viewed",
                status="success",
                details={"chart_id": str(chart_id)},
            )

        return chart

    async def get_chart_by_id_unrestricted(self, chart_id: uuid.UUID) -> Chart | None:
        """Fetch chart metadata without organization context, validating via pre-signed URL."""
        return await self.repository.get_chart_by_id_unrestricted(chart_id)

    async def delete_chart(self, chart_id: uuid.UUID, current_user: AuthenticatedUser) -> None:
        """Perform soft delete on the chart and clean up storage file if permitted."""
        org_id = uuid.UUID(current_user.organization_id)
        chart = await self.repository.get_chart_by_id(org_id, chart_id)
        if not chart:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chart not found or access denied.",
            )

        # RBAC Check: Only uploader or admin/superadmin roles
        is_uploader = chart.uploaded_by == uuid.UUID(current_user.id)
        is_admin = "admin" in current_user.roles or "superadmin" in current_user.roles

        if not is_uploader and not is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permission denied. Only the uploader or an administrator can delete this chart.",
            )

        # Delete physical file from storage
        try:
            if os.path.exists(chart.storage_url):
                os.remove(chart.storage_url)
        except Exception as exc:
            logger.error(f"Failed to remove chart file from storage: {exc}")

        # Execute soft-delete in DB
        await self.repository.soft_delete_chart(chart_id)
        await self.repository.session.commit()

        # Audit delete
        AuditService.log_action_background(
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            action="ingestion.chart_deleted",
            status="success",
            details={"chart_id": str(chart_id)},
        )

    async def list_charts(
        self,
        current_user: AuthenticatedUser,
        chart_type: ChartType | None = None,
        tags: list[str] | None = None,
        dataset_id: uuid.UUID | None = None,
        r_package: str | None = None,
        uploaded_by: uuid.UUID | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Chart]:
        """Query and filter charts, enforcing organization isolation and soft-delete exclusions."""
        org_id = uuid.UUID(current_user.organization_id)
        charts = await self.repository.list_charts(
            org_id=org_id,
            chart_type=chart_type,
            tags=tags,
            dataset_id=dataset_id,
            r_package=r_package,
            uploaded_by=uploaded_by,
            date_from=date_from,
            date_to=date_to,
            skip=skip,
            limit=limit,
        )
        # Populate signed URL for each chart
        for chart in charts:
            chart.signed_url = self.generate_signed_url(chart.id)
        return list(charts)

    async def get_unique_tags(self, current_user: AuthenticatedUser) -> list[str]:
        """Aggregate all unique tag strings associated with active charts of the organization."""
        org_id = uuid.UUID(current_user.organization_id)
        return await self.repository.get_unique_tags(org_id)

    def generate_signed_url(self, chart_id: uuid.UUID) -> str:
        """Generate a cryptographically signed download URL valid for 1 hour."""
        expires_at = int(time.time()) + 3600  # 1 hour expiration
        message = f"{chart_id}:{expires_at}"
        signature = hmac.new(
            settings.jwt_secret_key.encode(),
            message.encode(),
            hashlib.sha256,
        ).hexdigest()
        
        return f"{settings.api_v1_prefix}/charts/{chart_id}/download?expires={expires_at}&signature={signature}"

    def verify_signed_url(self, chart_id: uuid.UUID, expires: int, signature: str) -> bool:
        """Verify the cryptographic signature and expiration of a signed download link."""
        if expires < int(time.time()):
            return False  # Expired

        message = f"{chart_id}:{expires}"
        expected = hmac.new(
            settings.jwt_secret_key.encode(),
            message.encode(),
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(expected, signature)

    def sanitize_html_content(self, html_content: str) -> str:
        """Sanitize HTML content allowing CSS/JS for plot.ly / cloudflare / jsdelivr libraries."""
        allowed_tags = [
            "div", "span", "script", "style", "svg", "canvas", "table", "tr", "td", "th",
            "thead", "tbody", "p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "li", "a",
            "img", "button", "select", "option", "input",
        ]

        def filter_attributes(tag: str, name: str, value: str) -> bool:
            # Class, id, and inline styles are globally permitted
            if name in ["class", "id", "style", "src", "href"]:
                # If script tag, restrict source library domains to trusted plot.ly CDN
                if tag == "script" and name == "src":
                    allowed_domains = ["cdn.plot.ly", "cdnjs.cloudflare.com", "cdn.jsdelivr.net"]
                    parsed = urlparse(value)
                    # netloc might be cdn.plot.ly or direct relative.
                    # Ensure only whitelist matches
                    domain = parsed.netloc
                    if not domain or domain not in allowed_domains:
                        return False
                return True
            # Allow data-* and aria-* custom attributes
            if name.startswith("data-") or name.startswith("aria-"):
                return True
            return False

        cleaner = bleach.Cleaner(
            tags=allowed_tags,
            attributes=filter_attributes,
            strip=True,
            styles=["*"],  # Allow css styles inside tag attribute
        )
        return cleaner.clean(html_content)
