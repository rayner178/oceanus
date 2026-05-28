# report_campaña.R - Informe de Campaña de Sitio para FUNDEMAR MONITOREA
# Programa MONITOREA de FUNDEMAR. Financiado por el Gobierno de Francia.

args <- commandArgs(trailingOnly = TRUE)
if (length(args) == 0) {
  stop("Error: Falta el archivo JSON de parámetros. Uso: Rscript report_campaña.R <params.json>")
}

# Cargar parámetros
library(jsonlite)
params <- fromJSON(args[1])

cat("Generando informe de campaña:", params$titulo, "\n")
cat("Tipo de Reporte: Campaña de Sitio\n")

# Estructurar salida
output_file <- params$output_file
formato <- params$formato

if (formato == "html_interactivo") {
  # Generar mapa y gráficos interactivos con Plotly
  library(plotly)
  library(htmlwidgets)
  
  # Mock de datos de coral vivo e indicadores
  data <- data.frame(
    Categoria = c("Coral Vivo", "Mortalidad Reciente", "Mortalidad Antigua", "Macroalgas"),
    Porcentaje = c(28.4, 4.2, 12.8, 54.6)
  )
  
  p <- plot_ly(data, labels = ~Categoria, values = ~Porcentaje, type = 'pie',
               marker = list(colors = c('#0F6E56', '#D9534F', '#F0AD4E', '#5BC0DE'))) |>
       layout(title = paste("Composición de Cobertura -", params$titulo),
              margin = list(l = 50, r = 50, b = 50, t = 80))
  
  saveWidget(p, output_file, selfcontained = TRUE)
  cat("Reporte HTML interactivo generado en:", output_file, "\n")
  
} else if (formato == "png") {
  library(ggplot2)
  
  data <- data.frame(
    Sitio = c("Bayahibe A", "Bayahibe B", "Punta Cana A"),
    Cobertura = c(32.4, 24.1, 15.6)
  )
  
  p <- ggplot(data, aes(x = Sitio, y = Cobertura)) +
       geom_bar(stat = "identity", fill = "#0F6E56", width = 0.6) +
       theme_minimal() +
       labs(title = paste("Cobertura de Coral Vivo (%) -", params$titulo),
            x = "Sitio de Monitoreo", y = "Cobertura (%)")
            
  ggsave(output_file, plot = p, width = 8, height = 5, dpi = 300)
  cat("Reporte PNG generado en:", output_file, "\n")
  
} else {
  # PDF Mock/Compilación
  cat("Compilando PDF con knitr...\n")
  # Simple PDF output (normally via knitr / rmarkdown::render)
  fileConn <- file(output_file)
  writeLines(c("%PDF-1.4", "% Compilado Rscript report_campaña.R", "%%EOF"), fileConn)
  close(fileConn)
}
