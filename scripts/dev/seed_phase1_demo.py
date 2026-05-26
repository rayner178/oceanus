import asyncio
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.modules.catalog.models import Indicator, Methodology, Unit
from app.modules.ingestion.models import MarineSite, MonitoringStation, Sensor
from app.modules.organizations.models import Organization
from app.modules.users.models import Role, User, user_roles


SUPERADMIN_PASSWORD = "ChangeMe123!"
ORG_ADMIN_PASSWORD = "ChangeMe123!"
DEFAULT_ANALYTICS_INDICATOR_ID = "55555555-5555-5555-5555-555555555555"


@dataclass(frozen=True)
class SeedUser:
    id: uuid.UUID
    email: str
    full_name: str
    password: str
    roles: tuple[str, ...]


@dataclass(frozen=True)
class SeedOrganization:
    id: uuid.UUID
    slug: str
    name: str
    timezone: str
    country_code: str
    users: tuple[SeedUser, ...]


PLATFORM_ORG = SeedOrganization(
    id=uuid.UUID("11111111-1111-1111-1111-111111111111"),
    slug="platform-ops",
    name="Platform Operations",
    timezone="UTC",
    country_code="US",
    users=(
        SeedUser(
            id=uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"),
            email="superadmin@platform.local",
            full_name="Platform Superadmin",
            password=SUPERADMIN_PASSWORD,
            roles=("superadmin",),
        ),
    ),
)

OCEAN_WATCH_ORG = SeedOrganization(
    id=uuid.UUID("22222222-2222-2222-2222-222222222222"),
    slug="ocean-watch",
    name="Ocean Watch NGO",
    timezone="America/Santo_Domingo",
    country_code="DO",
    users=(
        SeedUser(
            id=uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"),
            email="admin@oceanwatch.local",
            full_name="Ocean Watch Admin",
            password=ORG_ADMIN_PASSWORD,
            roles=("admin",),
        ),
        SeedUser(
            id=uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccccccc"),
            email="scientist@oceanwatch.local",
            full_name="Ocean Watch Scientist",
            password=ORG_ADMIN_PASSWORD,
            roles=("scientist",),
        ),
    ),
)

BLUE_REEF_ORG = SeedOrganization(
    id=uuid.UUID("33333333-3333-3333-3333-333333333333"),
    slug="blue-reef",
    name="Blue Reef Foundation",
    timezone="UTC",
    country_code="PR",
    users=(
        SeedUser(
            id=uuid.UUID("dddddddd-dddd-dddd-dddd-dddddddddddd"),
            email="admin@bluereef.local",
            full_name="Blue Reef Admin",
            password=ORG_ADMIN_PASSWORD,
            roles=("admin",),
        ),
    ),
)

SEED_ORGANIZATIONS = (PLATFORM_ORG, OCEAN_WATCH_ORG, BLUE_REEF_ORG)


async def upsert_organization(session, seed_org: SeedOrganization) -> Organization:
    now = datetime.now(timezone.utc)
    org = await session.get(Organization, seed_org.id)
    if org is None:
      org = Organization(
          id=seed_org.id,
          slug=seed_org.slug,
          name=seed_org.name,
          timezone=seed_org.timezone,
          country_code=seed_org.country_code,
          status="active",
          settings={"seeded": True},
          created_at=now,
          updated_at=now,
      )
      session.add(org)
    else:
      org.slug = seed_org.slug
      org.name = seed_org.name
      org.timezone = seed_org.timezone
      org.country_code = seed_org.country_code
      org.status = "active"
      org.settings = {"seeded": True}
      org.updated_at = now
    await session.flush()
    return org


async def upsert_role(session, organization_id: uuid.UUID, role_name: str) -> Role:
    stmt = select(Role).where(Role.organization_id == organization_id, Role.name == role_name)
    role = (await session.execute(stmt)).scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if role is None:
        role = Role(
            id=uuid.uuid5(organization_id, role_name),
            organization_id=organization_id,
            name=role_name,
            description=f"Seeded role: {role_name}",
            created_at=now,
        )
        session.add(role)
        await session.flush()
    return role


async def upsert_user(session, organization_id: uuid.UUID, seed_user: SeedUser) -> User:
    now = datetime.now(timezone.utc)
    user = await session.get(User, seed_user.id)
    password_hash = hash_password(seed_user.password)
    if user is None:
        user = User(
            id=seed_user.id,
            organization_id=organization_id,
            email=seed_user.email,
            full_name=seed_user.full_name,
            password_hash=password_hash,
            is_active=True,
            invite_token=None,
            invite_expires_at=None,
            created_at=now,
            updated_at=now,
        )
        session.add(user)
    else:
        user.organization_id = organization_id
        user.email = seed_user.email
        user.full_name = seed_user.full_name
        user.password_hash = password_hash
        user.is_active = True
        user.updated_at = now
    await session.flush()
    return user


async def ensure_user_role(session, organization_id: uuid.UUID, user_id: uuid.UUID, role_id: uuid.UUID) -> None:
    stmt = (
        select(user_roles)
        .where(
            user_roles.c.organization_id == organization_id,
            user_roles.c.user_id == user_id,
            user_roles.c.role_id == role_id,
        )
    )
    existing = (await session.execute(stmt)).first()
    if existing is None:
        await session.execute(
            insert(user_roles).values(
                organization_id=organization_id,
                user_id=user_id,
                role_id=role_id,
            )
        )


async def seed_catalog_and_ingestion_entities(session) -> None:
    now = datetime.now(timezone.utc)
    organization_id = OCEAN_WATCH_ORG.id

    methodology_id = uuid.UUID("44444444-4444-4444-4444-444444444444")
    unit_id = uuid.UUID("66666666-6666-6666-6666-666666666666")
    indicator_id = uuid.UUID(DEFAULT_ANALYTICS_INDICATOR_ID)
    site_id = uuid.UUID("77777777-7777-7777-7777-777777777777")
    station_id = uuid.UUID("88888888-8888-8888-8888-888888888888")
    sensor_id = uuid.UUID("99999999-9999-9999-9999-999999999999")

    methodology = await session.get(Methodology, methodology_id)
    if methodology is None:
        methodology = Methodology(
            id=methodology_id,
            organization_id=organization_id,
            code="OW-TEMP-METHOD",
            name="Ocean Watch Temperature Method",
            version="1.0",
            description="Seeded methodology for CSV validation.",
            attributes={"seeded": True},
            created_at=now,
            updated_at=now,
        )
        session.add(methodology)

    unit = await session.get(Unit, unit_id)
    if unit is None:
        unit = Unit(
            id=unit_id,
            organization_id=organization_id,
            code="celsius",
            name="Celsius",
            symbol="C",
            dimension="temperature",
            attributes={"seeded": True},
            created_at=now,
            updated_at=now,
        )
        session.add(unit)

    indicator = await session.get(Indicator, indicator_id)
    if indicator is None:
        indicator = Indicator(
            id=indicator_id,
            organization_id=organization_id,
            methodology_id=methodology_id,
            default_unit_id=unit_id,
            code="WATER_TEMP",
            name="Water Temperature",
            domain="physical",
            value_type="numeric",
            description="Seeded indicator for CSV validation.",
            validation_rules={"min": -5, "max": 45},
            attributes={"seeded": True},
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        session.add(indicator)

    site = await session.get(MarineSite, site_id)
    if site is None:
        site = MarineSite(
            id=site_id,
            organization_id=organization_id,
            code="OW-SITE-001",
            name="Ocean Watch Reef Site",
            region="Caribbean",
            latitude=Decimal("18.2200000"),
            longitude=Decimal("-69.9500000"),
            attributes={"seeded": True},
            created_at=now,
        )
        session.add(site)

    station = await session.get(MonitoringStation, station_id)
    if station is None:
        station = MonitoringStation(
            id=station_id,
            organization_id=organization_id,
            site_id=site_id,
            name="Reef Buoy A",
            station_type="buoy",
            latitude=Decimal("18.2200000"),
            longitude=Decimal("-69.9500000"),
            deployed_at=now,
            status="active",
        )
        session.add(station)

    sensor = await session.get(Sensor, sensor_id)
    if sensor is None:
        sensor = Sensor(
            id=sensor_id,
            organization_id=organization_id,
            station_id=station_id,
            sensor_type="thermometer",
            serial_number="OW-TEMP-001",
            status="active",
            installed_at=now,
            configuration={"depth_m": 5, "seeded": True},
        )
        session.add(sensor)

    await session.flush()


async def main() -> None:
    async with SessionLocal() as session:
        for organization in SEED_ORGANIZATIONS:
            await upsert_organization(session, organization)
            for role_name in {"viewer", "admin", "scientist", "analyst", "technician", "superadmin"}:
                if organization is not PLATFORM_ORG and role_name == "superadmin":
                    continue
                role = await upsert_role(session, organization.id, role_name)
                for seed_user in organization.users:
                    user = await upsert_user(session, organization.id, seed_user)
                    if role.name in seed_user.roles:
                        await ensure_user_role(session, organization.id, user.id, role.id)

        await seed_catalog_and_ingestion_entities(session)
        await session.commit()

    print("Phase 1 demo seed completed.")
    print("Superadmin login:")
    print("  organization_slug=platform-ops")
    print("  email=superadmin@platform.local")
    print(f"  password={SUPERADMIN_PASSWORD}")
    print()
    print("Ocean Watch admin login:")
    print("  organization_slug=ocean-watch")
    print("  email=admin@oceanwatch.local")
    print(f"  password={ORG_ADMIN_PASSWORD}")
    print()
    print(f"Default analytics indicator id: {DEFAULT_ANALYTICS_INDICATOR_ID}")
    print("Sample CSV: samples/phase1/ocean_watch_temperature_sample.csv")


if __name__ == "__main__":
    asyncio.run(main())
