# dashboard_carbono_azul.R - Stock de Carbono Azul en Manglares y Pastos Marinos
# Programa MONITOREA de FUNDEMAR.

args <- commandArgs(trailingOnly = TRUE)
if (length(args) == 0) {
  stop("Error: Falta el archivo JSON de parámetros.")
}

library(jsonlite)
params <- fromJSON(args[1])

cat("Generando Dashboard de Carbono Azul:", params$titulo, "\n")

output_file <- params$output_file
formato <- params$formato

if (formato == "html_interactivo" || formato == "png") {
  library(ggplot2)
  
  df <- data.frame(
    Sitio = c("Estero Hondo", "Bajo Yuna", "Samaná Manglar", "Bayahibe Pasto"),
    Tipo = c("Manglar", "Manglar", "Manglar", "Pasto Marino"),
    Stock = c(245.2, 312.4, 189.6, 84.2)
  )
  
  p <- ggplot(df, aes(x = Sitio, y = Stock, fill = Tipo)) +
       geom_bar(stat = "identity", width = 0.6) +
       scale_fill_manual(values = c("Manglar" = "#0F6E56", "Pasto Marino" = "#5BC0DE")) +
       theme_minimal() +
       labs(title = paste("Estimación de Stock de Carbono Orgánico (tC/km²) -", params$titulo),
            x = "Sitio de Monitoreo", y = "Stock de Carbono (tC/km²)", fill = "Ecosistema")
            
  if (formato == "html_interactivo") {
    library(plotly)
    library(htmlwidgets)
    p_int <- ggplotly(p)
    saveWidget(p_int, output_file, selfcontained = TRUE)
  } else {
    ggsave(output_file, plot = p, width = 9, height = 5, dpi = 300)
  }
  
} else {
  fileConn <- file(output_file)
  writeLines(c("%PDF-1.4", "% Compilado Rscript dashboard_carbono_azul.R", "%%EOF"), fileConn)
  close(fileConn)
}
