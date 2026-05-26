# Backend Architecture

## Updated Structure

```text
.
|-- app/
|   |-- api/
|   |   `-- router.py
|   |-- core/
|   |   |-- config.py
|   |   `-- security.py
|   |-- db/
|   |   |-- base.py
|   |   |-- models.py
|   |   `-- session.py
|   |-- main.py
|   `-- modules/
|       |-- analytics/
|       |-- auth/
|       |-- catalog/
|       |-- ingestion/
|       |-- organizations/
|       `-- users/
|-- docs/
|   `-- architecture.md
|-- migrations/
|   |-- env.py
|   `-- versions/
|       `-- 20260425_0001_initial_schema.py
|-- .env.example
|-- alembic.ini
|-- docker-compose.yml
|-- Dockerfile
`-- pyproject.toml
```

## Updated Module Boundaries

`organizations`
- Tenant root for NGOs.
- Owns organization identity, tenant settings, and acts as the anchor for `organization_id` across the platform.

`auth`
- Login, token refresh, and active tenant session context.
- Tokens become organization-aware so every request can be scoped safely.

`users`
- Tenant-scoped users, roles, and assignments.
- User identities stay in the same module, but authorization is now resolved inside an organization boundary.

`catalog`
- Shared reference data per NGO.
- Owns `methodologies`, `indicators`, and `units`.
- Gives ingestion and analytics a normalized vocabulary for heterogeneous environmental data.

`ingestion`
- Sites, stations, sensors, ingestion jobs, and raw observations.
- Now writes indicator-driven observations instead of a fixed metric-name/value pair.

`analytics`
- Indicator aggregations, alert rules, and alert events.
- Built to consume normalized observations and produce tenant-scoped derived views.

## Multi-Tenant Design

- `organization_id` is the tenant partition key across business tables.
- Repositories are the right enforcement point for tenant filters, while services orchestrate tenant-aware rules.
- Auth payloads now carry organization context so the platform can support many NGOs with isolated data domains.
- The structure remains a modular monolith: modules are still internal packages, but each one can later move behind a service boundary with a clear ownership model.

## Database Schema

`organizations`
- `organizations`: NGO tenant record with slug, status, locale, and settings.

`users`
- `users`: tenant-scoped users.
- `roles`: tenant-scoped role catalog.
- `user_roles`: tenant-scoped user-role assignments.

`auth`
- `refresh_tokens`: refresh tokens scoped to both user and organization.

`catalog`
- `methodologies`: scientific or operational collection protocols per organization.
- `units`: organization-scoped unit registry so different NGOs can define preferred vocabularies.
- `indicators`: canonical measurement definitions, including `value_type`, optional default unit, optional methodology, and validation metadata.

`ingestion`
- `marine_sites`: tenant-owned conservation sites or regions.
- `monitoring_stations`: deployment points within sites.
- `sensors`: physical or virtual devices attached to stations.
- `ingestion_jobs`: auditable import runs per organization.
- `observations`: Timescale hypertable storing indicator-based observations.

`analytics`
- `indicator_aggregations`: precomputed numeric rollups for dashboards and reporting.
- `alert_rules`: indicator threshold rules, scoped by organization and optionally narrowed to site, station, or sensor.
- `alert_events`: alert instances triggered by incoming or recomputed data.

## Heterogeneous Environmental Data Model

The previous `metric_name` plus `metric_value` shape was too rigid for a platform that may ingest chemistry, biodiversity, weather, reef health, or field-survey observations from different NGOs.

The updated `observations` table now uses:

- `indicator_id`: what was measured.
- `methodology_id`: how it was measured.
- `unit_id`: which unit applies when relevant.
- `value_type`: `numeric`, `text`, `boolean`, or `json`.
- Typed value columns:
  - `numeric_value`
  - `text_value`
  - `boolean_value`
  - `json_value`

This keeps the storage model normalized while still supporting highly variable environmental datasets without forcing everything into a single decimal field.

## REST Surface

`organizations`
- `GET /api/v1/organizations`
- `POST /api/v1/organizations`
- `GET /api/v1/organizations/{organization_id}`

`auth`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `GET /api/v1/auth/me`

`users`
- `GET /api/v1/users`
- `POST /api/v1/users`
- `GET /api/v1/users/{user_id}`
- `PATCH /api/v1/users/{user_id}`

`catalog`
- `GET /api/v1/catalog/methodologies`
- `POST /api/v1/catalog/methodologies`
- `GET /api/v1/catalog/units`
- `POST /api/v1/catalog/units`
- `GET /api/v1/catalog/indicators`
- `POST /api/v1/catalog/indicators`

`ingestion`
- `GET /api/v1/ingestion/sites`
- `POST /api/v1/ingestion/sites`
- `POST /api/v1/ingestion/observations/bulk`
- `GET /api/v1/ingestion/jobs/{job_id}`

`analytics`
- `GET /api/v1/analytics/indicator-series`
- `POST /api/v1/analytics/indicator-series/recompute`
- `POST /api/v1/analytics/alerts/rules`
- `GET /api/v1/analytics/alerts/events`

## Scalability Notes

- Every high-cardinality table is tenant-keyed, which keeps indexing and query planning aligned with real production access patterns.
- TimescaleDB remains focused on time-series storage, while PostgreSQL handles tenant metadata, catalog definitions, and security data.
- `catalog` decouples measurement semantics from ingestion and analytics, which means NGOs can onboard different methodologies and indicators without schema churn.
- The module layout is unchanged in spirit: every module still follows `api -> service -> repository -> models/schemas`, so the monolith stays easy to extend and split later.
