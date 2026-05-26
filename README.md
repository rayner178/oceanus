# Marine Monitoring Platform Backend

Backend scaffold and production-ready architecture for a multi-tenant environmental monitoring platform for marine conservation NGOs.

The project is built as a modular monolith with FastAPI, PostgreSQL, and TimescaleDB. It is designed to support multiple organizations, heterogeneous environmental data, strict tenant isolation, and asynchronous heavy data ingestion.

## Current Status

**Architectural Foundation Complete.** The system has successfully implemented its core scaffolding:
- Multi-tenant domain structure with `organizations` as the tenant root, strictly isolated via composite foreign keys and JWT validation.
- Module boundaries for `auth`, `users`, `catalog`, `ingestion`, `analytics`, and `organizations`.
- PostgreSQL + TimescaleDB schema active for time-series observations.
- Robust Authentication flow leveraging passlib (bcrypt) and isolated JWT claims.
- Asynchronous heavy ingestion pipeline utilizing Redis and ARQ (Async Redis Queue) to parse Gigabytes of data without blocking the API.

## Tech Stack

- `FastAPI`
- `SQLAlchemy` + async sessions
- `PostgreSQL`
- `TimescaleDB`
- `Redis` + `ARQ` (Background Workers)
- `Alembic`
- `Docker Compose`

## Architecture Overview

- **Architecture style:** modular monolith, microservices-ready.
- **Layering inside each module:** `api -> service -> repository -> models/schemas`.
- **Tenant model:** strict `organization_id` scoping at the database level.
- **Time-series storage:** `observations` hypertable in TimescaleDB.
- **Background Processing:** ARQ Workers handle CPU-intensive tasks like CSV/Excel parsing.

More detail lives in [docs/ARCHITECTURE_AND_RUNBOOK.md](docs/ARCHITECTURE_AND_RUNBOOK.md).

## Project Structure

```text
.
|-- app/
|   |-- api/
|   |-- core/
|   |-- db/
|   |-- main.py           # FastAPI entrypoint
|   |-- worker.py         # ARQ Background Worker entrypoint
|   `-- modules/
|       |-- analytics/
|       |-- auth/
|       |-- catalog/
|       |-- ingestion/
|       |-- organizations/
|       `-- users/
|-- docs/
|   |-- ARCHITECTURE_AND_RUNBOOK.md
|   |-- API_EXAMPLES.md
|   `-- migration_strategy.md
|-- migrations/
|-- scripts/
|-- docker-compose.yml
|-- Dockerfile
`-- pyproject.toml
```

## Core Modules

### `organizations`
- tenant root for each NGO
- organization identity, settings, and tenant boundary

### `auth`
- strict login, refresh, and request tenant context
- authentication-aware tenant scoping embedded in JWTs

### `users`
- tenant-scoped users, roles, and assignments

### `catalog`
- methodologies, indicators, units
- shared scientific vocabulary per organization

### `ingestion`
- datasets and ingestion jobs
- sites, stations, and sensors
- manual data submission
- async CSV / Excel upload pipeline (Redis + Worker)

### `analytics`
- aggregations, alert rules, alert events

## Local Development

### 1. Environment configuration
Copy the example environment file:
```bash
cp .env.example .env
```

### 2. Start the stack (API, DB, Redis, Worker)
```bash
docker compose up -d --build
```
API base URL: `http://localhost:8000/api/v1`

### 3. Run migrations manually
```bash
docker compose run --rm migrate alembic upgrade head
```

## Platform Roadmap (What Is Still Missing)

The structural architecture is complete. The following checklist outlines the necessary steps to evolve this backend into a fully-fledged SaaS product.

### 🛠️ Phase 1: Unmock Core CRUD Modules
Currently, some secondary modules return placeholder data. They must be wired to their respective DB repositories:
- [ ] **Organizations Module:** Connect real CRUD for creating and managing NGOs.
- [ ] **Users Module:** Connect real CRUD for user creation, roles, and invitations.
- [ ] **Catalog Module:** Implement real endpoints for registering `Sensors`, `Indicators`, and `MarineSites`.
- [ ] **Email Service:** Integrate an SMTP client (e.g., AWS SES, Sendgrid) for invites and password resets.

### 📊 Phase 2: Analytics & Alerting Engine
- [ ] **Continuous Aggregates:** Write SQL in TimescaleDB to auto-calculate daily/monthly averages.
- [ ] **Analytics Module:** Unmock `get_metric_series` to read from materialized views for dashboard charts.
- [ ] **Alert Engine:** Implement a cron job in ARQ to evaluate alert rules against incoming time-series data.
- [ ] **Data Export:** Create an endpoint allowing scientists to download their filtered datasets as a `.zip`/`.csv`.

### 💻 Phase 3: Frontend Application
- [ ] **Client Framework:** Initialize a frontend repository (Next.js / Vue).
- [ ] **SuperAdmin Panel:** For platform owners to manage billing and tenant ONGs.
- [ ] **NGO Dashboard:** Interactive time-series charts (Recharts / ECharts).
- [ ] **Ingestion UI:** Drag & drop interface for dataset uploads with real-time polling of ARQ Job progress.

### 🚀 Phase 4: DevOps & Production
- [ ] **CI/CD Pipelines:** GitHub Actions for automated `pytest` and Docker image builds.
- [ ] **Infrastructure as Code (IaC):** Terraform scripts for AWS ECS, RDS (TimescaleDB), and ElastiCache (Redis).
- [ ] **Data Retention Policies:** Apply TimescaleDB rules to archive data older than 10 years.
- [ ] **Observability:** Install Sentry (error tracking) and Prometheus/Grafana (Worker memory monitoring).
