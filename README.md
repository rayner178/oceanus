# Oceanus — Plataforma de Monitoreo Ambiental y Conservación Marina

Oceanus es una plataforma de software SaaS multi-inquilino (*multi-tenant*) de alto rendimiento diseñada para ONGs y centros de investigación dedicados a la conservación marina en el Caribe. Su arquitectura basada en un **monolito modular** en el backend y un puente **BFF (Backend-For-Frontend)** en Next.js ofrece un entorno robusto, seguro y altamente escalable para el almacenamiento, análisis e inteligencia predictiva de variables físicas y ecológicas.

---

## 🛠️ Arquitectura y Tecnologías Clave

```mermaid
graph TD
    UI[Frontend: Next.js 16 - Tailwind CSS - Recharts] -->|BFF Route Handlers| BFF[APIs BFF /api/*]
    BFF -->|JWT con Organización ID| API[Backend: FastAPI]
    API -->|Consultas Asíncronas SQL| DB[(TimescaleDB - PostgreSQL)]
    API -->|Control de Sesiones y Tareas| Cache[(Redis)]
    Cache -->|Procesamiento Pesado| WRK[Background Worker: ARQ]
    WRK -->|Compilación de Reportes| R_ENG[R Script Runner Engine]
```

### 1. Backend (FastAPI + TimescaleDB)
*   **Aislamiento Multi-Tenant Estricto:** Toda la base de datos está segregada mediante `organization_id` a nivel de consultas SQL para asegurar que ninguna organización pueda acceder, ver o modificar datos de otra.
*   **Series de Tiempo Ecológicas (TimescaleDB):** La tabla `transectos_observacion` está estructurada como una **hypertable de TimescaleDB** particionada de forma óptima en intervalos de tiempo de **3 meses**. Cuenta con un índice compuesto multivariado en `(sitio_id, indicator_id, fecha_medicion)` para búsquedas de series de tiempo instantáneas.
*   **Procesamiento Asíncrono (Redis + ARQ):** Los archivos masivos se ingieren en segundo plano sin bloquear el hilo principal de la API.
*   **Endurecimiento de Seguridad:**
    *   Control de inactividad de sesión (expira a los 30 minutos de inactividad).
    *   Tiempo absoluto de sesión (cierre obligatorio a las 8 horas).
    *   Límite de sesiones activas concurrentes (FIFO, máximo 10 por usuario).
    *   Lista negra de tokens en tiempo real mediante Redis.

### 2. Frontend & BFF (Next.js 16)
*   **Next.js 16 & Turbopack:** Rendimiento de compilación ultrarrápido y carga optimizada de componentes.
*   **Capa BFF (Backend-For-Frontend):** Los manejadores de ruta de Next.js actúan como puente seguro entre el navegador y el backend de FastAPI, encapsulando credenciales y tokens JWT en cookies HttpOnly seguras.
*   **Estilo Minimalista Premium:** Paleta de colores armoniosa basada en el tono de acento Teal (`#0F6E56`), tipografía Inter de Google Fonts, y bordes redondeados suaves de `12px` con estados ecológicos dinámicos (Normal, Advertencia, Crítico, Sin Datos).
*   **Visualización Científica Avanzada (Recharts)**: Los perfiles detallados de sitios muestran series temporales con **Intervalos de Confianza del 95% (IC 95%)** calculados dinámicamente mediante una banda sombreada de dispersión térmica ($\pm 1.96 \times \text{Desviación Estándar}$).

### 3. Inteligencia y Modelado de IA Ecológica
*   **Predictor de Blanqueamiento de Coral (DHW):** Cálculo acumulado de semanas de calentamiento (Degree Heating Weeks) a partir de umbrales climatológicos de temperatura máxima promedio mensual (MMM).
*   **Calculador de Calidad del Agua (WQI):** Índice matemático que evalúa parámetros fisicoquímicos clasificados (Excelente, Buena, Pobre, Muy Pobre) y dispara alertas ecológicas en tiempo real.
*   **Estimador Interactivo de Carbono Azul:** Simulador dinámico con sliders que calcula el secuestro anual e histórico de CO₂ en hectáreas de manglares y pastos marinos restaurados en el Caribe.

### 4. Módulo de Informes Científicos (R Engine)
*   **Lógica Científica en R:** Los reportes son procesados por un runner asíncrono que ejecuta scripts de R y compila salidas en HTML Plotly/Leaflet, PDF o PNG.
*   **Aislamiento y Sanitización:**
    *   Los archivos HTML interactivos se sanitizan mediante `bleach` en el backend, restringiendo scripts únicamente a CDNs de confianza (`cdn.plot.ly`, `cdnjs.cloudflare.com`, `cdn.jsdelivr.net`).
    *   Se cargan en la interfaz dentro de un `<iframe>` con aislamiento sandboxed estricto (`sandbox="allow-scripts"`).
    *   **Descargas Seguras:** Firmas criptográficas temporales HMAC-SHA256 con validez de 1 hora.

### 5. Geofencing y Validación GPS
*   **Bounding Box RD:** Validación geográfica estricta para el territorio dominicano. Cualquier sitio ingresado fuera de las coordenadas geográficas de la República Dominicana (**Lat 17.5 a 20.0** y **Lon -72.0 a -68.0**) es rechazado automáticamente en la ingesta.

---

## 📂 Estructura del Proyecto

```text
.
├── app/                  # Código fuente del Backend (FastAPI)
│   ├── api/              # Enrutador de API global y middlewares
│   ├── core/             # Configuraciones globales, seguridad y email
│   ├── db/               # Sesión e inicialización de la Base de Datos
│   └── modules/          # Arquitectura modular limpia
│       ├── analytics/    # Reglas de alerta, eventos e inteligencia predictiva IA
│       ├── auth/         # Autenticación, JWT, rotación y sesiones
│       ├── catalog/      # Especies observadas, indicadores y metodologías
│       ├── charts/       # Módulo científico de informes de R, firma y sanitización
│       ├── ingestion/    # Sitios marinos, sensores, campañas y transectos
│       ├── organizations/# Gestión de inquilinos (Tenants)
│       └── users/        # Miembros, roles y estatus
├── docs/                 # Documentación técnica, API e Integración con R
├── frontend/             # Código fuente del Frontend (Next.js 16)
│   └── src/
│       ├── app/          # Rutas de frontend (Dashboard, Analytics, Sites)
│       │   └── api/      # BFF Route Handlers (Página intermedia segura)
│       └── components/   # Sistema de diseño y componentes de UI
├── migrations/           # Migraciones de base de datos con Alembic (PostGIS/TimescaleDB)
├── scripts/              # Plantillas R y scripts de siembra de datos (Seed)
│   └── R/                # Plantillas científicas de reportes R (.R)
└── docker-compose.yml    # Orquestación de contenedores Docker
```

---

## 🌊 Módulo Público de Impacto, Dashboard y Reportes R

El sistema cuenta con tres nuevos módulos de alta fidelidad completamente funcionales e integrados:

### 1. Portal Público de Impacto Ecológico y Social (`/public/impact`)
*   **Bypass de Autenticación:** Exento de verificación JWT en el Middleware de Next.js.
*   **14 Componentes Premium:** KPIs animados de conteo rápido, gráficas estadísticas Recharts con intervalos de confianza ($\pm 1.96 \text{ SD}$), semi-donuts de ICA, sparklines térmicos de sensores, y un simulador interactivo de carbono azul.
*   **Formulario de Compromiso de Donantes:** Conectado con tiers explicativos del impacto de cada monto. Realiza envíos con limitador de tráfico atómico distribuido de 5 mensajes/hora por IP en Redis.

### 2. Panel Administrativo e Integración Embebida (`/donor-report`)
*   **Visualización en Dashboard:** Integra un `<iframe>` de alta seguridad (`SAMEORIGIN` y `frame-ancestors 'self'`) que carga el portal de impacto directamente en el panel de Next.js 16.
*   **Formulario de Modificación Base:** Un panel administrativo flotante permite a científicos y administradores ingresar directamente nuevas hectáreas de manglares y pastos marinos. El backend recalcula el total de CO₂ acumulado e **invalida la caché de Redis instantáneamente**, actualizando el portal en tiempo real sin esperas.
*   **Autenticación Auto-Sanable (BFF):** Si el servidor se reinicia, el BFF detecta y elimina cookies obsoletas de forma segura, rompiendo los bucles infinitos de redirección.

### 3. Generador de Reportes Científicos en R (`/charts/r-reports`)
*   **Integración de Papers Reales de FUNDEMAR:** Permite compilar y descargar reportes basados en 5 investigaciones oficiales de restauración del Caribe.
*   **Formatos Científicos:** Exporta en HTML interactivo (Plotly / htmlwidgets), PNG de alta resolución (ggplot2) y PDF formal de impresión.
*   **Descargas Seguras:** Despacha enlaces firmados criptográficamente mediante firmas temporales HMAC-SHA256 con validez de 1 hora.

---

## 🚀 Inicialización y Uso Local

La plataforma cuenta con un entorno automatizado preparado para levantar las imágenes de forma instantánea.

### 1. Levantar el Entorno en Windows (Recomendado)
El proyecto incluye un script automatizado `iniciar.bat` que libera de forma preventiva los puertos de red ocupados, limpia contenedores anteriores, levanta el stack en Docker/WSL2, ejecuta todas las migraciones de base de datos y siembra los datos demo para que todo funcione sin intervención manual.

Solo ejecuta en tu terminal de Windows:
```cmd
iniciar.bat
```

### 2. Levantar Manualmente (Docker Compose)
Si prefieres inicializar el stack de forma manual paso a paso:

```bash
# 1. Copiar configuración de variables
cp .env.example .env

# 2. Levantar contenedores
docker compose up -d

# 3. Aplicar migraciones seguras en la base de datos
docker compose exec api alembic upgrade head

# 4. Sembrar datos científicos de prueba y tenants
docker compose exec api env PYTHONPATH=/app python scripts/seed_data.py
```

*   **Frontend en:** [http://localhost:3000](http://localhost:3000)
*   **Backend API en:** [http://localhost:8000/api/v1](http://localhost:8000/api/v1)

---

## 🔑 Credenciales de Acceso (Entorno Local)

La base de datos cuenta con múltiples perfiles precargados para los tenants del ecosistema marino dominicano:

### **Organización Principal: FUNDEMAR (Slug: `fundemar`)**
*   **Usuario Científico:** `cientifico@fundemar.org` / `Scientist2024!`
    *   *Permisos ideales para visualización científica, simulación de Carbono Azul, predicción de blanqueamiento y visualización de gráficos.*
*   **Usuario Administrador:** `admin@fundemar.org` / `Admin2024!`
    *   *Acceso total, configuración de la plataforma, roles y miembros de la organización.*

### **Organización Colaboradora: TNC (Slug: `tnc`)**
*   **Socio de TNC:** `tnc@cooperacion.org` / `Partner2024!`

---

## 🧪 Pruebas Automatizadas

El proyecto tiene una suite exhaustiva de **61 pruebas** de integración y unitarias que validan el comportamiento multi-tenant, la seguridad criptográfica, las hypertables, las reglas geográficas y el portal público de impacto:

```bash
# Ejecutar toda la suite de pruebas del backend
docker compose exec api pytest

# Ejecutar pruebas del portal público de impacto y limitador de tráfico
docker compose exec api pytest tests/integration/test_public.py -v

# Ejecutar con detalles del catálogo e ingesta científica
docker compose exec api pytest tests/integration/test_monitorea_ingestion.py -v
```

---

## 📈 Guía R para Científicos (Resumen)
Para exportar gráficos desde su entorno local de R directamente a Oceanus:

1.  **PNG Estático (ggplot2):**
    ```R
    library(ggplot2)
    p <- ggplot(data, aes(x=fecha, y=temperatura)) + geom_line(color="#0F6E56")
    ggsave("temperatura.png", plot=p, width=12, height=6, dpi=300)
    ```
2.  **HTML Interactivo (Plotly):**
    ```R
    library(plotly)
    p_interactive <- ggplotly(p)
    htmlwidgets::saveWidget(p_interactive, "temperatura.html", selfcontained=TRUE)
    ```
    *(Consulte la guía completa en [docs/r-integration.md](docs/r-integration.md) para automatizar la subida mediante la librería `httr2` utilizando tokens Bearer).*
