from fastapi import APIRouter, Depends, status, Request, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import io
import csv

from app.db.session import get_db_session
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.analytics.repository import AnalyticsRepository
from app.modules.analytics.schemas import (
    AlertEventRead,
    AlertRuleCreate,
    AlertRuleRead,
    MetricQuery,
    MetricSeriesResponse,
    AnomalyRead,
    ForecastSeriesRead,
    AnomalyTrigger,
    ForecastTrigger,
    CoralBleachingPredictionRead,
    WaterQualityAnalysisRead,
    BleachingPredictTrigger,
    WaterQualityPredictTrigger,
)
from app.modules.analytics.service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


def get_analytics_service(session: AsyncSession = Depends(get_db_session)) -> AnalyticsService:
    return AnalyticsService(AnalyticsRepository(session))


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str | None = None):
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
        
    try:
        from app.core.security import decode_token
        claims = decode_token(token)
        org_id = claims.get("organization_id")
        if not org_id:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
        
    from app.core.websocket import manager
    await manager.connect(websocket, str(org_id))
    
    try:
        while True:
            # Maintain connection and listen for client-side keepalive/pings
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket, str(org_id))


@router.get("/indicator-series", response_model=MetricSeriesResponse, status_code=status.HTTP_200_OK)
async def get_metric_series(
    query: MetricQuery = Depends(),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> MetricSeriesResponse:
    return await service.get_metric_series(query, current_user)

@router.get("/indicator-series/export", status_code=status.HTTP_200_OK)
async def export_metric_series(
    query: MetricQuery = Depends(),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
):
    series = await service.get_metric_series(query, current_user)
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["bucket", "value"])
    for point in series.points:
        writer.writerow([point.bucket.isoformat(), str(point.value)])
    
    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=export_{query.indicator_id}.csv"}
    )


@router.post("/indicator-series/recompute", status_code=status.HTTP_202_ACCEPTED)
async def recompute_metrics(
    payload: MetricQuery,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> dict[str, str]:
    return await service.recompute_metrics(payload, current_user)


@router.post("/alerts/rules", response_model=AlertRuleRead, status_code=status.HTTP_201_CREATED)
async def create_alert_rule(
    payload: AlertRuleCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> AlertRuleRead:
    return await service.create_alert_rule(payload, current_user)


@router.get("/alerts/events", response_model=list[AlertEventRead], status_code=status.HTTP_200_OK)
async def list_alert_events(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> list[AlertEventRead]:
    return await service.list_alert_events(current_user)


@router.get("/anomalies", response_model=list[AnomalyRead], status_code=status.HTTP_200_OK)
async def list_anomalies(
    indicator_id: str | None = None,
    site_id: str | None = None,
    limit: int = 100,
    offset: int = 0,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> list[AnomalyRead]:
    return await service.list_anomalies(indicator_id, site_id, limit, offset, current_user)


@router.post("/anomalies/detect", status_code=status.HTTP_202_ACCEPTED)
async def trigger_anomaly_detection(
    payload: AnomalyTrigger,
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> dict[str, str]:
    redis_client = getattr(request.app.state, "redis", None)
    return await service.trigger_anomaly_detection(
        payload.indicator_id, payload.sensor_id, payload.threshold, current_user, redis_client
    )


@router.get("/forecast", response_model=list[ForecastSeriesRead], status_code=status.HTTP_200_OK)
async def list_forecasts(
    indicator_id: str,
    sensor_id: str | None = None,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> list[ForecastSeriesRead]:
    return await service.list_forecasts(indicator_id, sensor_id, current_user)


@router.post("/forecast/generate", status_code=status.HTTP_202_ACCEPTED)
async def trigger_forecast_generation(
    payload: ForecastTrigger,
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> dict[str, str]:
    redis_client = getattr(request.app.state, "redis", None)
    return await service.trigger_forecasting(
        payload.indicator_id, payload.sensor_id, payload.steps, current_user, redis_client
    )


@router.get("/predict/bleaching", response_model=list[CoralBleachingPredictionRead], status_code=status.HTTP_200_OK)
async def list_coral_bleaching_predictions(
    sensor_id: str | None = None,
    limit: int = 100,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> list[CoralBleachingPredictionRead]:
    return await service.list_bleaching_predictions(sensor_id, limit, current_user)


@router.post("/predict/bleaching", status_code=status.HTTP_202_ACCEPTED)
async def trigger_coral_bleaching_prediction(
    payload: BleachingPredictTrigger,
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> dict[str, str]:
    redis_client = getattr(request.app.state, "redis", None)
    return await service.trigger_bleaching_prediction(
        payload.sensor_id, payload.mmm_threshold, current_user, redis_client
    )


@router.get("/predict/water-quality", response_model=list[WaterQualityAnalysisRead], status_code=status.HTTP_200_OK)
async def list_water_quality_analyses(
    sensor_id: str | None = None,
    limit: int = 100,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> list[WaterQualityAnalysisRead]:
    return await service.list_water_quality_analyses(sensor_id, limit, current_user)


@router.post("/predict/water-quality", status_code=status.HTTP_202_ACCEPTED)
async def trigger_water_quality_analysis(
    payload: WaterQualityPredictTrigger,
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> dict[str, str]:
    redis_client = getattr(request.app.state, "redis", None)
    return await service.trigger_water_quality_analysis(
        payload.sensor_id, current_user, redis_client
    )


@router.patch("/alerts/events/{event_id}/resolve", status_code=status.HTTP_200_OK)
async def resolve_alert_event(
    event_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    import uuid
    from app.modules.analytics.models import AlertEvent
    from sqlalchemy import select
    org_id = uuid.UUID(current_user.organization_id)
    ev_id = uuid.UUID(event_id)
    
    stmt = select(AlertEvent).where(AlertEvent.organization_id == org_id, AlertEvent.id == ev_id)
    result = await db.execute(stmt)
    event = result.scalar_one_or_none()
    
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert event not found.")
        
    event.status = "resolved"
    await db.commit()
    return {"message": "Alert resolved successfully."}


