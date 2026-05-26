#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="/mnt/c/Users/rayne/Documents/Codex/2026-04-25/you-are-a-senior-software-architect"

cd "$PROJECT_DIR"

if ! command -v docker >/dev/null 2>&1; then
  echo "docker is not available inside WSL2."
  exit 1
fi

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "Created .env from .env.example"
fi

echo "Bringing up core services..."
docker compose up --build -d

echo "Running migrations..."
docker compose --profile tooling run --rm migrate

echo "Container status:"
docker compose ps

echo "FastAPI health check:"
curl -fsS http://localhost:8000/health || {
  echo "FastAPI health check failed."
  exit 1
}

echo
echo "Stack is up."
echo "Frontend: http://localhost:3000"
echo "Backend:  http://localhost:8000"
echo
echo "Next manual step: validate CSV ingestion end to end."
