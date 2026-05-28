import asyncio
import uuid
import math
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from passlib.context import CryptContext
from sqlalchemy import insert, select, text

from app.db.session import SessionLocal
from app.modules.organizations.models import Organization
from app.modules.users.models import User, Role, user_roles
from app.modules.ingestion.models import MarineSite, MonitoringStation, Sensor, Dataset, Observation, IngestionJob
from app.modules.catalog.models import Methodology, Unit, Indicator, EspecieObservada, Protocolo
from app.modules.charts.models import Ecosistema
from app.modules.analytics.models import AlertRule, AlertEvent

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def seed():
    async with SessionLocal() as db:
        now = datetime.now(timezone.utc)
        
        # Check if the organization already exists to make the script idempotent
        existing_org = await db.execute(
            select(Organization).where(Organization.slug == "fundemar")
        )
        if existing_org.scalars().first():
            print("═══════════════════════════════════════")
            print("DATABASE ALREADY SEEDED (IDEMPOTENT)")
            print("═══════════════════════════════════════")
            return
            
        # 1. Crear Organizaciones (Tenants de MONITOREA)
        orgs_data = [
            {"name": "FUNDEMAR", "slug": "fundemar"},
            {"name": "TNC - The Nature Conservancy", "slug": "tnc"},
            {"name": "Ministerio de Medio Ambiente RD", "slug": "medio-ambiente"},
            {"name": "ANAMAR", "slug": "anamar"},
            {"name": "CIBIMA-IBC", "slug": "cibima"},
            {"name": "Fundación Punta Cana", "slug": "punta-cana"}
        ]
        
        orgs_dict = {}
        for od in orgs_data:
            o_id = uuid.uuid4()
            org = Organization(
                id=o_id,
                name=od["name"],
                slug=od["slug"],
                timezone="America/Santo_Domingo",
                status="active",
                created_at=now,
                updated_at=now
            )
            db.add(org)
            orgs_dict[od["slug"]] = o_id
            
        await db.flush()
        
        # Guardamos la organización principal
        org_id = orgs_dict["fundemar"]
        org = await db.get(Organization, org_id)
        
        # 2. Crear Roles para cada organización
        roles_dict = {}
        for slug, o_uuid in orgs_dict.items():
            roles_dict[slug] = {}
            for role_name in ["admin", "scientist"]:
                role_id = uuid.uuid4()
                role = Role(
                    id=role_id,
                    organization_id=o_uuid,
                    name=role_name,
                    description=f"{role_name.capitalize()} role for {slug}",
                    created_at=now
                )
                db.add(role)
                roles_dict[slug][role_name] = role_id
            
        await db.flush()
        
        # 3. Crear Usuarios de MONITOREA
        users_info = [
            {"email": "admin@fundemar.org", "pass": "Admin2024!", "name": "Admin FUNDEMAR", "org": "fundemar", "role": "admin"},
            {"email": "cientifico@fundemar.org", "pass": "Scientist2024!", "name": "Científico FUNDEMAR", "org": "fundemar", "role": "scientist"},
            {"email": "tnc@cooperacion.org", "pass": "Partner2024!", "name": "Socio TNC", "org": "tnc", "role": "scientist"}
        ]
        
        for ui in users_info:
            user_id = uuid.uuid4()
            password_hash = pwd_context.hash(ui["pass"])
            u_org_id = orgs_dict[ui["org"]]
            user = User(
                id=user_id,
                organization_id=u_org_id,
                email=ui["email"],
                password_hash=password_hash,
                is_active=True,
                created_at=now,
                updated_at=now
            )
            user.full_name = ui["name"]
            db.add(user)
            await db.flush()
            
            # Vincular al rol en su organización correspondiente
            stmt = insert(user_roles).values(
                organization_id=u_org_id,
                user_id=user_id,
                role_id=roles_dict[ui["org"]][ui["role"]]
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

        # Sembrar Indicadores MONITOREA para cada organización (tenant)
        for slug, o_uuid in orgs_dict.items():
            # Cobertura Coral
            ind_cov = Indicator(
                id=uuid.uuid4(),
                organization_id=o_uuid,
                methodology_id=None,
                default_unit_id=None,
                code="cobertura_coral",
                name="Cobertura de Coral Vivo",
                domain="ecologia_arrecifal",
                value_type="numeric",
                ecosistema=Ecosistema.CORAL,
                protocolo=Protocolo.AGRRA,
                umbral_normal="> 10.0",
                umbral_advertencia="5.0 - 10.0",
                umbral_critico="< 5.0",
                descripcion_metodologica="Porcentaje de cobertura de coral vivo medido mediante transectos de línea en el arrecife.",
                referencia_bibliografica="AGRRA Methodology V5.5",
                created_at=now,
                updated_at=now
            )
            db.add(ind_cov)

            # Densidad Reclutas
            ind_rec = Indicator(
                id=uuid.uuid4(),
                organization_id=o_uuid,
                methodology_id=None,
                default_unit_id=None,
                code="densidad_reclutas",
                name="Densidad de Reclutas de Coral",
                domain="ecologia_arrecifal",
                value_type="numeric",
                ecosistema=Ecosistema.CORAL,
                protocolo=Protocolo.AGRRA,
                umbral_normal="> 2.0",
                umbral_advertencia="1.0 - 2.0",
                umbral_critico="< 1.0",
                descripcion_metodologica="Número de reclutas de coral (colonias < 4cm) por metro cuadrado.",
                referencia_bibliografica="AGRRA Protocols",
                created_at=now,
                updated_at=now
            )
            db.add(ind_rec)

            # Biomasa Peces Herbívoros
            ind_bio = Indicator(
                id=uuid.uuid4(),
                organization_id=o_uuid,
                methodology_id=None,
                default_unit_id=None,
                code="biomasa_herbivoros",
                name="Biomasa de Peces Herbívoros",
                domain="ictiofauna",
                value_type="numeric",
                ecosistema=Ecosistema.CORAL,
                protocolo=Protocolo.AGRRA,
                umbral_normal="> 1000",
                umbral_advertencia="500 - 1000",
                umbral_critico="< 500",
                descripcion_metodologica="Biomasa estimada de peces herbívoros (principalmente Scaridae y Acanthuridae) en gramos por 100 m2.",
                referencia_bibliografica="GCRMN Caribbean Reef Health Index",
                created_at=now,
                updated_at=now
            )
            db.add(ind_bio)

            # Sembrar especies endémicas / críticas del Caribe por tenant
            especies_data = [
                {
                    "nombre_cientifico": "Acropora palmata",
                    "nombre_comun": "Coral cuerno de alce",
                    "ecosistema": Ecosistema.CORAL,
                    "categoria_uicn": "CR",
                    "endemica_caribe": True,
                },
                {
                    "nombre_cientifico": "Acropora cervicornis",
                    "nombre_comun": "Coral cuerno de ciervo",
                    "ecosistema": Ecosistema.CORAL,
                    "categoria_uicn": "CR",
                    "endemica_caribe": True,
                },
                {
                    "nombre_cientifico": "Thalassia testudinum",
                    "nombre_comun": "Hierba de tortuga",
                    "ecosistema": Ecosistema.PASTO,
                    "categoria_uicn": "LC",
                    "endemica_caribe": False,
                },
                {
                    "nombre_cientifico": "Rhizophora mangle",
                    "nombre_comun": "Mangle rojo",
                    "ecosistema": Ecosistema.MANGLAR,
                    "categoria_uicn": "LC",
                    "endemica_caribe": False,
                },
            ]

            for esp in especies_data:
                especie = EspecieObservada(
                    id=uuid.uuid4(),
                    organization_id=o_uuid,
                    nombre_cientifico=esp["nombre_cientifico"],
                    nombre_comun=esp["nombre_comun"],
                    ecosistema=esp["ecosistema"],
                    categoria_uicn=esp["categoria_uicn"],
                    endemica_caribe=esp["endemica_caribe"],
                    created_at=now,
                    updated_at=now
                )
                db.add(especie)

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

        # Refresh the continuous aggregates in TimescaleDB to ensure they are visible immediately
        print("Refrescando agregados continuos en TimescaleDB...")
        from app.db.session import engine
        async with engine.connect() as conn:
            conn = await conn.execution_options(isolation_level="AUTOCOMMIT")
            await conn.execute(text("CALL refresh_continuous_aggregate('observation_daily_aggregates', NULL, NULL)"))
            await conn.execute(text("CALL refresh_continuous_aggregate('observation_hourly_aggregates', NULL, NULL)"))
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
