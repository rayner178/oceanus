# Protocolo de Migraciones Alembic & TimescaleDB

Este documento establece el protocolo obligatorio para diseñar, revisar y ejecutar migraciones de base de datos utilizando Alembic, garantizando la compatibilidad con PostGIS y TimescaleDB en nuestro entorno multi-tenant de producción.

---

## 📋 Reglas Obligatorias para toda Migración

1. **Documentación e Impacto (Cabecera Obligatoria):**
   * Cada archivo de migración debe incluir un docstring explicativo al inicio que contenga:
     * **¿Qué cambia?**: Descripción precisa del cambio de esquema.
     * **¿Es reversible?**: Sí/No, y por qué.
     * **Impacto en TimescaleDB**: Indica si afecta a hypertables o continuous aggregates.
     * **Intervención Manual**: Pasos específicos necesarios en producción.

2. **Evitar la eliminación de PostGIS `spatial_ref_sys`:**
   * **Cuidado**: `alembic --autogenerate` a menudo detecta `spatial_ref_sys` como una tabla eliminada y genera un `op.drop_table('spatial_ref_sys')` en `upgrade()`.
   * **Regla**: **NUNCA** elimines ni alteres `spatial_ref_sys`. Si aparece en el autogenerado, elimínalo manualmente de los métodos `upgrade` y `downgrade`.

3. **Operaciones con Hypertables y Políticas:**
   * La conversión de tablas a hypertables (ej. `create_hypertable`) o la adición de políticas de retención de datos (`add_retention_policy`) deben realizarse mediante sentencias SQL crudas utilizando `op.execute(...)`.
   * **CI/CD Safe (DO Blocks)**: Para evitar fallos en entornos de prueba locales que utilicen PostgreSQL estándar sin las extensiones de TimescaleDB instaladas, utiliza bloques condicionales PL/pgSQL para verificar la existencia de las funciones:
     ```sql
     DO $$
     BEGIN
         IF EXISTS (
             SELECT 1 FROM pg_proc WHERE proname = 'add_retention_policy'
         ) THEN
             PERFORM add_retention_policy('table_name', INTERVAL '10 years', if_not_exists => true);
         END IF;
     END $$;
     ```

---

## ✏️ Formato de Cabecera Requerido

Toda migración debe iniciar con la siguiente estructura:

```python
"""[Breve título de la migración]

Revision ID: [ID]
Revises: [ID_anterior]

¿Qué cambia?:
- [Cambios de columnas, nuevas tablas, etc.]

¿Es reversible?:
- [Sí/No, detallar comandos de downgrade]

Impacto en TimescaleDB:
- [Hypertables afectadas o N/A]

Intervención Manual:
- [Pasos manuales requeridos en producción, psqls a correr o N/A]
"""
```

---

## 🔍 Proceso de Validación Local

Antes de empujar cualquier migración al repositorio principal:

1. **Generar revisión**:
   ```bash
   docker compose exec api alembic revision --autogenerate -m "nombre_de_migracion"
   ```
2. **Revisar y Corregir**: Abre el archivo generado en `migrations/versions/` y aplica las correcciones necesarias (limpieza de `spatial_ref_sys`, agregar bloques condicionales, documentar la cabecera).
3. **Validar Upgrade**:
   ```bash
   docker compose exec api alembic upgrade head
   ```
4. **Validar Downgrade (Prueba de reversibilidad)**:
   ```bash
   docker compose exec api alembic downgrade -1
   ```
5. **Re-aplicar**:
   ```bash
   docker compose exec api alembic upgrade head
   ```
