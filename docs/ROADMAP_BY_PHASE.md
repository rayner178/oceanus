# Roadmap por Fases

## Ruta del proyecto

```text
C:\Users\rayne\Documents\Codex\2026-04-25\you-are-a-senior-software-architect
```

## Propósito del documento

Este documento organiza el proyecto por fases para poder analizarlo con criterio de tiempo, prioridad y dependencia técnica.

La idea no es solo listar funcionalidades, sino responder estas preguntas:

- qué se construye primero
- qué depende de qué
- qué se considera terminado en cada etapa
- qué puede esperar

---

# 1. Resumen ejecutivo

Marine Monitoring Platform se concibe como una plataforma SaaS multi-tenant para ONGs, instituciones científicas y actores ambientales, enfocada en:

- monitoreo marino
- ingestión masiva de datos
- analítica temporal
- analítica geoespacial
- alertas ambientales
- reporting científico
- inteligencia oceánica

La arquitectura objetivo sigue siendo:

- `Modular Monolith`
- `Microservices Ready`
- `FastAPI + PostgreSQL + TimescaleDB + Redis + ARQ`
- `Next.js + TypeScript + Tailwind + React Query`

La estrategia correcta es construirla por capas, no intentar entregar toda la visión final en una sola etapa.

---

# 2. Principios no negociables

Estas reglas deben mantenerse en todas las fases:

## Seguridad y tenancy

- `organization_id` siempre sale del JWT
- nunca aceptar `organization_id` desde el body para operaciones tenant-scoped
- validación de permisos por rol, no por parámetros del request
- JWT en cookie `httpOnly`, nunca en `localStorage`

## Arquitectura

- patrón BFF en frontend: todo acceso al backend pasa por Route Handlers
- modular monolith primero, sin dividir microservicios prematuramente
- workers desacoplados para cargas pesadas
- migraciones Alembic manuales, especialmente por TimescaleDB

## Calidad

- paginación en todos los listados
- observabilidad temprana
- trazabilidad de datasets e ingestion jobs
- validación fuerte sobre datos científicos

---

# 3. Estado real actual

El proyecto no está en cero. Ya existe una base técnica importante.

## Ya construido

### Backend

- módulos `organizations`, `users`, `catalog`, `ingestion`, `analytics`, `auth`
- tenant isolation a nivel de service layer
- datasets integrados al flujo de ingestión
- async ingestion con ARQ modelado
- analytics temporal y export CSV
- soporte de claims de roles en JWT en evolución

### Frontend

- login por BFF
- cookie `httpOnly`
- middleware para rutas privadas
- dashboard de analytics
- interfaz de ingestión
- panel SuperAdmin ya scaffolded
- BFF corregido con base URL centralizada

## Aún no validado completamente

- pipeline CSV end to end contra stack vivo
- worker ARQ ejecutándose de verdad
- actualización real del progreso de jobs
- series de analytics consultables tras una carga real
- SuperAdmin validado en runtime

---

# 4. Roadmap por fases

## FASE 1 - Core SaaS Operable

### Objetivo

Cerrar un producto usable internamente, multi-tenant, con ingestión funcional, analytics base y administración SaaS mínima.

### Alcance

#### Backend

- auth real
- JWT tenant-aware
- RBAC base
- CRUD de organizaciones
- CRUD de usuarios
- CRUD de indicadores, metodologías y unidades
- CRUD de marine sites
- CRUD de sensores
- datasets
- ingestion jobs
- pipeline manual y por CSV/Excel
- validación de datos
- analytics temporal base
- alertas básicas

#### Frontend

- login real
- dashboard base
- vista de ingestión
- polling de jobs
- panel SuperAdmin

#### Plataforma

- entorno local estable
- staging reproducible
- observabilidad mínima

### Entregables concretos

- stack levanta completo
- CSV se procesa end to end
- dataset queda persistido
- job pasa a `completed`
- datos se consultan en analytics
- SuperAdmin lista ONGs y usuarios con paginación
- activación/desactivación de ONG funcional

### Tiempo estimado

`4 a 8 semanas`

### Riesgos

- blockers de sintaxis o runtime en backend
- worker no validado contra Redis real
- permisos aún inconsistentes entre backend y frontend

### Definición de terminado

- ingestión validada con archivo real
- analytics consultable con datos recién cargados
- RBAC base funcionando
- SuperAdmin operativo
- tests críticos iniciales cubriendo flujos clave

---

## FASE 2 - GIS + Dashboards Científicos

### Objetivo

Agregar la dimensión geoespacial real para convertir la plataforma en un dashboard científico-marino mucho más potente.

### Alcance

- PostGIS
- geometrías espaciales
- sensores geolocalizados
- marine zones
- protected areas
- búsquedas por radio
- mapas interactivos
- heatmaps
- capas temporales geográficas
- dashboards combinando mapas + series

### Entregables concretos

- entidades con soporte geoespacial real
- mapas interactivos en frontend
- filtros por ubicación
- visualización geográfica temporal

### Tiempo estimado

`3 a 6 semanas`

### Riesgos

- complejidad de modelado GIS
- decisiones tempranas incorrectas sobre geometrías
- sobrecargar el frontend con demasiada lógica espacial

### Definición de terminado

- PostGIS integrado
- mapas útiles para trabajo científico real
- consultas espaciales básicas funcionando

---

## FASE 3 - Scientific Engine

### Objetivo

Incorporar análisis científico avanzado sin contaminar el backend principal.

### Alcance

- R desacoplado
- workers científicos
- pipelines estadísticos
- forecasting inicial
- anomaly detection base
- reportes Quarto / RMarkdown
- outputs reproducibles

### Arquitectura recomendada

```text
FastAPI
  ->
Redis / Queue
  ->
R Worker / Plumber
  ->
PostgreSQL + TimescaleDB + PostGIS
```

### Entregables concretos

- primer pipeline científico automatizado
- forecasting básico sobre series temporales
- reportes científicos exportables

### Tiempo estimado

`4 a 8 semanas`

### Riesgos

- acoplar demasiado R al core backend
- pipelines difíciles de observar o depurar
- outputs no reproducibles

### Definición de terminado

- R corre desacoplado
- al menos un flujo científico útil ya opera end to end

---

## FASE 4 - Real-Time Monitoring

### Objetivo

Pasar de observación diferida a monitoreo cercano al tiempo real.

### Alcance

- WebSockets o SSE
- MQTT si aplica
- streaming ingestion
- sensores en vivo
- live maps
- alertas near real-time

### Entregables concretos

- actualización casi en tiempo real en dashboard
- eventos en vivo visibles por tenant
- ingestión incremental o streaming

### Tiempo estimado

`3 a 6 semanas`

### Riesgos

- complejidad operativa
- incremento fuerte en costos
- observabilidad insuficiente para eventos en tiempo real

### Definición de terminado

- al menos un flujo real-time visible y útil en producto

---

## FASE 5 - AI & Predictive Ocean Intelligence

### Objetivo

Evolucionar la plataforma hacia inteligencia predictiva y análisis ambiental avanzado.

### Alcance

- modelos predictivos
- coral bleaching prediction
- pollution detection
- anomaly intelligence
- climate/ocean forecasting
- pipelines ML
- datasets satelitales

### Entregables concretos

- primer modelo predictivo usable
- score o predicción visible desde producto
- pipeline reproducible de entrenamiento/inferencia

### Tiempo estimado

`6 a 12+ semanas`

### Riesgos

- entrar muy pronto en ML sin suficiente calidad de datos
- costos altos
- complejidad científica y operacional

### Definición de terminado

- al menos un caso predictivo aporta valor real a usuarios

---

# 5. Fase actual recomendada

## Fase actual real: FASE 1 - Core SaaS Operable

Esta es la fase donde el proyecto realmente está parado hoy.

## Prioridades inmediatas

### Bloque A - Estabilización

1. corregir blockers globales del backend
2. levantar stack completo en entorno real
3. dejar backend y worker arrancando sin errores

### Bloque B - Validación funcional

4. validar CSV end to end
5. comprobar worker ARQ
6. comprobar progreso real del job
7. comprobar analytics post-ingestión

### Bloque C - Administración SaaS

8. validar SuperAdmin con backend vivo
9. cerrar RBAC real de `superadmin`
10. revisar paginación y permisos

### Bloque D - Calidad

11. tests críticos
12. smoke tests de frontend y backend
13. logging y errores claros

---

# 6. Orden recomendado de ejecución

```text
1. Fix backend blockers
2. Lift stack locally/staging
3. Validate CSV end to end
4. Validate SuperAdmin runtime
5. Close RBAC gaps
6. Add critical tests
7. Add observability baseline
8. Move to GIS phase
```

---

# 7. Dependencias entre fases

## Fase 2 depende de

- Fase 1 estable
- ingestión confiable
- modelo tenant sólido

## Fase 3 depende de

- analytics y datasets bien estructurados
- jobs y colas confiables

## Fase 4 depende de

- observabilidad
- workers estables
- modelo de eventos bien definido

## Fase 5 depende de

- datos históricos de calidad
- gobernanza de datos
- pipelines científicos previos

---

# 8. Qué no debemos hacer demasiado pronto

Para proteger el proyecto, conviene evitar esto antes de cerrar Fase 1:

- dividir a microservicios
- meter ML temprano
- montar realtime complejo
- depender demasiado de Power BI para UX principal
- hacer GIS avanzado sin cerrar antes ingestión y tenancy

---

# 9. Métrica de avance por fase

## Fase 1

Se puede considerar en `80-90%` cuando:

- stack levanta
- CSV funciona end to end
- SuperAdmin opera
- RBAC base cierra
- tests críticos existen

## Fase 2

Se puede considerar completa cuando:

- el mapa no es decorativo, sino funcional para análisis

## Fase 3

Se puede considerar completa cuando:

- existe al menos un flujo científico usable y desacoplado

## Fase 4

Se puede considerar completa cuando:

- el monitoreo en vivo aporta valor real y es observable

## Fase 5

Se puede considerar completa cuando:

- la inteligencia predictiva deja de ser experimento y se vuelve capacidad de producto

---

# 10. Conclusión

La visión del proyecto es fuerte y diferenciada. Lo importante ahora no es agrandar más el alcance, sino ordenar la ejecución por fases y cerrar cada una con criterio de producto real.

La recomendación más sana es:

- cerrar Fase 1 completamente
- validar operación real
- después avanzar a GIS
- luego motor científico
- luego real-time
- y finalmente IA predictiva

Esa secuencia reduce riesgo, mejora foco y hace más probable que el proyecto llegue a producción con calidad.
