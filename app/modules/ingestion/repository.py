from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Indicator, Methodology, Unit
from app.modules.ingestion.models import Dataset, IngestionJob, MarineSite, Observation, Sensor, MarineZone, CampanaMonitoreo, TransectoObservacion
from app.modules.organizations.models import Organization
from app.modules.users.models import User


class IngestionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_organization(self, organization_id: UUID) -> Organization | None:
        return await self.session.get(Organization, organization_id)

    async def get_user(self, organization_id: UUID, user_id: UUID) -> User | None:
        query = select(User).where(User.organization_id == organization_id, User.id == user_id)
        return await self.session.scalar(query)

    async def create_site(self, site: MarineSite) -> MarineSite:
        self.session.add(site)
        await self.session.flush()
        await self.session.refresh(site)
        return site

    async def list_sites(self, organization_id: UUID | None = None, skip: int = 0, limit: int = 100) -> list[MarineSite]:
        query = select(MarineSite).order_by(MarineSite.name.asc()).offset(skip).limit(limit)
        if organization_id:
            query = query.where(MarineSite.organization_id == organization_id)
        result = await self.session.scalars(query)
        return list(result)

    async def list_sensors(self, organization_id: UUID | None = None, skip: int = 0, limit: int = 100) -> list[Sensor]:
        query = select(Sensor).offset(skip).limit(limit)
        if organization_id:
            query = query.where(Sensor.organization_id == organization_id)
        result = await self.session.scalars(query)
        return list(result)

    async def create_sensor(self, sensor: Sensor) -> Sensor:
        self.session.add(sensor)
        await self.session.flush()
        await self.session.refresh(sensor)
        return sensor

    async def create_dataset(self, dataset: Dataset) -> Dataset:
        self.session.add(dataset)
        await self.session.flush()
        await self.session.refresh(dataset)
        return dataset

    async def get_dataset(self, organization_id: UUID, dataset_id: UUID) -> Dataset | None:
        query = select(Dataset).where(Dataset.organization_id == organization_id, Dataset.id == dataset_id)
        return await self.session.scalar(query)

    async def create_ingestion_job(self, job: IngestionJob) -> IngestionJob:
        self.session.add(job)
        await self.session.flush()
        await self.session.refresh(job)
        return job

    async def get_job(self, organization_id: UUID, job_id: UUID) -> IngestionJob | None:
        query = select(IngestionJob).where(IngestionJob.organization_id == organization_id, IngestionJob.id == job_id)
        return await self.session.scalar(query)

    async def list_jobs(self, organization_id: UUID, skip: int = 0, limit: int = 50) -> list[IngestionJob]:
        query = select(IngestionJob).where(IngestionJob.organization_id == organization_id).order_by(IngestionJob.started_at.desc()).offset(skip).limit(limit)
        result = await self.session.scalars(query)
        return list(result)

    async def count_jobs(self, organization_id: UUID) -> int:
        from sqlalchemy import func
        query = select(func.count()).select_from(IngestionJob).where(IngestionJob.organization_id == organization_id)
        result = await self.session.execute(query)
        return int(result.scalar_one())


    async def get_methodologies_by_codes(
        self, organization_id: UUID, codes: Iterable[str]
    ) -> dict[str, Methodology]:
        code_list = [code for code in codes if code]
        if not code_list:
            return {}
        query = select(Methodology).where(
            Methodology.organization_id == organization_id,
            Methodology.code.in_(code_list),
        )
        result = await self.session.scalars(query)
        return {methodology.code: methodology for methodology in result}

    async def get_indicators_by_codes(self, organization_id: UUID, codes: Iterable[str]) -> dict[str, Indicator]:
        code_list = [code for code in codes if code]
        if not code_list:
            return {}
        query = select(Indicator).where(
            Indicator.organization_id == organization_id,
            Indicator.code.in_(code_list),
            Indicator.is_active.is_(True),
        )
        result = await self.session.scalars(query)
        return {indicator.code: indicator for indicator in result}

    async def get_units_by_codes(self, organization_id: UUID, codes: Iterable[str]) -> dict[str, Unit]:
        code_list = [code for code in codes if code]
        if not code_list:
            return {}
        query = select(Unit).where(Unit.organization_id == organization_id, Unit.code.in_(code_list))
        result = await self.session.scalars(query)
        return {unit.code: unit for unit in result}

    async def get_sensors_by_ids(self, organization_id: UUID, sensor_ids: Iterable[UUID]) -> dict[UUID, Sensor]:
        identifier_list = list(sensor_ids)
        if not identifier_list:
            return {}
        query = select(Sensor).where(Sensor.organization_id == organization_id, Sensor.id.in_(identifier_list))
        result = await self.session.scalars(query)
        return {sensor.id: sensor for sensor in result}

    async def get_sensors_by_serials(self, organization_id: UUID, serial_numbers: Iterable[str]) -> dict[str, Sensor]:
        serial_list = [serial for serial in serial_numbers if serial]
        if not serial_list:
            return {}
        query = select(Sensor).where(
            Sensor.organization_id == organization_id,
            Sensor.serial_number.in_(serial_list),
        )
        result = await self.session.scalars(query)
        return {sensor.serial_number: sensor for sensor in result if sensor.serial_number}

    async def bulk_create_observations(self, observations: list[Observation]) -> None:
        self.session.add_all(observations)
        await self.session.flush()

    async def refresh_observation_aggregates(self, start_at: datetime, end_at: datetime) -> None:
        hourly_start = start_at.replace(minute=0, second=0, microsecond=0)
        hourly_end = end_at.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        daily_start = start_at.replace(hour=0, minute=0, second=0, microsecond=0)
        daily_end = end_at.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)

        await self.session.execute(
            text(
                """
                CALL refresh_continuous_aggregate(
                    'observation_hourly_aggregates',
                    :window_start,
                    :window_end
                )
                """
            ),
            {"window_start": hourly_start, "window_end": hourly_end},
        )
        await self.session.execute(
            text(
                """
                CALL refresh_continuous_aggregate(
                    'observation_daily_aggregates',
                    :window_start,
                    :window_end
                )
                """
            ),
            {"window_start": daily_start, "window_end": daily_end},
        )

    async def commit(self) -> None:
        await self.session.commit()

    async def rollback(self) -> None:
        await self.session.rollback()

    # CRUD for MarineZone
    async def create_zone(self, zone: MarineZone) -> MarineZone:
        self.session.add(zone)
        await self.session.flush()
        await self.session.refresh(zone)
        return zone

    async def get_zone(self, organization_id: UUID, zone_id: UUID) -> MarineZone | None:
        query = select(MarineZone).where(MarineZone.organization_id == organization_id, MarineZone.id == zone_id)
        return await self.session.scalar(query)

    async def get_zone_by_code(self, organization_id: UUID, code: str) -> MarineZone | None:
        query = select(MarineZone).where(MarineZone.organization_id == organization_id, MarineZone.code == code)
        return await self.session.scalar(query)

    async def list_zones(self, organization_id: UUID, skip: int = 0, limit: int = 100) -> list[MarineZone]:
        query = select(MarineZone).where(MarineZone.organization_id == organization_id).offset(skip).limit(limit)
        result = await self.session.scalars(query)
        return list(result)

    async def delete_zone(self, organization_id: UUID, zone_id: UUID) -> bool:
        zone = await self.get_zone(organization_id, zone_id)
        if zone:
            await self.session.delete(zone)
            await self.session.flush()
            return True
        return False

    async def update_zone(self, organization_id: UUID, zone_id: UUID, name: str | None = None, coordinates: list[list[list[float]]] | None = None, attributes: dict | None = None) -> MarineZone | None:
        zone = await self.get_zone(organization_id, zone_id)
        if zone:
            if name is not None:
                zone.name = name
            if attributes is not None:
                zone.attributes = attributes
            if coordinates is not None:
                from shapely.geometry import Polygon
                from geoalchemy2.shape import from_shape
                poly = Polygon(coordinates[0])
                zone.geom = from_shape(poly, srid=4326)
            await self.session.flush()
            return zone
        return None

    # CRUD for MarineSite
    async def delete_site(self, organization_id: UUID, site_id: UUID) -> bool:
        query = select(MarineSite).where(MarineSite.organization_id == organization_id, MarineSite.id == site_id)
        site = await self.session.scalar(query)
        if site:
            await self.session.delete(site)
            await self.session.flush()
            return True
        return False

    async def get_site(self, organization_id: UUID, site_id: UUID) -> MarineSite | None:
        query = select(MarineSite).where(MarineSite.organization_id == organization_id, MarineSite.id == site_id)
        return await self.session.scalar(query)

    async def update_site(self, organization_id: UUID, site_id: UUID, name: str | None = None, region: str | None = None, latitude: float | None = None, longitude: float | None = None) -> MarineSite | None:
        site = await self.get_site(organization_id, site_id)
        if site:
            if name is not None:
                site.name = name
            if region is not None:
                site.region = region
            if latitude is not None:
                site.latitude = Decimal(str(latitude))
            if longitude is not None:
                site.longitude = Decimal(str(longitude))
            if latitude is not None or longitude is not None:
                from shapely.geometry import Point
                from geoalchemy2.shape import from_shape
                lat = latitude if latitude is not None else float(site.latitude)
                lng = longitude if longitude is not None else float(site.longitude)
                pt = Point(lng, lat)
                site.geom = from_shape(pt, srid=4326)
            await self.session.flush()
            return site
        return None

    # Spatial queries
    async def find_sites_nearby(self, organization_id: UUID, longitude: float, latitude: float, max_distance_meters: float, skip: int = 0, limit: int = 100) -> list[MarineSite]:
        from geoalchemy2.functions import ST_Point
        from sqlalchemy import func
        from geoalchemy2 import Geography
        
        ref_geom = ST_Point(longitude, latitude, 4326)
        query = (
            select(MarineSite)
            .where(MarineSite.organization_id == organization_id)
            .where(
                func.ST_DWithin(
                    func.cast(MarineSite.geom, Geography),
                    func.cast(ref_geom, Geography),
                    max_distance_meters
                )
            )
            .order_by(
                func.ST_Distance(
                    func.cast(MarineSite.geom, Geography),
                    func.cast(ref_geom, Geography)
                ).asc()
            )
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.scalars(query)
        return list(result)

    async def find_zones_containing_point(self, organization_id: UUID, longitude: float, latitude: float) -> list[MarineZone]:
        from geoalchemy2.functions import ST_Point
        from sqlalchemy import func
        ref_geom = ST_Point(longitude, latitude, 4326)
        query = (
            select(MarineZone)
            .where(MarineZone.organization_id == organization_id)
            .where(func.ST_Contains(MarineZone.geom, ref_geom))
        )
        result = await self.session.scalars(query)
        return list(result)

    # CampanaMonitoreo CRUD
    async def create_campana(self, campana: CampanaMonitoreo) -> CampanaMonitoreo:
        self.session.add(campana)
        await self.session.flush()
        await self.session.refresh(campana)
        return campana

    async def get_campana(self, organization_id: UUID, campana_id: UUID) -> CampanaMonitoreo | None:
        query = select(CampanaMonitoreo).where(
            CampanaMonitoreo.organization_id == organization_id,
            CampanaMonitoreo.id == campana_id
        )
        return await self.session.scalar(query)

    async def get_campana_by_code(self, organization_id: UUID, code: str) -> CampanaMonitoreo | None:
        query = select(CampanaMonitoreo).where(
            CampanaMonitoreo.organization_id == organization_id,
            CampanaMonitoreo.code == code
        )
        return await self.session.scalar(query)

    async def list_campanas(self, organization_id: UUID, skip: int = 0, limit: int = 100) -> list[CampanaMonitoreo]:
        query = select(CampanaMonitoreo).where(
            CampanaMonitoreo.organization_id == organization_id
        ).order_by(CampanaMonitoreo.fecha_inicio.desc()).offset(skip).limit(limit)
        result = await self.session.scalars(query)
        return list(result)

    async def update_campana(
        self,
        organization_id: UUID,
        campana_id: UUID,
        name: str | None = None,
        descripcion: str | None = None,
        buzo_lider: str | None = None,
        condiciones_visibilidad: str | None = None,
        fecha_inicio: datetime | None = None,
        fecha_fin: datetime | None = None,
        status: str | None = None
    ) -> CampanaMonitoreo | None:
        campana = await self.get_campana(organization_id, campana_id)
        if not campana:
            return None
        if name is not None:
            campana.name = name
        if descripcion is not None:
            campana.descripcion = descripcion
        if buzo_lider is not None:
            campana.buzo_lider = buzo_lider
        if condiciones_visibilidad is not None:
            campana.condiciones_visibilidad = condiciones_visibilidad
        if fecha_inicio is not None:
            campana.fecha_inicio = fecha_inicio
        if fecha_fin is not None:
            campana.fecha_fin = fecha_fin
        if status is not None:
            campana.status = status
        campana.updated_at = datetime.utcnow()
        await self.session.flush()
        return campana

    async def delete_campana(self, organization_id: UUID, campana_id: UUID) -> bool:
        campana = await self.get_campana(organization_id, campana_id)
        if not campana:
            return False
        await self.session.delete(campana)
        await self.session.flush()
        return True

    # TransectoObservacion CRUD
    async def create_transecto(self, transecto: TransectoObservacion) -> TransectoObservacion:
        self.session.add(transecto)
        await self.session.flush()
        await self.session.refresh(transecto)
        return transecto

    async def list_transectos_by_campana(
        self, organization_id: UUID, campana_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[TransectoObservacion]:
        query = select(TransectoObservacion).where(
            TransectoObservacion.organization_id == organization_id,
            TransectoObservacion.campana_id == campana_id
        ).order_by(TransectoObservacion.fecha_medicion.asc()).offset(skip).limit(limit)
        result = await self.session.scalars(query)
        return list(result)
