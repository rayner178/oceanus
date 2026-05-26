# Flujo de trabajo Git

## Ramas
- main: producción — nunca commit directo
- staging: pre-producción — merge desde develop
- develop: integración — merge desde feature/*
- feature/*: desarrollo activo

## Convención de commits
Usar prefijos semánticos:
  feat:     nueva funcionalidad
  fix:      corrección de bug
  security: cambio de seguridad
  test:     agregar o corregir tests
  docs:     documentación
  refactor: refactor sin cambio de comportamiento
  chore:    tareas de mantenimiento

Ejemplos:
  feat: agregar módulo de charts R
  security: rotar credenciales de producción
  fix: corregir validación MIME en upload

## Antes de cada commit
  npx tsc --noEmit        (frontend)
  pytest tests/           (backend)
  git check-ignore -v .env

## Regla crítica
Nunca commitear:
  - Archivos .env
  - Llaves RSA (.pem, .key)
  - Credenciales de cualquier tipo
