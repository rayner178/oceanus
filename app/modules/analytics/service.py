from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from app.modules.auth.schemas import AuthenticatedUser
from app.modules.analytics.repository import AnalyticsRepository
from app.modules.analytics.schemas import (
    AlertEventRead,
    AlertRuleCreate,
    AlertRuleRead,
    MetricPoint,
    MetricQuery,
    MetricSeriesResponse,
    AnomalyRead,
    ForecastSeriesRead,
    CoralBleachingPredictionRead,
    WaterQualityAnalysisRead,
)
from typing import Any


from app.core.utils import parse_uuid

from fastapi import HTTPException, status

class AnalyticsService:
    def __init__(self, repository: AnalyticsRepository) -> None:
        self.repository = repository

    async def get_metric_series(self, query: MetricQuery, current_user: AuthenticatedUser) -> MetricSeriesResponse:
        org_id = parse_uuid(current_user.organization_id)
        
        # Verify permissions/existence of indicator here if necessary
        
        series_data = await self.repository.query_metric_series(org_id, query)
        points = [MetricPoint(bucket=row["bucket"], value=Decimal(str(row["value"])) if row["value"] is not None else Decimal("0.0")) for row in series_data]
        
        return MetricSeriesResponse(
            organization_id=current_user.organization_id,
            indicator_id=query.indicator_id,
            aggregation=query.aggregation,
            points=points,
        )

    async def recompute_metrics(self, query: MetricQuery, current_user: AuthenticatedUser) -> dict[str, str]:
        return {"status": "accepted"}

    async def create_alert_rule(self, payload: AlertRuleCreate, current_user: AuthenticatedUser) -> AlertRuleRead:
        org_uuid = parse_uuid(current_user.organization_id)
        user_uuid = parse_uuid(current_user.id) if current_user.id else None
        try:
            rule = await self.repository.create_alert_rule(org_uuid, payload, created_by_user_id=user_uuid)
            await self.repository.session.commit()
            return AlertRuleRead.model_validate(rule, from_attributes=True)
        except Exception as e:
            await self.repository.session.rollback()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    async def list_alert_events(self, current_user: AuthenticatedUser) -> list[AlertEventRead]:
        org_uuid = parse_uuid(current_user.organization_id)
        try:
            events = await self.repository.list_alert_events(org_uuid)
            return [AlertEventRead.model_validate(event, from_attributes=True) for event in events]
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    async def list_anomalies(
        self,
        indicator_id: str | None,
        site_id: str | None,
        limit: int,
        offset: int,
        current_user: AuthenticatedUser
    ) -> list[AnomalyRead]:
        org_uuid = parse_uuid(current_user.organization_id)
        ind_uuid = parse_uuid(indicator_id) if indicator_id else None
        site_uuid = parse_uuid(site_id) if site_id else None
        try:
            anomalies = await self.repository.list_anomalies(
                org_uuid, indicator_id=ind_uuid, site_id=site_uuid, limit=limit, offset=offset
            )
            return [AnomalyRead.model_validate(an, from_attributes=True) for an in anomalies]
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    async def trigger_anomaly_detection(
        self,
        indicator_id: str,
        sensor_id: str | None,
        threshold: float,
        current_user: AuthenticatedUser,
        redis_client: Any
    ) -> dict[str, str]:
        org_uuid = parse_uuid(current_user.organization_id)
        ind_uuid = parse_uuid(indicator_id)
        sens_uuid = parse_uuid(sensor_id) if sensor_id else None
        
        if redis_client:
            await redis_client.enqueue_job(
                "run_anomaly_detection_job",
                str(org_uuid),
                str(ind_uuid),
                str(sens_uuid) if sens_uuid else None,
                threshold
            )
            return {"status": "accepted", "message": "Anomaly detection task triggered in background."}
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Background queue not configured."
            )

    async def list_forecasts(
        self,
        indicator_id: str,
        sensor_id: str | None,
        current_user: AuthenticatedUser
    ) -> list[ForecastSeriesRead]:
        org_uuid = parse_uuid(current_user.organization_id)
        ind_uuid = parse_uuid(indicator_id)
        sens_uuid = parse_uuid(sensor_id) if sensor_id else None
        try:
            forecasts = await self.repository.list_forecasts(org_uuid, ind_uuid, sens_uuid)
            return [ForecastSeriesRead.model_validate(fc, from_attributes=True) for fc in forecasts]
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    async def trigger_forecasting(
        self,
        indicator_id: str,
        sensor_id: str | None,
        steps: int,
        current_user: AuthenticatedUser,
        redis_client: Any
    ) -> dict[str, str]:
        org_uuid = parse_uuid(current_user.organization_id)
        ind_uuid = parse_uuid(indicator_id)
        sens_uuid = parse_uuid(sensor_id) if sensor_id else None
        
        if redis_client:
            await redis_client.enqueue_job(
                "run_forecasting_job",
                str(org_uuid),
                str(ind_uuid),
                str(sens_uuid) if sens_uuid else None,
                steps
            )
            return {"status": "accepted", "message": "Forecasting task triggered in background."}
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Background queue not configured."
            )

    async def list_bleaching_predictions(
        self,
        sensor_id: str | None,
        limit: int,
        current_user: AuthenticatedUser
    ) -> list[CoralBleachingPredictionRead]:
        org_uuid = parse_uuid(current_user.organization_id)
        sens_uuid = parse_uuid(sensor_id) if sensor_id else None
        try:
            predictions = await self.repository.list_bleaching_predictions(org_uuid, sens_uuid, limit)
            return [CoralBleachingPredictionRead.model_validate(p, from_attributes=True) for p in predictions]
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    async def trigger_bleaching_prediction(
        self,
        sensor_id: str,
        mmm_threshold: float,
        current_user: AuthenticatedUser,
        redis_client: Any
    ) -> dict[str, str]:
        org_uuid = parse_uuid(current_user.organization_id)
        sens_uuid = parse_uuid(sensor_id)
        
        if redis_client:
            await redis_client.enqueue_job(
                "run_coral_bleaching_job",
                str(org_uuid),
                str(sens_uuid),
                mmm_threshold
            )
            return {"status": "accepted", "message": "Coral bleaching prediction task triggered in background."}
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Background queue not configured."
            )

    async def list_water_quality_analyses(
        self,
        sensor_id: str | None,
        limit: int,
        current_user: AuthenticatedUser
    ) -> list[WaterQualityAnalysisRead]:
        org_uuid = parse_uuid(current_user.organization_id)
        sens_uuid = parse_uuid(sensor_id) if sensor_id else None
        try:
            analyses = await self.repository.list_water_quality_analyses(org_uuid, sens_uuid, limit)
            return [WaterQualityAnalysisRead.model_validate(a, from_attributes=True) for a in analyses]
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    async def trigger_water_quality_analysis(
        self,
        sensor_id: str,
        current_user: AuthenticatedUser,
        redis_client: Any
    ) -> dict[str, str]:
        org_uuid = parse_uuid(current_user.organization_id)
        sens_uuid = parse_uuid(sensor_id)
        
        if redis_client:
            await redis_client.enqueue_job(
                "run_water_quality_job",
                str(org_uuid),
                str(sens_uuid)
            )
            return {"status": "accepted", "message": "Water quality analysis task triggered in background."}
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Background queue not configured."
            )

