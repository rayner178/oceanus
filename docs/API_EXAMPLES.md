# 📖 Colección de Ejemplos de la API (Marine Monitoring)

Aquí tienes una serie de comandos cURL listos para probar localmente los módulos críticos de la plataforma. Como equipo interno, esta es la forma más rápida de simular el ciclo completo.

## 1. Obtener Token de Acceso (Login)
Dado que bloqueamos el entorno para que no acepte cabeceras falsas, primero debes obtener un token válido.

```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
     -H "Content-Type: application/json" \
     -d '{
           "email": "test@ocean.org",
           "password": "mi_password_seguro",
           "organization_slug": "ocean-test"
         }'
```
*Guarda el `access_token` que devuelve este comando. Lo usaremos en los siguientes como `$TOKEN`.*

## 2. Ingesta Manual (Small Data)
Ideal para cuando un operador en terreno sube un par de datos meteorológicos puntuales.

```bash
curl -X POST "http://localhost:8000/api/v1/ingestion/datasets/manual" \
     -H "Authorization: Bearer $TOKEN" \
     -H "Content-Type: application/json" \
     -d '{
           "dataset": {
             "code": "MANUAL-001",
             "name": "Reporte de Buceo Semanal",
             "source_type": "manual",
             "methodology_code": "METH-001"
           },
           "data_points": [
             {
               "sensor_serial_number": "SN-THERM-101",
               "indicator_code": "TEMP",
               "observed_at": "2026-05-04T12:00:00Z",
               "numeric_value": 29.5
             }
           ]
         }'
```

## 3. Subida Masiva (Heavy Ingestion CSV/Excel)
Este endpoint no bloquea la petición. Delega el trabajo a **ARQ (Redis)** en el fondo y retorna rápidamente un `Job ID`.

```bash
curl -X POST "http://localhost:8000/api/v1/ingestion/datasets/upload" \
     -H "Authorization: Bearer $TOKEN" \
     -F "code=BULK-001" \
     -F "name=Campaña Oceanográfica 2026" \
     -F "methodology_code=METH-001" \
     -F "file=@/ruta/a/tu/archivo_masivo.csv"
```
*Respuesta esperada (Inmediata):*
```json
{
  "dataset": {
    "id": "pending",
    "status": "processing",
    ...
  },
  "job": {
    "id": "e6a2...",
    "status": "pending",
    ...
  }
}
```

## 4. Consultar el Estado del Trabajo (Polling)
*(Este endpoint debe ser implementado, pero representará el polling del Frontend)*
Para que la interfaz de usuario muestre la barra de progreso, puede consultar el ID del trabajo que devolvió el paso 3.

```bash
curl -X GET "http://localhost:8000/api/v1/ingestion/jobs/e6a2..." \
     -H "Authorization: Bearer $TOKEN"
```
*Una vez finalizado, el `status` cambiará a `completed` y `records_persisted` mostrará el número exacto de filas guardadas.*
