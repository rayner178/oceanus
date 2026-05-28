from arq.connections import RedisSettings
import uuid
import tempfile
import os
import json
import codecs
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import SessionLocal
from app.core.config import settings
from app.modules.ingestion.repository import IngestionRepository
from app.modules.ingestion.service import IngestionService
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.ingestion.schemas import DatasetCreate
from app.modules.ingestion.models import IngestionJob, Dataset
from app.modules.analytics.repository import AnalyticsRepository

async def startup(ctx):
    pass

async def shutdown(ctx):
    pass

async def process_file_background(ctx, job_id: str, dataset_payload_json: str, temp_file_path: str, user_dict: dict):
    # This is a robust background task running outside the web server.
    print(f"Starting background job {job_id} for file {temp_file_path}")
    
    dataset_payload = DatasetCreate(**json.loads(dataset_payload_json))
    current_user = AuthenticatedUser(**user_dict)
    
    async with SessionLocal() as session:
        repo = IngestionRepository(session)
        service = IngestionService(repo)
        
        organization_id = uuid.UUID(current_user.organization_id)
        job_uuid = uuid.UUID(job_id)
        
        job = await repo.get_job(organization_id, job_uuid)
        if not job:
            print(f"Job {job_id} not found!")
            return
        
        job.status = "processing"
        await repo.commit()
        
        try:
            with open(temp_file_path, "rb") as f:
                # We mock a small wrapper around the file so _parse_file can read it
                rows = service._parse_file(temp_file_path, f)
            job.records_received = len(rows)
            await repo.commit()
            
            # Reconstruct ObservationWrite objects
            from app.modules.ingestion.schemas import ObservationWrite
            from pydantic import ValidationError
            observations = []
            issues = []
            for row_number, row in enumerate(rows, start=1):
                try:
                    observations.append(ObservationWrite.model_validate(row))
                except ValidationError as exc:
                    for error in exc.errors():
                        issues.append({
                            "row_number": row_number,
                            "field": ".".join(str(p) for p in error["loc"]),
                            "message": error["msg"]
                        })
            
            if issues:
                from app.modules.ingestion.exceptions import IngestionValidationError
                raise IngestionValidationError("Uploaded file contains invalid rows.", issues)
                
            # Perform DB insertions
            methodology, normalized_observations = await service._validate_and_normalize(
                organization_id,
                dataset_payload.methodology_code,
                observations,
                job_id=job_id,
            )
            
            now = datetime.now(timezone.utc)
            dataset = Dataset(
                organization_id=organization_id,
                methodology_id=methodology.id if methodology else None,
                code=dataset_payload.code.strip(),
                name=dataset_payload.name.strip(),
                source_type=dataset_payload.source_type,
                status="published",
                created_at=now,
                updated_at=now,
            )
            dataset = await repo.create_dataset(dataset)
            
            from app.modules.ingestion.models import Observation
            db_observations = [
                Observation(
                    organization_id=organization_id,
                    dataset_id=dataset.id,
                    sensor_id=item.sensor_id,
                    indicator_id=item.indicator_id,
                    methodology_id=item.methodology_id,
                    unit_id=item.unit_id,
                    observed_at=item.observed_at,
                    value_type=item.value_type,
                    numeric_value=item.numeric_value,
                    text_value=item.text_value,
                    boolean_value=item.boolean_value,
                    json_value=item.json_value,
                    quality_flag=item.quality_flag,
                    ingest_source="file_upload",
                    payload=item.payload,
                )
                for item in normalized_observations
            ]
            await repo.bulk_create_observations(db_observations)
            observed_at_values = [item.observed_at for item in normalized_observations]
            await repo.refresh_observation_aggregates(
                min(observed_at_values),
                max(observed_at_values),
            )
            
            job.dataset_id = dataset.id
            job.status = "completed"
            job.completed_at = datetime.now(timezone.utc)
            job.records_persisted = len(db_observations)
            await repo.commit()
            print(f"Job {job_id} completed successfully!")
            
        except Exception as e:
            await repo.rollback()
            job.status = "failed"
            job.error_message = str(e)
            job.completed_at = datetime.now(timezone.utc)
            await repo.commit()
            print(f"Job {job_id} failed: {e}")
        finally:
            # Cleanup temp file
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)

async def evaluate_alert_rules(ctx):
    print(f"[{datetime.now(timezone.utc).isoformat()}] Running Alert Evaluation Engine...")
    
    # Optimizacion critica: Consultar SOLO las observaciones crudas de los ultimos 5-10 minutos
    # Al ser un hypertable, la busqueda sobre observed_at filtra el 'chunk' reciente de inmediato, 
    # por lo que no tocamos la data historica masiva de PostgreSQL/TimescaleDB.
    
    from sqlalchemy import text
    from decimal import Decimal
    
    async with SessionLocal() as session:
        # 1. Fetch all active alert rules. In a very large SaaS, we would paginate or shard this.
        rules_query = text("""
            SELECT id, organization_id, indicator_id, operator, threshold, site_id, station_id, sensor_id
            FROM alert_rules
            WHERE is_enabled = true
        """)
        rules_result = await session.execute(rules_query)
        active_rules = rules_result.fetchall()
        
        if not active_rules:
            return
            
        # 2. Extract unique parameters to filter our observations query
        indicator_ids = list(set(str(r.indicator_id) for r in active_rules))
        org_ids = list(set(str(r.organization_id) for r in active_rules))
        
        # 3. Query the raw observations for the last 6 minutes (overlapping slightly with the 5min cron)
        # We group by sensor to apply the rule at the most granular level.
        recent_obs_query = text("""
            SELECT organization_id, indicator_id, sensor_id, avg(numeric_value) as avg_val
            FROM observations
            WHERE observed_at >= NOW() - INTERVAL '6 minutes'
              AND value_type = 'numeric'
              AND indicator_id = ANY(:indicator_ids)
              AND organization_id = ANY(:org_ids)
            GROUP BY organization_id, indicator_id, sensor_id
        """)
        
        obs_result = await session.execute(recent_obs_query, {
            "indicator_ids": indicator_ids,
            "org_ids": org_ids
        })
        recent_aggregates = obs_result.fetchall()
        
        # 4. In-memory comparison to prevent DB lock-ups and multiple queries
        alerts_to_create = []
        for rule in active_rules:
            for obs in recent_aggregates:
                # Basic tenant/indicator matching
                if str(rule.organization_id) != str(obs.organization_id) or str(rule.indicator_id) != str(obs.indicator_id):
                    continue
                    
                # Strict matching if rule specified a sensor/station/site
                if rule.sensor_id and str(rule.sensor_id) != str(obs.sensor_id):
                    continue
                    
                # Threshold evaluation
                val = Decimal(str(obs.avg_val))
                is_triggered = False
                
                if rule.operator == '>=' and val >= rule.threshold:
                    is_triggered = True
                elif rule.operator == '>' and val > rule.threshold:
                    is_triggered = True
                elif rule.operator == '<=' and val <= rule.threshold:
                    is_triggered = True
                elif rule.operator == '<' and val < rule.threshold:
                    is_triggered = True
                elif rule.operator == '==' and val == rule.threshold:
                    is_triggered = True
                elif rule.operator == '!=' and val != rule.threshold:
                    is_triggered = True
                    
                if is_triggered:
                    # Append alert payload
                    alerts_to_create.append({
                        "id": str(uuid.uuid4()),
                        "organization_id": rule.organization_id,
                        "rule_id": rule.id,
                        "indicator_id": rule.indicator_id,
                        "triggered_at": datetime.now(timezone.utc),
                        "observed_value": val,
                        "severity": "high",  # Could be dynamic based on rule config
                        "status": "open"
                    })
                    
        # 5. Bulk insert triggered alerts
        if alerts_to_create:
            insert_alert_query = text("""
                INSERT INTO alert_events (id, organization_id, rule_id, indicator_id, triggered_at, observed_value, severity, status)
                VALUES (:id, :organization_id, :rule_id, :indicator_id, :triggered_at, :observed_value, :severity, :status)
            """)
            await session.execute(insert_alert_query, alerts_to_create)
            await session.commit()
            print(f"[{datetime.now(timezone.utc).isoformat()}] Generated {len(alerts_to_create)} new alerts.")
            
            # Publish to Redis Pub/Sub so connected WebSockets receive alerts in real-time
            redis = ctx.get("redis")
            if redis:
                for alert in alerts_to_create:
                    event = {
                        "type": "alert_triggered",
                        "data": {
                            "id": str(alert["id"]),
                            "organization_id": str(alert["organization_id"]),
                            "rule_id": str(alert["rule_id"]),
                            "indicator_id": str(alert["indicator_id"]),
                            "triggered_at": alert["triggered_at"].isoformat(),
                            "observed_value": float(alert["observed_value"]),
                            "severity": alert["severity"],
                            "status": alert["status"]
                        }
                    }
                    await redis.publish(
                        f"org:{str(alert['organization_id'])}:alerts",
                        json.dumps(event)
                    )


async def run_anomaly_detection_job(ctx, organization_id: str, indicator_id: str, sensor_id: str | None = None, threshold: float = 3.0):
    print(f"Starting background anomaly detection job for org={organization_id}, indicator={indicator_id}, sensor={sensor_id}, threshold={threshold}")
    
    org_uuid = uuid.UUID(organization_id)
    ind_uuid = uuid.UUID(indicator_id)
    sens_uuid = uuid.UUID(sensor_id) if sensor_id else None
    
    from app.modules.analytics.algorithms import detect_anomalies_zscore
    from app.modules.analytics.models import Anomaly
    
    async with SessionLocal() as session:
        repo = AnalyticsRepository(session)
        
        # 1. Fetch observations
        obs = await repo.fetch_historical_observations(org_uuid, ind_uuid, sens_uuid)
        if len(obs) < 3:
            print(f"Not enough observations ({len(obs)}) to run anomaly detection.")
            return
            
        timestamps = [item["observed_at"] for item in obs]
        values = [item["numeric_value"] for item in obs]
        
        # 2. Run detection
        anomalies = detect_anomalies_zscore(timestamps, values, threshold=threshold)
        
        try:
            # 3. Clear old anomalies
            await repo.clear_anomalies(org_uuid, ind_uuid, sens_uuid)
            
            # 4. Insert new anomalies
            db_anomalies = [
                Anomaly(
                    organization_id=org_uuid,
                    site_id=obs[anom["index"]]["site_id"],
                    station_id=obs[anom["index"]]["station_id"],
                    sensor_id=obs[anom["index"]]["sensor_id"],
                    indicator_id=ind_uuid,
                    observation_time=anom["time"],
                    observed_value=anom["value"],
                    threshold_lower=anom["threshold_lower"],
                    threshold_upper=anom["threshold_upper"],
                    deviation=anom["deviation"],
                    anomaly_type="z_score",
                    created_at=datetime.now(timezone.utc)
                )
                for anom in anomalies
            ]
            await repo.bulk_insert_anomalies(db_anomalies)
            await repo.commit()
            print(f"Anomaly detection job completed successfully! Found {len(db_anomalies)} anomalies.")
        except Exception as e:
            await repo.rollback()
            print(f"Anomaly detection job failed: {e}")


async def run_forecasting_job(ctx, organization_id: str, indicator_id: str, sensor_id: str | None = None, steps: int = 14):
    print(f"Starting background forecasting job for org={organization_id}, indicator={indicator_id}, sensor={sensor_id}, steps={steps}")
    
    org_uuid = uuid.UUID(organization_id)
    ind_uuid = uuid.UUID(indicator_id)
    sens_uuid = uuid.UUID(sensor_id) if sensor_id else None
    
    from app.modules.analytics.algorithms import compute_time_series_forecast
    from app.modules.analytics.models import ForecastSeries
    
    async with SessionLocal() as session:
        repo = AnalyticsRepository(session)
        
        # 1. Fetch observations
        obs = await repo.fetch_historical_observations(org_uuid, ind_uuid, sens_uuid)
        if len(obs) < 2:
            print(f"Not enough observations ({len(obs)}) to run forecasting.")
            return
            
        timestamps = [item["observed_at"] for item in obs]
        values = [item["numeric_value"] for item in obs]
        
        # 2. Run forecasting
        forecast_points = compute_time_series_forecast(timestamps, values, steps=steps)
        
        # We grab site_id and station_id from the last observation to populate context if possible
        last_obs = obs[-1]
        site_uuid = last_obs["site_id"]
        station_uuid = last_obs["station_id"]
        
        try:
            # 3. Clear old forecasts
            await repo.clear_forecasts(org_uuid, ind_uuid, sens_uuid)
            
            # 4. Insert new forecasts
            db_forecasts = [
                ForecastSeries(
                    organization_id=org_uuid,
                    site_id=site_uuid,
                    station_id=station_uuid,
                    sensor_id=sens_uuid,
                    indicator_id=ind_uuid,
                    forecast_time=point["time"],
                    predicted_value=point["predicted_value"],
                    confidence_lower=point["confidence_lower"],
                    confidence_upper=point["confidence_upper"],
                    algorithm="linear_regression",
                    generated_at=datetime.now(timezone.utc)
                )
                for point in forecast_points
            ]
            await repo.bulk_insert_forecasts(db_forecasts)
            await repo.commit()
            print(f"Forecasting job completed successfully! Generated {len(db_forecasts)} points.")
        except Exception as e:
            await repo.rollback()
            print(f"Forecasting job failed: {e}")


async def run_coral_bleaching_job(ctx, organization_id: str, sensor_id: str, mmm_threshold: float = 28.0):
    print(f"Starting background coral bleaching prediction job for org={organization_id}, sensor={sensor_id}, MMM={mmm_threshold}")
    
    org_uuid = uuid.UUID(organization_id)
    sens_uuid = uuid.UUID(sensor_id)
    
    from app.modules.analytics.algorithms_ai import predict_coral_bleaching
    from app.modules.analytics.models import CoralBleachingPrediction
    from app.modules.ingestion.models import Sensor, Observation, MonitoringStation
    from decimal import Decimal
    from sqlalchemy import select
    
    async with SessionLocal() as session:
        repo = AnalyticsRepository(session)
        
        # 1. Fetch historical observations for this sensor (at least SST/temp)
        stmt = select(Observation).where(
            Observation.organization_id == org_uuid,
            Observation.sensor_id == sens_uuid,
            Observation.value_type == "numeric"
        ).order_by(Observation.observed_at.asc())
        
        res = await session.execute(stmt)
        rows = res.scalars().all()
        
        if not rows:
            print(f"No observations found for sensor={sensor_id}. Skipping prediction.")
            return
            
        timestamps = [r.observed_at for r in rows]
        values = [float(r.numeric_value) for r in rows]
        
        # 2. Run prediction algorithm
        pred = predict_coral_bleaching(timestamps, values, mmm_threshold=mmm_threshold)
        
        # Get sensor details to populate site/station context
        sensor = await session.get(Sensor, sens_uuid)
        station_id = sensor.station_id if sensor else None
        
        site_id = None
        if station_id:
            station = await session.get(MonitoringStation, station_id)
            site_id = station.site_id if station else None
            
        try:
            # 3. Clear old bleaching predictions for this sensor
            await repo.clear_bleaching_predictions(org_uuid, sens_uuid)
            
            # 4. Insert new bleaching prediction
            prediction = CoralBleachingPrediction(
                id=uuid.uuid4(),
                organization_id=org_uuid,
                site_id=site_id,
                sensor_id=sens_uuid,
                prediction_date=datetime.now(timezone.utc),
                degree_heating_weeks=Decimal(str(pred["degree_heating_weeks"])),
                sst_anomaly=Decimal(str(pred["sst_anomaly"])),
                risk_level=pred["risk_level"],
                confidence_score=Decimal(str(pred["confidence_score"])),
                generated_at=datetime.now(timezone.utc)
            )
            
            session.add(prediction)
            await session.commit()
            print(f"Coral bleaching prediction job completed successfully! Risk Level: {pred['risk_level']}")
            
            # 5. Publish to Redis Pub/Sub so UI updates instantly
            redis = ctx.get("redis")
            if redis:
                event = {
                    "type": "prediction_generated",
                    "data": {
                        "type": "coral_bleaching",
                        "id": str(prediction.id),
                        "organization_id": str(org_uuid),
                        "sensor_id": str(sens_uuid),
                        "site_id": str(site_id) if site_id else None,
                        "prediction_date": prediction.prediction_date.isoformat(),
                        "degree_heating_weeks": float(prediction.degree_heating_weeks),
                        "sst_anomaly": float(prediction.sst_anomaly),
                        "risk_level": prediction.risk_level,
                        "confidence_score": float(prediction.confidence_score)
                    }
                }
                await redis.publish(
                    f"org:{str(org_uuid)}:alerts",
                    json.dumps(event)
                )
        except Exception as e:
            await session.rollback()
            print(f"Coral bleaching prediction job failed: {e}")


async def run_water_quality_job(ctx, organization_id: str, sensor_id: str):
    print(f"Starting background water quality analysis job for org={organization_id}, sensor={sensor_id}")
    
    org_uuid = uuid.UUID(organization_id)
    sens_uuid = uuid.UUID(sensor_id)
    
    from app.modules.analytics.algorithms_ai import calculate_water_quality_index
    from app.modules.analytics.models import WaterQualityAnalysis
    from app.modules.ingestion.models import Sensor, Observation, MonitoringStation
    from app.modules.catalog.models import Indicator
    from decimal import Decimal
    from sqlalchemy import select
    
    async with SessionLocal() as session:
        repo = AnalyticsRepository(session)
        
        # 1. Get sensor and its station
        sensor = await session.get(Sensor, sens_uuid)
        if not sensor:
            print(f"Sensor {sensor_id} not found!")
            return
            
        station_id = sensor.station_id
        station = await session.get(MonitoringStation, station_id)
        site_id = station.site_id if station else None
        
        # 2. Get all sensors for this station
        stmt_sensors = select(Sensor).where(Sensor.station_id == station_id)
        res_sensors = await session.execute(stmt_sensors)
        station_sensors = res_sensors.scalars().all()
        station_sensor_ids = [s.id for s in station_sensors]
        
        # 3. Fetch latest observation for each sensor in the station
        stmt_obs = select(Observation).where(
            Observation.sensor_id.in_(station_sensor_ids),
            Observation.value_type == "numeric"
        ).order_by(Observation.observed_at.desc())
        
        res_obs = await session.execute(stmt_obs)
        obs_list = res_obs.scalars().all()
        
        # Keep latest observation per indicator
        latest_by_indicator = {}
        for obs in obs_list:
            ind_id = str(obs.indicator_id)
            if ind_id not in latest_by_indicator:
                latest_by_indicator[ind_id] = obs
                
        if not latest_by_indicator:
            print(f"No numeric observations found for station={station_id}. Skipping WQI analysis.")
            return
            
        # 4. Fetch indicator details to map by code
        stmt_inds = select(Indicator).where(Indicator.id.in_([uuid.UUID(k) for k in latest_by_indicator.keys()]))
        res_inds = await session.execute(stmt_inds)
        indicators = res_inds.scalars().all()
        
        do_val = None
        ph_val = None
        turb_val = None
        temp_val = None
        
        for ind in indicators:
            obs = latest_by_indicator[str(ind.id)]
            code = ind.code.lower().strip()
            val = float(obs.numeric_value)
            
            if "ph" in code:
                ph_val = val
            elif "do" in code or "oxygen" in code or "oxigeno" in code:
                do_val = val
            elif "turb" in code or "ntu" in code:
                turb_val = val
            elif "temp" in code:
                temp_val = val
                
        # 5. Run WQI calculator
        res_wqi = calculate_water_quality_index(
            dissolved_oxygen=do_val,
            ph=ph_val,
            turbidity=turb_val,
            temperature=temp_val
        )
        
        try:
            # 6. Clear old water quality analyses for this sensor
            await repo.clear_water_quality_analyses(org_uuid, sens_uuid)
            
            # 7. Insert new water quality analysis
            analysis = WaterQualityAnalysis(
                id=uuid.uuid4(),
                organization_id=org_uuid,
                site_id=site_id,
                sensor_id=sens_uuid,
                analysis_date=datetime.now(timezone.utc),
                wqi_score=Decimal(str(res_wqi["wqi_score"])),
                wqi_class=res_wqi["wqi_class"],
                dissolved_oxygen=Decimal(str(do_val)) if do_val is not None else None,
                ph=Decimal(str(ph_val)) if ph_val is not None else None,
                turbidity=Decimal(str(turb_val)) if turb_val is not None else None,
                temperature=Decimal(str(temp_val)) if temp_val is not None else None,
                is_pollution_event=res_wqi["is_pollution_event"],
                generated_at=datetime.now(timezone.utc)
            )
            
            session.add(analysis)
            await session.commit()
            print(f"Water quality index analysis completed! WQI Score: {res_wqi['wqi_score']} ({res_wqi['wqi_class']})")
            
            # 8. Publish to Redis Pub/Sub so UI updates instantly
            redis = ctx.get("redis")
            if redis:
                event = {
                    "type": "prediction_generated",
                    "data": {
                        "type": "water_quality",
                        "id": str(analysis.id),
                        "organization_id": str(org_uuid),
                        "sensor_id": str(sens_uuid),
                        "site_id": str(site_id) if site_id else None,
                        "analysis_date": analysis.analysis_date.isoformat(),
                        "wqi_score": float(analysis.wqi_score),
                        "wqi_class": analysis.wqi_class,
                        "is_pollution_event": analysis.is_pollution_event,
                        "dissolved_oxygen": float(analysis.dissolved_oxygen) if analysis.dissolved_oxygen else None,
                        "ph": float(analysis.ph) if analysis.ph else None,
                        "turbidity": float(analysis.turbidity) if analysis.turbidity else None,
                        "temperature": float(analysis.temperature) if analysis.temperature else None
                    }
                }
                await redis.publish(
                    f"org:{str(org_uuid)}:alerts",
                    json.dumps(event)
                )
        except Exception as e:
            await session.rollback()
            print(f"Water quality analysis job failed: {e}")


async def run_report_generation_job(ctx, report_id: str, organization_id: str):
    print(f"Starting background job to generate report: {report_id} for organization: {organization_id}")
    
    from app.modules.charts.repository import ReportRepository
    from app.modules.charts.service import ReportService
    
    org_uuid = uuid.UUID(organization_id)
    report_uuid = uuid.UUID(report_id)
    
    async with SessionLocal() as session:
        repo = ReportRepository(session)
        service = ReportService(repo)
        
        report = await repo.get_report_by_id(org_uuid, report_uuid)
        if not report:
            print(f"Report {report_id} not found!")
            return
            
        report.status = "processing"
        await repo.commit()
        
        try:
            # 1. Generate the physical file (invokes Rscript with mock fallback)
            file_path = await service.generate_report_file(report)
            
            # 2. If it's HTML, sanitize it to prevent XSS
            if report.formato_salida == "html_interactivo":
                with open(file_path, "r", encoding="utf-8") as f:
                    html_content = f.read()
                sanitized_html = service.sanitize_html_content(html_content)
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(sanitized_html)
            
            # 3. Update report model attributes
            report.archivo_url = file_path
            
            import time
            expires_at = int(time.time()) + 3600  # 1 hour
            report.expira_en = datetime.fromtimestamp(expires_at, timezone.utc)
            
            # Generate the hmac signature
            import hmac
            import hashlib
            message = f"{report.id}:{expires_at}"
            signature = hmac.new(
                settings.jwt_secret_key.encode(),
                message.encode(),
                hashlib.sha256,
            ).hexdigest()
            report.firma_hmac = signature
            
            report.status = "completed"
            await repo.commit()
            print(f"Report {report_id} generated successfully!")
            
        except Exception as e:
            await session.rollback()
            report.status = "failed"
            report.error_message = str(e)[:1000]
            await repo.commit()
            print(f"Report generation job failed: {e}")


from arq.cron import cron
from app.core.tasks.cleanup_sessions import cleanup_expired_sessions

class WorkerSettings:
    functions = [
        process_file_background,
        evaluate_alert_rules,
        run_anomaly_detection_job,
        run_forecasting_job,
        run_coral_bleaching_job,
        run_water_quality_job,
        run_report_generation_job,
        cleanup_expired_sessions,
    ]
    cron_jobs = [
        cron(evaluate_alert_rules, minute=set(range(0, 60, 5))),  # Every 5 minutes
        cron(cleanup_expired_sessions, minute={0}),  # Every hour at :00
    ]
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    on_startup = startup
    on_shutdown = shutdown



