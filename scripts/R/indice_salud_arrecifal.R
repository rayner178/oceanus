# indice_salud_arrecifal.R - Índice de Salud Arrecifal (ISA) por Sitio y Región
# Programa MONITOREA de FUNDEMAR.

args <- commandArgs(trailingOnly = TRUE)
if (length(args) == 0) {
  stop("Error: Falta el archivo JSON de parámetros.")
}

library(jsonlite)
params <- fromJSON(args[1])

cat("Generando Índice de Salud Arrecifal:", params$titulo, "\n")

output_file <- params$output_file
formato <- params$formato

if (formato == "html_interactivo" || formato == "png") {
  library(ggplot2)
  
  df <- data.frame(
    Sitio = c("Bayahibe Coral", "Catalina Bajo", "Saona Norte", "Dominicus Reef"),
    ISA = c(4.2, 3.1, 1.8, 4.8) # ISA de 1.0 a 5.0 (Muy Pobre a Muy Bueno)
  )
  
  p <- ggplot(df, aes(x = Sitio, y = ISA, fill = ISA)) +
       geom_bar(stat = "identity", width = 0.5) +
       scale_fill_gradient(low = "#D9534F", high = "#0F6E56") +
       geom_hline(yintercept = 3.0, linetype = "dashed", color = "darkgray") +
       theme_minimal() +
       labs(title = paste("Índice de Salud Arrecifal Compuesto (1.0 - 5.0) -", params$titulo),
            x = "Sitio de Monitoreo", y = "Valor ISA") +
       ylim(0, 5)
            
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
  writeLines(c("%PDF-1.4", "% Compilado Rscript indice_salud_arrecifal.R", "%%EOF"), fileConn)
  close(fileConn)
}
