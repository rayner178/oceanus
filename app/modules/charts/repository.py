import uuid
from datetime import datetime
from typing import Sequence

from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.charts.models import Chart, ChartType, Report



class ChartRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_chart(self, chart: Chart) -> Chart:
        self.session.add(chart)
        await self.session.flush()
        return chart

    async def get_chart_by_hash(self, org_id: uuid.UUID, file_hash: str) -> Chart | None:
        """Lookup an active chart by its file hash and organization ID to prevent duplicates."""
        stmt = (
            select(Chart)
            .where(
                Chart.organization_id == org_id,
                Chart.file_hash == file_hash,
                Chart.is_deleted.is_(False),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_chart_by_id(self, org_id: uuid.UUID, chart_id: uuid.UUID) -> Chart | None:
        """Retrieve an active chart by its ID, ensuring organization isolation."""
        stmt = (
            select(Chart)
            .where(
                Chart.organization_id == org_id,
                Chart.id == chart_id,
                Chart.is_deleted.is_(False),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_chart_by_id_unrestricted(self, chart_id: uuid.UUID) -> Chart | None:
        """Retrieve an active chart by its ID without organization isolation (used for verified pre-signed URLs)."""
        stmt = (
            select(Chart)
            .where(
                Chart.id == chart_id,
                Chart.is_deleted.is_(False),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_charts(
        self,
        org_id: uuid.UUID,
        chart_type: ChartType | None = None,
        tags: list[str] | None = None,
        dataset_id: uuid.UUID | None = None,
        r_package: str | None = None,
        uploaded_by: uuid.UUID | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Chart]:
        """Query and filter charts, enforcing organization isolation and soft-delete exclusions."""
        stmt = select(Chart).where(Chart.organization_id == org_id, Chart.is_deleted.is_(False))

        if chart_type:
            stmt = stmt.where(Chart.chart_type == chart_type)
        if dataset_id:
            stmt = stmt.where(Chart.dataset_id == dataset_id)
        if r_package:
            stmt = stmt.where(Chart.r_package == r_package)
        if uploaded_by:
            stmt = stmt.where(Chart.uploaded_by == uploaded_by)
        if date_from:
            stmt = stmt.where(Chart.created_at >= date_from)
        if date_to:
            stmt = stmt.where(Chart.created_at <= date_to)

        if tags:
            # Query JSONB array contains: all elements in `tags` list must exist inside Chart.tags
            stmt = stmt.where(Chart.tags.contains(tags))

        stmt = stmt.order_by(Chart.created_at.desc()).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_unique_tags(self, org_id: uuid.UUID) -> list[str]:
        """Aggregate all unique tag strings associated with active charts of the organization."""
        # Query active charts tags list
        stmt = select(Chart.tags).where(Chart.organization_id == org_id, Chart.is_deleted.is_(False))
        result = await self.session.execute(stmt)
        
        unique_tags = set()
        for tags_list in result.scalars().all():
            if isinstance(tags_list, list):
                for tag in tags_list:
                    unique_tags.add(str(tag))
        return sorted(list(unique_tags))

    async def soft_delete_chart(self, chart_id: uuid.UUID) -> None:
        """Mark chart as deleted without purging metadata records from the database."""
        stmt = update(Chart).where(Chart.id == chart_id).values(is_deleted=True)
        await self.session.execute(stmt)
        await self.session.flush()


class ReportRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_report(self, report: Report) -> Report:
        self.session.add(report)
        await self.session.flush()
        return report

    async def get_report_by_id(self, org_id: uuid.UUID, report_id: uuid.UUID) -> Report | None:
        """Retrieve a report by its ID, ensuring organization isolation."""
        stmt = (
            select(Report)
            .where(
                Report.organization_id == org_id,
                Report.id == report_id,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_report_by_id_unrestricted(self, report_id: uuid.UUID) -> Report | None:
        """Retrieve a report by its ID without organization isolation (used for verified HMAC pre-signed URLs)."""
        stmt = select(Report).where(Report.id == report_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_reports(
        self,
        org_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Report]:
        """Query reports, enforcing organization isolation."""
        stmt = (
            select(Report)
            .where(Report.organization_id == org_id)
            .order_by(Report.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def commit(self) -> None:
        await self.session.commit()

