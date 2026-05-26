# Operations Runbook

This guide contains active instructions for running, managing, and maintaining the Marine Monitoring Platform SaaS stack.

---

## 🚀 Local Development Environment Setup

### Prerequisites
- Docker & Docker Compose (v2+)
- Python 3.11+
- Node.js 18+ / npm

### Launch the Stack
Start all services (Database, Redis, FastAPI Backend, Celery Worker, Next.js Frontend):
```bash
docker-compose up --build
```

---

## 🗄️ Database Migrations

### Apply Migrations
All migrations apply automatically inside the `migrate` container during startup. To apply them manually:
```bash
docker-compose run --rm migrate alembic upgrade head
```

### Create a New Migration
When database models are modified, generate a new revision:
```bash
# Generating automatically via autogenerate
docker-compose run --rm migrate alembic revision --autogenerate -m "description of changes"
```

---

## 🧪 Running Tests

### Integration Tests (Backend)
Run the entire backend test suite using the local test environment variables:
```bash
$env:PYTHONPATH="."
pytest
```

---

## 🛡️ Admin & Operational Operations

### JWT Keys Generation (Production Setup)
In non-production environments, RSA 2048 keys generate automatically on startup under `.tmp/`.
For production deployment, you **must** generate them manually:
```bash
openssl genrsa -out private_key.pem 2048
openssl rsa -in private_key.pem -pubout -out public_key.pem
```
Define key paths in your environment variables:
- `JWT_PRIVATE_KEY_PATH=/path/to/private_key.pem`
- `JWT_PUBLIC_KEY_PATH=/path/to/public_key.pem`

---

## 📦 Disaster Recovery & Purges

### GDPR Data Purge / Right to be Forgotten
To delete a user completely under GDPR regulations, invoke the `GDPRService.delete_user_data(user_id)` programmatically or use the secure admin script. This hard-deletes the user and invalidates all session refresh tokens.
