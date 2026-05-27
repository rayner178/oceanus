import asyncio
import uuid
import math
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from passlib.context import CryptContext
from sqlalchemy import insert, select

from app.db.session import SessionLocal
from app.modules.organizations.models import Organization
from app.modules.users.models import User, Role, user_roles
from app.modules.ingestion.models import MarineSite, MonitoringStation, Sensor, Dataset, Observation, IngestionJob
from app.modules.catalog.models import Methodology, Unit, Indicator
from app.modules.analytics.models import AlertRule, AlertEvent

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def seed():
    async with SessionLocal() as db:
        now = datetime.now(timezone.utc)
        
        # 1. Crear Organización
        org_id = uuid.uuid4()
        org = Organization(
            id=org_id,
            name="Blue Ocean Conservation",
            slug="blue-ocean-cons",
            timezone="UTC",
            status="active",
            created_at=now,
            updated_at=now
        )
        db.add(org)
        
        # 2. Crear Roles
        roles_dict = {}
        for role_name in ["admin", "scientist"]:
            role_id = uuid.uuid4()
            role = Role(
                id=role_id,
                organization_id=org_id,
                name=role_name,
                description=f"{role_name.capitalize()} role",
                created_at=now
            )
            db.add(role)
            roles_dict[role_name] = role_id
            
        await db.flush()
        
        # 3. Crear Usuarios
        users_info = [
            {"email": "admin@blueocean.org", "pass": "Admin1234!", "name": "Carlos Mendez", "role": "admin"},
            {"email": "scientist@blueocean.org", "pass": "Scientist1234!", "name": "Maria Villalpando", "role": "scientist"}
        ]
        
        for ui in users_info:
            user_id = uuid.uuid4()
            password_hash = pwd_context.hash(ui["pass"])
            user = User(
                id=user_id,
                organization_id=org_id,
                email=ui["email"],
                password_hash=password_hash,
                is_active=True,
                created_at=now,
                updated_at=now
            )
            user.full_name = ui["name"]
            db.add(user)
            await db.flush()
            
            # Link user to role
            stmt = insert(user_roles).values(
                organization_id=org_id,
                user_id=user_id,
                role_id=roles_dict[ui["role"]]
            )
            await db.execute(stmt)

        # 4. Crear Metodología, Unidades e Indicadores
        methodology_id = uuid.uuid4()
        methodology = Methodology(
            id=methodology_id,
            organization_id=org_id,
            code="MET-STD",
            name="Standard Oceanographic Measurement",
            created_at=now,
            updated_at=now
        )
        db.add(methodology)
        
        # Unidades
        unit_temp_id = uuid.uuid4()
        unit_temp = Unit(
            id=unit_temp_id,
            organization_id=org_id,
            code="CELSIUS",
            name="Celsius",
            symbol="°C",
            dimension="temperature",
            created_at=now,
            updated_at=now
        )
        db.add(unit_temp)
        
        unit_sal_id = uuid.uuid4()
        unit_sal = Unit(
            id=unit_sal_id,
            organization_id=org_id,
            code="PSU",
            name="Practical Salinity Unit",
            symbol="PSU",
            dimension="salinity",
            created_at=now,
            updated_at=now
        )
        db.add(unit_sal)
        
        await db.flush()
        
        # Indicadores
        ind_temp_id = uuid.uuid4()
        ind_temp = Indicator(
            id=ind_temp_id,
            organization_id=org_id,
            methodology_id=methodology_id,
            default_unit_id=unit_temp_id,
            code="temperatura",
            name="Temperatura del Agua",
            domain="oceanografia",
            value_type="numeric",
            created_at=now,
            updated_at=now
        )
        db.add(ind_temp)
        
        ind_sal_id = uuid.uuid4()
        ind_sal = Indicator(
            id=ind_sal_id,
            organization_id=org_id,
            methodology_id=methodology_id,
            default_unit_id=unit_sal_id,
            code="salinidad",
            name="Salinidad del Agua",
            domain="oceanografia",
            value_type="numeric",
            created_at=now,
            updated_at=now
        )
        db.add(ind_sal)
        
        await db.flush()

        # 5. Crear Datasets (3)
        datasets_dict = {}
        datasets_info = [
            {"code": "DS-01", "name": "Monitoreo Mayo-Junio 2024", "status": "completed"},
            {"code": "DS-02", "name": "Campaña Arrecifes Q1 2024", "status": "completed"},
            {"code": "DS-03", "name": "Datos Julio 2024", "status": "processing"}
        ]
        for ds in datasets_info:
            ds_id = uuid.uuid4()
            dataset = Dataset(
                id=ds_id,
                organization_id=org_id,
                code=ds["code"],
                name=ds["name"],
                status=ds["status"],
                created_at=now,
                updated_at=now
            )
            db.add(dataset)
            datasets_dict[ds["code"]] = ds_id
            
        await db.flush()

        # 6. Crear Sitios (6), Estaciones (6) y Sensores (12)
        sites_info = [
            {"name": "Arrecife Norte", "code": "S-01", "lat": 18.5, "lon": -69.8, "status": "normal"},
            {"name": "Bahía Esmeralda", "code": "S-02", "lat": 18.3, "lon": -70.1, "status": "normal"},
            {"name": "Zona Crítica Sur", "code": "S-03", "lat": 17.9, "lon": -69.5, "status": "critical"},
            {"name": "Estación Central", "code": "S-04", "lat": 18.1, "lon": -69.9, "status": "warning"},
            {"name": "Punto Profundo", "code": "S-05", "lat": 18.7, "lon": -70.3, "status": "normal"},
            {"name": "Laguna Costera", "code": "S-06", "lat": 17.8, "lon": -70.0, "status": "no_data"}
        ]
        
        sensors_list = []
        
        for idx, si in enumerate(sites_info):
            site_id = uuid.uuid4()
            site = MarineSite(
                id=site_id,
                organization_id=org_id,
                code=si["code"],
                name=si["name"],
                region="Caribbean Sea",
                latitude=Decimal(str(si["lat"])),
                longitude=Decimal(str(si["lon"])),
                created_at=now,
                attributes={"status": si["status"]}
            )
            db.add(site)
            await db.flush()
            
            # Estación de monitoreo
            station_id = uuid.uuid4()
            station = MonitoringStation(
                id=station_id,
                organization_id=org_id,
                site_id=site_id,
                name=f"Estación {si['name']}",
                station_type="buoy",
                latitude=Decimal(str(si["lat"])),
                longitude=Decimal(str(si["lon"])),
                status="active"
            )
            db.add(station)
            await db.flush()
            
            # Sensores (2 por sitio: temp y salinidad)
            for s_type in ["temperatura", "salinidad"]:
                sensor_id = uuid.uuid4()
                sensor = Sensor(
                    id=sensor_id,
                    organization_id=org_id,
                    station_id=station_id,
                    sensor_type=s_type,
                    serial_number=f"SN-{si['code']}-{s_type[:3].upper()}",
                    status="active"
                )
                db.add(sensor)
                sensors_list.append({
                    "sensor_id": sensor_id,
                    "site_id": site_id,
                    "sensor_type": s_type
                })
                
        await db.flush()

        # 7. Crear Observaciones: últimos 90 días, cada 4 horas (6480 registros totales)
        # 90 días * 6 tomas/día = 540 puntos por sensor.
        # 12 sensores * 540 puntos = 6480 observaciones.
        start_time = now - timedelta(days=90)
        observations_created = 0
        
        # Usamos DS-01 para las observaciones
        ds_id = datasets_dict["DS-01"]
        
        for i in range(540):
            obs_time = start_time + timedelta(hours=4 * i)
            
            # Variación sinusoidal de la temperatura (24 a 31.5)
            # Usamos el índice de tiempo para simular la oscilación diaria y estacional
            day_fraction = (obs_time.hour / 24.0) * 2.0 * math.pi
            temp_base = 27.75 + 3.25 * math.sin(day_fraction)
            
            # Variación de salinidad (34.5 a 36.8)
            sal_base = 35.65 + 0.95 * math.cos(day_fraction)
            
            for s in sensors_list:
                val = 0.0
                ind_id = None
                unit_id = None
                
                if s["sensor_type"] == "temperatura":
                    val = temp_base + random.uniform(-0.5, 0.5)
                    ind_id = ind_temp_id
                    unit_id = unit_temp_id
                else:
                    val = sal_base + random.uniform(-0.2, 0.2)
                    ind_id = ind_sal_id
                    unit_id = unit_sal_id
                    
                obs = Observation(
                    organization_id=org_id,
                    dataset_id=ds_id,
                    sensor_id=s["sensor_id"],
                    indicator_id=ind_id,
                    methodology_id=methodology_id,
                    unit_id=unit_id,
                    observed_at=obs_time,
                    value_type="numeric",
                    numeric_value=Decimal(f"{val:.4f}"),
                    ingest_source="seed"
                )
                db.add(obs)
                observations_created += 1
                
                # Evitar saturar la memoria haciendo flush periódico
                if observations_created % 1000 == 0:
                    await db.flush()

        await db.flush()

        # 8. Crear Regla y Alertas (6 activas)
        rule_id = uuid.uuid4()
        rule = AlertRule(
            id=rule_id,
            organization_id=org_id,
            name="Threshold Rule",
            indicator_id=ind_temp_id,
            operator=">",
            threshold=Decimal("30.0"),
            is_enabled=True,
            created_at=now
        )
        db.add(rule)
        await db.flush()
        
        alerts_info = [
            {"msg": "Temperatura crítica Zona Sur", "severity": "critical", "val": 31.8},
            {"msg": "Salinidad anómala Bahía Esmeralda", "severity": "warning", "val": 37.1},
            {"msg": "Sensor offline Laguna Costera", "severity": "warning", "val": 0.0},
            {"msg": "Temperatura en aumento Arrecife Norte", "severity": "info", "val": 29.5},
            {"msg": "Dataset pendiente de revisión", "severity": "info", "val": 0.0},
            {"msg": "Backup programado", "severity": "info", "val": 0.0}
        ]
        
        for idx, ai in enumerate(alerts_info):
            alert = AlertEvent(
                id=uuid.uuid4(),
                organization_id=org_id,
                rule_id=rule_id,
                indicator_id=ind_temp_id,
                triggered_at=now - timedelta(hours=idx),
                observed_value=Decimal(str(ai["val"])),
                severity=ai["severity"],
                status="open",
                context={"message": ai["msg"]}
            )
            db.add(alert)

        await db.commit()
        print("═══════════════════════════════════════")
        print("SEED DATA SUMMARY")
        print("═══════════════════════════════════════")
        print(f"Organización: {org.name} ({org_id})")
        print(f"Sitios creados: {len(sites_info)}")
        print(f"Sensores creados: {len(sensors_list)}")
        print(f"Observaciones creadas: {observations_created}")
        print(f"Alertas activas creadas: {len(alerts_info)}")
        print(f"Datasets creados: {len(datasets_info)}")
        print("═══════════════════════════════════════")

if __name__ == "__main__":
    asyncio.run(seed())
