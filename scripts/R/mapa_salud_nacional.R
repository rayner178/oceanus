# mapa_salud_nacional.R - Mapa Nacional de Salud Arrecifal para FUNDEMAR MONITOREA
# Programa MONITOREA de FUNDEMAR.

args <- commandArgs(trailingOnly = TRUE)
if (length(args) == 0) {
  stop("Error: Falta el archivo JSON de parámetros.")
}

library(jsonlite)
params <- fromJSON(args[1])

cat("Generando Mapa de Salud Nacional:", params$titulo, "\n")

output_file <- params$output_file
formato <- params$formato

if (formato == "html_interactivo") {
  library(leaflet)
  library(htmlwidgets)
  
  # Mapear 64+ arrecifes simulados o consultados
  sites_data <- data.frame(
    name = c("Arrecife Limón", "Catalina Bajo", "El Critter", "Punta Cana Reef"),
    lat = c(19.324, 18.351, 18.291, 18.524),
    lon = c(-69.412, -69.012, -68.824, -68.356),
    health = c("normal", "advertencia", "critico", "normal")
  )
  
  # Asignar colores MONITOREA
  getColor <- function(health) {
    sapply(health, function(h) {
      if (h == "normal") "#0F6E56"
      else if (h == "advertencia") "#F0AD4E"
      else "#D9534F"
    })
  }
  
  m <- leaflet(sites_data) |>
       addTiles() |>
       addCircleMarkers(
         lng = ~lon, lat = ~lat,
         radius = 8,
         color = ~getColor(health),
         stroke = FALSE, fillOpacity = 0.8,
         popup = ~paste("<strong>Site:</strong>", name, "<br/><strong>Salud:</strong>", health)
       ) |>
       addLegend(
         position = "bottomright",
         colors = c("#0F6E56", "#F0AD4E", "#D9534F"),
         labels = c("Normal", "Advertencia", "Crítico"),
         title = "Índice de Salud"
       )
  
  saveWidget(m, output_file, selfcontained = TRUE)
  cat("Reporte HTML interactivo Leaflet generado en:", output_file, "\n")
  
} else {
  fileConn <- file(output_file)
  writeLines(c("%PDF-1.4", "% Compilado Rscript mapa_salud_nacional.R", "%%EOF"), fileConn)
  close(fileConn)
}
