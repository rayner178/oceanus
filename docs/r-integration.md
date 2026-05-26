# Guía de Integración R — Oceanus

Esta guía proporciona instrucciones y ejemplos de código para que los científicos de las ONGs puedan exportar gráficos científicos directamente desde **R** y subirlos a la plataforma **Oceanus**.

---

## 1. Exportar desde R

### PNG Estático (con ggplot2)
Ideal para gráficos tradicionales de alta resolución que no requieren interactividad.

```R
library(ggplot2)

# 1. Generar gráfico
p <- ggplot(data, aes(x=fecha, y=temperatura)) +
  geom_line(color="#0F6E56", size=1) +
  theme_minimal() +
  labs(title="Temperatura superficial del mar",
       x="Fecha", y="Temperatura (°C)")

# 2. Guardar en formato PNG
ggsave("temperatura.png", plot=p,
       width=12, height=6, dpi=300)
```

### HTML Interactivo (con plotly)
Permite a los usuarios de la plataforma hacer zoom, pasar el cursor sobre los datos y filtrar series en el propio navegador.

```R
library(plotly)

# 1. Convertir ggplot a plotly interactivo
p_interactive <- ggplotly(p)

# 2. Guardar como widget HTML auto-contenido
htmlwidgets::saveWidget(
  p_interactive,
  "temperatura_interactivo.html",
  selfcontained=TRUE
)
```

> [!IMPORTANT]
> **Seguridad de Scripts HTML**: El cargador HTML de Oceanus está fuertemente sanitizado mediante Bleach en el backend. Solo se permiten scripts cargados desde dominios aprobados:
> - `cdn.plot.ly`
> - `cdnjs.cloudflare.com`
> - `cdn.jsdelivr.net`
>
> Asegúrese de que sus widgets interactivos utilicen librerías estándar no-modificadas.

### Mapa Batimétrico (con ggOceanMaps)
Para visualizaciones geográficas y batimetría de alta fidelidad.

```R
library(ggOceanMaps)

# 1. Generar mapa batimétrico de la zona
basemap(limits=c(-75, -60, 15, 25)) +
  geom_point(data=sensores,
             aes(lon, lat, color=salinidad))
```

---

## 2. Subir a Oceanus desde R

Puede automatizar la ingesta de sus visualizaciones científicas a la base de datos de Oceanus mediante scripts de R utilizando la librería `httr2`.

```R
library(httr2)

subir_grafico <- function(archivo, titulo,
                          tags, token,
                          base_url) {
  request(paste0(base_url, "/api/v1/charts/upload")) |>
    req_auth_bearer_token(token) |>
    req_body_multipart(
      file = curl::form_file(archivo),
      title = titulo,
      tags = jsonlite::toJSON(tags),
      r_package = "ggOceanMaps"
    ) |>
    req_perform() |>
    resp_body_json()
}

# Ejemplo de uso:
# token <- "su_jwt_token_aqui"
# subir_grafico("temperatura.png", "Temperatura Glover Reef", c("temperatura", "caribe"), token, "https://oceanus.org")
```

---

## 3. Seguridad y Límites del Ingestionador

- **Límite de tamaño**: El backend rechaza cualquier gráfico que supere los **10MB** retornando un estado `413 Entity Too Large`.
- **Formatos permitidos**: Solo se aceptan los MIME types `image/png`, `image/svg+xml`, `text/html` y `application/pdf` (cualquier otro devuelve `415 Unsupported Media Type`).
- **Detección de duplicados**: Si sube un gráfico idéntico (mismo hash SHA256 dentro de su organización), el servidor no creará un registro nuevo; en su lugar, devolverá la metadata del gráfico existente inmediatamente con el encabezado de respuesta HTTP `X-Duplicate: true`.
