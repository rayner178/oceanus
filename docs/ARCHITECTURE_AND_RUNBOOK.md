# 🏗️ Marine Monitoring Platform - Architecture & Runbook

Este documento sirve como la guía de referencia interna para el equipo de desarrollo. Describe cómo está construida la plataforma y cómo operarla, mantenerla y extenderla.

## 1. Visión Arquitectónica
La plataforma está diseñada para soportar **Alta Concurrencia**, **Multi-Tenancy** (aislamiento estricto de ONGs) y **Procesamiento de Series Temporales** a gran escala.

### 🛠️ Stack Tecnológico
*   **Web Framework:** FastAPI (Asíncrono, validación automática con Pydantic).
*   **Base de Datos Relacional y Temporal:** PostgreSQL 16 + **TimescaleDB**.
*   **Message Broker & Workers:** Redis + ARQ (Async Redis Queue) para procesamiento en segundo plano.
*   **ORM:** SQLAlchemy 2.0 (modo Async).
*   **Autenticación:** JWT con aislamiento de inquilino (Tenant) embebido criptográficamente.

### 🏢 Estructura de Directorios (Clean Architecture Modular)
```text
app/
├── core/         # Configuración global, seguridad (JWT), constantes.
├── db/           # Conexiones, sesión async, Base model.
├── modules/      # Lógica de negocio particionada por dominios.
│   ├── auth/         # Autenticación, validación de contraseñas, dependencias de FastAPI.
│   ├── ingestion/    # Lógica de carga masiva de datos (CSV, Excel, Manual).
│   ├── organizations/# Administración de ONGs, roles, perfiles.
│   └── users/        # Gestión de usuarios.
├── main.py       # Punto de entrada de FastAPI y ciclo de vida (Lifespan).
└── worker.py     # Punto de entrada de los Background Jobs (ARQ).
```

---

## 2. Aislamiento de Inquilinos (Tenant Isolation)
El núcleo de la seguridad del sistema radica en que **nunca confiamos en el cliente**.
1. **JWT Embebido:** Al iniciar sesión (`/api/v1/auth/login`), el JWT devuelto contiene el `organization_id`.
2. **Dependencia Segura:** El middleware `get_current_user` inyecta la organización al Request.
3. **Restricción de Esquemas:** Los endpoints de ingesta (`DatasetCreate`, `ObservationWrite`) no permiten enviar el `organization_id`. Este se cruza del backend.
4. **Validación de FKs:** La base de datos requiere llave compuesta para actualizar (`id`, `organization_id`), haciendo imposible la filtración de datos entre ONGs.

---

## 3. Guía Operativa (Runbook)

### 🚀 Levantar el Entorno Local
Todo el ecosistema corre sobre Docker. Esto levanta FastAPI, TimescaleDB, Redis y el ARQ Worker.
```bash
# 1. Copiar variables de entorno
cp .env.example .env

# 2. Levantar los servicios en segundo plano
docker compose up -d

# 3. Ver los logs (Crucial para debuggear la ingesta)
docker compose logs -f api
docker compose logs -f worker
```

### 🗄️ Ejecutar y Crear Migraciones (Alembic)
El proyecto usa el perfil `tooling` en Docker para no dejar un contenedor de migraciones zombie.
```bash
# Aplicar todas las migraciones a la BD
docker compose run --rm migrate

# Crear una nueva migración (si modificaste app/modules/*/models.py)
docker compose run --rm migrate alembic revision --autogenerate -m "nombre_de_migracion"
```

### 🧪 Pruebas Automáticas (Test Coverage)
Ejecutamos todo con `pytest` y `pytest-asyncio` nativo.
```bash
docker compose exec api pytest tests/
```

---

## 4. Ingesta Masiva (El Corazón del Sistema)
Hemos diseñado la plataforma para soportar archivos inmensos (e.g. Gigabytes de datos) sin bloquear al cliente.
1. El usuario sube el archivo a `/api/v1/ingestion/datasets/upload`.
2. La API lo guarda temporalmente en `/tmp/` y crea un `IngestionJob` en estado `pending`.
3. La API encola el trabajo en **Redis** y responde inmediatamente HTTP 202 (Accepted).
4. El contenedor `worker` (usando ARQ) toma el archivo, lo procesa con `iterdecode` (para no reventar la memoria RAM), inyecta los datos en TimescaleDB, actualiza el estado a `completed` o `failed` y elimina el temporal.
