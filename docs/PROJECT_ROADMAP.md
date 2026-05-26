# Project Roadmap

## Project Path

```text
C:\Users\rayne\Documents\Codex\2026-04-25\you-are-a-senior-software-architect
```

## Project Summary

This project is a SaaS marine monitoring platform for NGOs.

Current stack:

- Backend: FastAPI + PostgreSQL + TimescaleDB + Redis + ARQ
- Frontend: Next.js App Router + TypeScript + TailwindCSS + React Query
- Architecture: modular monolith, multi-tenant, microservices-ready

Core architectural rules:

- `organization_id` always comes from the JWT, never from the request body
- frontend always talks to the backend through Next.js Route Handlers (BFF pattern)
- JWT stays in `httpOnly` cookies, never in `localStorage`
- pagination is required in all listings
- Alembic migrations are always manual because of TimescaleDB

## Main Goal

Deliver a production-ready SaaS platform that allows multiple NGOs to:

- manage organizations and users safely
- ingest marine monitoring data manually and by file upload
- process datasets asynchronously
- query environmental analytics efficiently
- administer tenants from a SuperAdmin surface

## What Is Already Done

### Backend Core

- Multi-tenant structure with `organizations` as tenant root
- `auth`, `users`, `catalog`, `ingestion`, `organizations`, and `analytics` modules
- PostgreSQL integration through SQLAlchemy 2.0 `AsyncSession`
- tenant isolation enforced in the service layer using `organization_id` from the JWT
- `parse_uuid` centralized in `app/core/utils.py`
- invite token persistence in the users module
- manual Alembic migrations for TimescaleDB compatibility

### Analytics

- daily and hourly Continuous Aggregates
- `get_metric_series` with view selection by date range
- ARQ-based alert evaluation flow
- CSV export through `StreamingResponse`

### Frontend

- login through BFF
- JWT stored in `httpOnly` cookie
- middleware for private routes
- analytics dashboard with Recharts
- ingestion UI with drag-and-drop upload and job polling
- SuperAdmin UI scaffold with paginated organizations and users
- BFF routes centralized through `frontend/src/lib/config.ts`

## What Will Be Done

## Phase 1 - Stabilization

### 1. Fix Global Backend Blockers

Files that must be repaired before full runtime validation:

- `app/worker.py`
- `app/modules/analytics/repository.py`

Expected result:

- backend starts cleanly
- worker starts cleanly
- analytics queries compile and run

### 2. Bring Up the Full Stack

Run the project in a real execution environment with:

- FastAPI
- PostgreSQL
- TimescaleDB
- Redis
- ARQ worker
- Next.js frontend

Expected result:

- local environment is reproducible
- services can talk to each other
- frontend BFF can reach FastAPI

## Phase 2 - Validate Ingestion End to End

### 3. Validate CSV Upload Pipeline

We will verify these points one by one:

1. the file is accepted in the frontend
2. the Route Handler forwards the request to FastAPI correctly
3. the ARQ worker takes and processes the job
4. the progress bar reflects real `records_persisted / records_received`
5. the job reaches `completed`
6. ingested data becomes queryable through `get_metric_series`

Expected result:

- ingestion is validated with a real CSV
- async processing is proven
- analytics reflects fresh data

### 4. Harden Upload Validation

Backlog item already identified:

- validate MIME type in the upload Route Handler and backend file handling

Expected result:

- cleaner rejection of invalid files
- less ambiguity in ingestion failures

## Phase 3 - SuperAdmin Completion

### 5. Finish SuperAdmin Runtime Integration

Already scaffolded:

- paginated NGO listing
- paginated user listing by organization
- activate/deactivate organization actions
- BFF routes for all admin actions

Still to validate and finish:

- runtime validation against a live backend
- role enforcement end to end with `superadmin` in JWT claims
- navigation polish and empty/error states

Expected result:

- operational SuperAdmin area for tenant administration

## Phase 4 - Security and Permissions

### 6. Complete RBAC Hardening

We already have partial role support in auth claims and BFF checks.

Still needed:

- consistent backend-side role enforcement for sensitive endpoints
- review of organizations, users, and admin actions
- denial paths for non-superadmin actors

Expected result:

- permission model is enforced both in frontend BFF and backend services

## Phase 5 - Quality and Testing

### 7. Add Critical Automated Test Coverage

To be implemented:

- backend service tests
- repository tests
- API integration tests
- ingestion workflow tests
- permission tests
- frontend BFF route tests

Expected result:

- confidence to ship changes without breaking multi-tenant behavior

## Phase 6 - DevOps and Operations

### 8. CI/CD

To be added:

- GitHub Actions pipelines
- lint, typecheck, and test execution
- migration safety checks

### 9. Infrastructure

To be added:

- Terraform for AWS
- environment provisioning strategy
- secrets and environment separation

### 10. Observability

To be added:

- Sentry
- Prometheus
- Grafana
- logs for ingestion jobs and worker failures

### 11. Data Lifecycle

To be added:

- TimescaleDB retention policies
- archival strategy for historical observations

Expected result:

- project becomes operable as a real SaaS platform

## Phase 7 - Product Polish

### 12. Analytics UX Improvements

Backlog already identified:

- custom date range picker
- finer time-range controls

### 13. Documentation

To be updated at the end:

- root README
- setup guide
- runbook
- deployment notes
- admin usage notes

Expected result:

- onboarding and maintenance become simpler for the team

## Definition of Done

The project should be considered complete when all of the following are true:

- the full stack runs locally without manual patching
- CSV ingestion works end to end with a real file
- analytics reflects newly ingested data
- SuperAdmin works against a live backend
- `superadmin` permissions are enforced by JWT-based role validation
- automated tests cover critical flows
- CI/CD is active
- monitoring and retention policies are in place
- documentation reflects the final real state of the system

## Key Paths

### Backend

- `app/main.py`
- `app/worker.py`
- `app/modules/auth/`
- `app/modules/organizations/`
- `app/modules/users/`
- `app/modules/catalog/`
- `app/modules/ingestion/`
- `app/modules/analytics/`

### Frontend

- `frontend/src/app/`
- `frontend/src/app/api/`
- `frontend/src/components/analytics/`
- `frontend/src/components/ingestion/`
- `frontend/src/components/superadmin/`
- `frontend/src/lib/config.ts`
- `frontend/src/lib/server/auth.ts`

### Docs and Migrations

- `README.md`
- `docs/architecture.md`
- `docs/PROJECT_ROADMAP.md`
- `migrations/versions/`
- `migrations/sql/`

## Current Recommended Execution Order

1. fix backend syntax blockers
2. lift the stack in WSL2
3. validate CSV ingestion end to end
4. validate SuperAdmin against live services
5. close RBAC gaps
6. add automated tests
7. complete CI/CD and observability
8. update final documentation
