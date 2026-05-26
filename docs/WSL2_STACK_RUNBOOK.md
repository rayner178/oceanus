# WSL2 Stack Runbook

## Project Path

Windows path:

```text
C:\Users\rayne\Documents\Codex\2026-04-25\you-are-a-senior-software-architect
```

WSL2 path:

```text
/mnt/c/Users/rayne/Documents/Codex/2026-04-25/you-are-a-senior-software-architect
```

## Goal

Bring up the full local stack in WSL2 and validate that the services needed for Phase 1 are reachable:

- frontend
- backend API
- PostgreSQL / TimescaleDB
- Redis
- ARQ worker

## Services and Ports

- Frontend: `http://localhost:3000`
- FastAPI: `http://localhost:8000`
- FastAPI health: `http://localhost:8000/health`
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`

## Requirements

Inside WSL2, confirm these are available:

```bash
docker --version
docker compose version
```

Recommended optional tools:

```bash
curl --version
psql --version
redis-cli --version
```

If Docker is not reachable from WSL2, do not continue with runtime validation yet.

## Environment Preparation

From WSL2:

```bash
cd /mnt/c/Users/rayne/Documents/Codex/2026-04-25/you-are-a-senior-software-architect
cp .env.example .env
```

Verify `.env` contains at least:

```dotenv
API_V1_PREFIX=/api/v1
DATABASE_URL=postgresql+asyncpg://marine_user:marine_password@db:5432/marine_monitoring
ALEMBIC_DATABASE_URL=postgresql+psycopg://marine_user:marine_password@db:5432/marine_monitoring
REDIS_URL=redis://redis:6379/0
JWT_SECRET_KEY=change-me
```

## Step 1 - Build and Start the Stack

Run:

```bash
docker compose up --build -d
```

This should start:

- `frontend`
- `api`
- `worker`
- `redis`
- `db`

## Step 2 - Run Migrations

After the database is healthy:

```bash
docker compose --profile tooling run --rm migrate
```

Expected result:

- Alembic finishes successfully
- schema exists in PostgreSQL
- no migration crash on startup

## Step 2.1 - Seed Phase 1 Demo Data

Run:

```bash
docker compose exec api python scripts/dev/seed_phase1_demo.py
```

Reference fixtures:

- credentials and seeded references: `samples/phase1/README.md`
- CSV for ingestion validation: `samples/phase1/ocean_watch_temperature_sample.csv`

## Step 3 - Check Container Status

```bash
docker compose ps
```

Expected:

- all main services in `Up` state
- database healthy

## Step 4 - Check Logs

Backend:

```bash
docker compose logs -f api
```

Worker:

```bash
docker compose logs -f worker
```

Frontend:

```bash
docker compose logs -f frontend
```

Look for:

- backend started without import errors
- worker started without syntax/import/Redis errors
- frontend started on port `3000`

## Step 5 - Health Checks

### FastAPI

```bash
curl http://localhost:8000/health
```

Expected:

```json
{"status":"ok"}
```

### Frontend

Open:

```text
http://localhost:3000
```

### PostgreSQL

If `psql` is available:

```bash
psql "postgresql://marine_user:marine_password@localhost:5432/marine_monitoring" -c "\dt"
```

### Redis

If `redis-cli` is available:

```bash
redis-cli -h 127.0.0.1 -p 6379 ping
```

Expected:

```text
PONG
```

## Step 6 - Runtime Validation Order

Do not try to validate everything at once. Use this exact order:

### A. Login Flow

1. Open `http://localhost:3000/login`
2. Log in with a valid seeded user
3. Confirm successful redirect
4. Confirm `access_token` cookie is set as `httpOnly`

### B. SuperAdmin

1. Open `/superadmin`
2. Confirm organizations load
3. Confirm pagination works
4. Select an organization
5. Confirm users load for that organization
6. Toggle organization active/inactive state

### C. CSV Ingestion

1. Open `/ingestion`
2. Select a real CSV file
3. Confirm frontend accepts the file
4. Confirm BFF upload route returns success
5. Confirm backend creates an ingestion job
6. Confirm worker picks the job
7. Confirm polling updates progress
8. Confirm job reaches `completed`

### D. Analytics

1. Query `get_metric_series`
2. Confirm newly ingested data appears
3. Confirm chart renders real points

## CSV Validation Checklist

These are the exact points that must pass before ingestion is considered validated:

1. file accepted in frontend without errors
2. Route Handler forwards to FastAPI correctly
3. ARQ worker processes the job
4. progress reflects real `records_persisted / records_received`
5. job status becomes `completed`
6. ingested data is queryable from `get_metric_series`

## If Something Fails

### Backend import or startup failure

Check:

```bash
docker compose logs api --tail=200
docker compose logs worker --tail=200
```

### Database issue

Check:

```bash
docker compose logs db --tail=200
```

### Worker not consuming jobs

Check:

```bash
docker compose logs worker --tail=200
docker compose logs redis --tail=200
```

### Frontend BFF issue

Check:

```bash
docker compose logs frontend --tail=200
```

Confirm these env values inside the frontend container:

- `FASTAPI_URL=http://api:8000/api/v1`
- `JWT_SECRET_KEY=change-me`

## Stop the Stack

```bash
docker compose down
```

To also remove volumes:

```bash
docker compose down -v
```

Use the volume-removal command only if you explicitly want a clean local reset.

## Recommended Next Step After Startup

Once the stack is up, the next real milestone is:

```text
Validate CSV ingestion end to end and stop only when all 6 ingestion checks pass.
```
