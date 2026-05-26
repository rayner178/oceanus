from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.modules.analytics.schemas import AlertRuleCreate, MetricQuery
import uuid

from sqlalchemy import select
from app.modules.analytics.models import AlertRule, AlertEvent, Anomaly, ForecastSeries, CoralBleachingPrediction, WaterQualityAnalysis
from datetime import datetime, timezone

class AnalyticsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def query_metric_series(self, organization_id: uuid.UUID, query: MetricQuery) -> list[dict]:
        duration = query.end_at - query.start_at
        if duration.days > 30:
            view_name = "observation_daily_aggregates"
        else:
            view_name = "observation_hourly_aggregates"

        aggr_column = "avg_value"
        if query.aggregation == "min":
            aggr_column = "min_value"
        elif query.aggregation == "max":
            aggr_column = "max_value"
        elif query.aggregation == "count":
            aggr_column = "count_value"
            
        sql = f"""
            SELECT bucket, {aggr_column} as value
            FROM {view_name}
            WHERE organization_id = :org_id
              AND indicator_id = :indicator_id
              AND bucket >= :start_at
              AND bucket <= :end_at
        """
        
        params = {
            "org_id": organization_id,
            "indicator_id": uuid.UUID(query.indicator_id),
            "start_at": query.start_at,
            "end_at": query.end_at,
        }
        
        if query.sensor_id:
            sql += " AND sensor_id = :sensor_id"
            params["sensor_id"] = uuid.UUID(query.sensor_id)
            
        sql += " ORDER BY bucket ASC"
        
        result = await self.session.execute(text(sql), params)
        rows = result.fetchall()
        return [{"bucket": row.bucket, "value": row.value} for row in rows]

    async def list_alert_events(self, organization_id: uuid.UUID) -> list[AlertEvent]:
        stmt = (
            select(AlertEvent)
            .where(AlertEvent.organization_id == organization_id)
            .order_by(AlertEvent.triggered_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_alert_rule(
        self,
        organization_id: uuid.UUID,
        payload: AlertRuleCreate,
        created_by_user_id: uuid.UUID | None = None,
    ) -> AlertRule:
        rule = AlertRule(
            id=uuid.uuid4(),
            organization_id=organization_id,
            name=payload.name,
            indicator_id=uuid.UUID(payload.indicator_id),
            unit_id=uuid.UUID(payload.unit_id) if payload.unit_id else None,
            operator=payload.operator,
            threshold=payload.threshold,
            site_id=uuid.UUID(payload.site_id) if payload.site_id else None,
            station_id=uuid.UUID(payload.station_id) if payload.station_id else None,
            sensor_id=uuid.UUID(payload.sensor_id) if payload.sensor_id else None,
            is_enabled=True,
            created_by_user_id=created_by_user_id,
            created_at=datetime.now(timezone.utc),
        )
        self.session.add(rule)
        await self.session.flush()
        return rule

    async def list_anomalies(
        self,
        organization_id: uuid.UUID,
        indicator_id: uuid.UUID | None = None,
        site_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0
    ) -> list[Anomaly]:
        stmt = select(Anomaly).where(Anomaly.organization_id == organization_id)
        if indicator_id:
            stmt = stmt.where(Anomaly.indicator_id == indicator_id)
        if site_id:
            stmt = stmt.where(Anomaly.site_id == site_id)
        stmt = stmt.order_by(Anomaly.observation_time.desc()).limit(limit).offset(offset)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def bulk_insert_anomalies(self, anomalies: list[Anomaly]) -> None:
        self.session.add_all(anomalies)
        await self.session.flush()

    async def clear_anomalies(
        self,
        organization_id: uuid.UUID,
        indicator_id: uuid.UUID,
        sensor_id: uuid.UUID | None = None
    ) -> None:
        from sqlalchemy import delete
        stmt = delete(Anomaly).where(
            Anomaly.organization_id == organization_id,
            Anomaly.indicator_id == indicator_id
        )
        if sensor_id:
            stmt = stmt.where(Anomaly.sensor_id == sensor_id)
        await self.session.execute(stmt)

    async def list_forecasts(
        self,
        organization_id: uuid.UUID,
        indicator_id: uuid.UUID,
        sensor_id: uuid.UUID | None = None
    ) -> list[ForecastSeries]:
        stmt = select(ForecastSeries).where(
            ForecastSeries.organization_id == organization_id,
            ForecastSeries.indicator_id == indicator_id
        )
        if sensor_id:
            stmt = stmt.where(ForecastSeries.sensor_id == sensor_id)
        stmt = stmt.order_by(ForecastSeries.forecast_time.asc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def bulk_insert_forecasts(self, forecasts: list[ForecastSeries]) -> None:
        self.session.add_all(forecasts)
        await self.session.flush()

    async def clear_forecasts(
        self,
        organization_id: uuid.UUID,
        indicator_id: uuid.UUID,
        sensor_id: uuid.UUID | None = None
    ) -> None:
        from sqlalchemy import delete
        stmt = delete(ForecastSeries).where(
            ForecastSeries.organization_id == organization_id,
            ForecastSeries.indicator_id == indicator_id
        )
        if sensor_id:
            stmt = stmt.where(ForecastSeries.sensor_id == sensor_id)
        await self.session.execute(stmt)

    async def fetch_historical_observations(
        self,
        organization_id: uuid.UUID,
        indicator_id: uuid.UUID,
        sensor_id: uuid.UUID | None = None,
        limit: int = 1000
    ) -> list[dict]:
        from app.modules.ingestion.models import Observation
        stmt = select(Observation).where(
            Observation.organization_id == organization_id,
            Observation.indicator_id == indicator_id,
            Observation.value_type == "numeric"
        )
        if sensor_id:
            stmt = stmt.where(Observation.sensor_id == sensor_id)
        stmt = stmt.order_by(Observation.observed_at.asc()).limit(limit)
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [
            {
                "observed_at": r.observed_at,
                "numeric_value": float(r.numeric_value),
                "site_id": getattr(r, "site_id", None),
                "station_id": getattr(r, "station_id", None),
                "sensor_id": r.sensor_id
            }
            for r in rows if r.numeric_value is not None
        ]

    async def list_bleaching_predictions(
        self,
        organization_id: uuid.UUID,
        sensor_id: uuid.UUID | None = None,
        limit: int = 100
    ) -> list[CoralBleachingPrediction]:
        stmt = select(CoralBleachingPrediction).where(CoralBleachingPrediction.organization_id == organization_id)
        if sensor_id:
            stmt = stmt.where(CoralBleachingPrediction.sensor_id == sensor_id)
        stmt = stmt.order_by(CoralBleachingPrediction.prediction_date.desc()).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def bulk_insert_bleaching_predictions(self, predictions: list[CoralBleachingPrediction]) -> None:
        self.session.add_all(predictions)
        await self.session.flush()

    async def clear_bleaching_predictions(
        self,
        organization_id: uuid.UUID,
        sensor_id: uuid.UUID
    ) -> None:
        from sqlalchemy import delete
        stmt = delete(CoralBleachingPrediction).where(
            CoralBleachingPrediction.organization_id == organization_id,
            CoralBleachingPrediction.sensor_id == sensor_id
        )
        await self.session.execute(stmt)

    async def list_water_quality_analyses(
        self,
        organization_id: uuid.UUID,
        sensor_id: uuid.UUID | None = None,
        limit: int = 100
    ) -> list[WaterQualityAnalysis]:
        stmt = select(WaterQualityAnalysis).where(WaterQualityAnalysis.organization_id == organization_id)
        if sensor_id:
            stmt = stmt.where(WaterQualityAnalysis.sensor_id == sensor_id)
        stmt = stmt.order_by(WaterQualityAnalysis.analysis_date.desc()).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def bulk_insert_water_quality_analyses(self, analyses: list[WaterQualityAnalysis]) -> None:
        self.session.add_all(analyses)
        await self.session.flush()

    async def clear_water_quality_analyses(
        self,
        organization_id: uuid.UUID,
        sensor_id: uuid.UUID
    ) -> None:
        from sqlalchemy import delete
        stmt = delete(WaterQualityAnalysis).where(
            WaterQualityAnalysis.organization_id == organization_id,
            WaterQualityAnalysis.sensor_id == sensor_id
        )
        await self.session.execute(stmt)

