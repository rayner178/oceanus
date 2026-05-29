'use client'

import { useState, useEffect, useCallback } from 'react'
import Link from 'next/link'
import { useDropzone } from 'react-dropzone'
import EmptyState from '@/components/ui/EmptyState'
import ErrorState from '@/components/ui/ErrorState'
import { 
  LineChart, 
  Upload, 
  FileCode, 
  Filter, 
  Plus, 
  X, 
  Loader2, 
  Tag, 
  ExternalLink,
  Trash2
} from 'lucide-react'

interface Chart {
  id: string
  title: string
  description: string | null
  chart_type: 'png' | 'svg' | 'html' | 'pdf' | string
  storage_url: string
  tags: string[]
  dataset_id: string | null
  r_package: string | null
  is_interactive: boolean
  created_at: string
  uploaded_by?: string
}

interface Dataset {
  id: string
  name: string
}

export default function ScientificChartsPage() {
  const [charts, setCharts] = useState<Chart[]>([])
  const [datasets, setDatasets] = useState<Dataset[]>([])
  const [currentUser, setCurrentUser] = useState<{ id: string; roles: string[] } | null>(null)

  // Filters
  const [filterType, setFilterType] = useState<string>('all')
  const [filterTag, setFilterTag] = useState<string>('all')
  
  // UI states
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)
  
  // Modal states
  const [showUploadModal, setShowUploadModal] = useState<boolean>(false)
  const [selectedChart, setSelectedChart] = useState<Chart | null>(null)

  // Upload form states
  const [uploading, setUploading] = useState<boolean>(false)
  const [formTitle, setFormTitle] = useState<string>('')
  const [formDescription, setFormDescription] = useState<string>('')
  const [formRPackage, setFormRPackage] = useState<string>('ggplot2')
  const [formDatasetId, setFormDatasetId] = useState<string>('')
  const [formTags, setFormTags] = useState<string>('')
  const [uploadFile, setUploadFile] = useState<File | null>(null)
  const [uploadError, setUploadError] = useState<string | null>(null)

  // Load datasets for upload form
  useEffect(() => {
    async function loadDatasets() {
      try {
        const res = await fetch('/api/datasets')
        if (res.ok) {
          const data = await res.json()
          setDatasets(data || [])
        }
      } catch (err) {
        console.error('Error loading datasets:', err)
      }
    }
    
    async function loadCurrentUser() {
      try {
        const res = await fetch('/api/auth/me')
        if (res.ok) {
          const data = await res.json()
          setCurrentUser(data)
        }
      } catch (err) {
        console.error('Error loading current user:', err)
      }
    }

    loadDatasets()
    loadCurrentUser()
  }, [])

  // Load charts list
  const loadChartsList = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch('/api/charts')
      if (!res.ok) throw new Error('Error al cargar la galería de gráficos.')
      const data = await res.json()
      setCharts(data || [])
    } catch (err: any) {
      setError(err.message || 'Error de conexión.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadChartsList()
  }, [])

  // Delete chart handler
  const handleDeleteChart = async (chartId: string) => {
    if (!confirm('¿Estás completamente seguro de que deseas eliminar este gráfico? Esta acción no se puede deshacer.')) return
    
    try {
      const res = await fetch(`/api/charts/${chartId}`, {
        method: 'DELETE'
      })
      
      if (!res.ok) {
        const errData = await res.json().catch(() => ({ error: 'Error al eliminar el gráfico.' }))
        throw new Error(errData.error || 'Fallo al eliminar.')
      }
      
      alert('Gráfico eliminado con éxito.')
      await loadChartsList()
    } catch (err: any) {
      alert(err.message || 'Error al intentar eliminar.')
    }
  }

  // Dropzone file selection
  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      setUploadFile(acceptedFiles[0])
      setUploadError(null)
      // Auto-set title from file name if empty
      if (!formTitle) {
        const nameWithoutExt = acceptedFiles[0].name.split('.').slice(0, -1).join('.')
        setFormTitle(nameWithoutExt)
      }
    }
  }, [formTitle])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    multiple: false,
    accept: {
      'image/png': ['.png'],
      'image/svg+xml': ['.svg'],
      'text/html': ['.html'],
      'application/pdf': ['.pdf']
    }
  })

  // Submit chart upload
  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!uploadFile) {
      setUploadError('Por favor selecciona un archivo de gráfico.')
      return
    }

    setUploading(true)
    setUploadError(null)
    try {
      const formData = new FormData()
      formData.append('title', formTitle)
      formData.append('description', formDescription)
      formData.append('r_package', formRPackage)
      if (formDatasetId) formData.append('dataset_id', formDatasetId)
      
      // Parse comma separated tags to list
      const parsedTags = formTags.split(',').map(t => t.trim()).filter(t => t)
      formData.append('tags', JSON.stringify(parsedTags))
      formData.append('file', uploadFile)

      const response = await fetch('/api/charts', {
        method: 'POST',
        body: formData
      })

      if (!response.ok) {
        const errData = await response.json().catch(() => ({ error: 'Error al subir el gráfico.' }))
        throw new Error(errData.error || 'Fallo en la subida.')
      }

      // Success cleanup
      setShowUploadModal(false)
      setFormTitle('')
      setFormDescription('')
      setFormTags('')
      setFormDatasetId('')
      setUploadFile(null)
      
      // Reload list
      await loadChartsList()
    } catch (err: any) {
      setUploadError(err.message || 'Error durante la subida.')
    } finally {
      setUploading(false)
    }
  }

  // Get unique tags across all charts for filter
  const allTags = Array.from(new Set(charts.flatMap(c => c.tags || [])))

  // Filter charts
  const filteredCharts = charts.filter(chart => {
    if (filterType !== 'all' && chart.chart_type.toLowerCase() !== filterType.toLowerCase()) {
      return false
    }
    if (filterTag !== 'all' && !(chart.tags || []).includes(filterTag)) {
      return false
    }
    return true
  })

  // R code snippet guide for EmptyState
  const rSnippet = `
# Genera y exporta gráficos de R a la plataforma
library(ggplot2)
library(plotly)

# 1. Gráfico estático (PNG / SVG)
p <- ggplot(mtcars, aes(wt, mpg)) + geom_point(color="#0F6E56")
ggsave("plot.png", plot = p, width = 6, height = 4, dpi = 300)

# 2. Gráfico interactivo (HTML)
htmlwidgets::saveWidget(ggplotly(p), "plot.html")
  `.trim()

  return (
    <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB] flex flex-col">
      {/* Title Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-bold text-gray-900 leading-none">Gráficos Científicos</h1>
          <p className="text-xs text-gray-400 font-semibold mt-1">Biblioteca y análisis visual integrado desde R y ggplot2</p>
        </div>
        
        <div className="flex items-center gap-3">
          <Link
            href="/charts/r-reports"
            className="inline-flex items-center gap-2 px-4 py-2.5 text-xs font-bold text-[#0F6E56] bg-[#0F6E56]/5 hover:bg-[#0F6E56]/10 border border-[#0F6E56]/20 rounded-lg transition-colors shadow-sm cursor-pointer"
          >
            <FileCode className="w-4 h-4" />
            Generador de Reportes R
          </Link>
          
          <button
            onClick={() => setShowUploadModal(true)}
            className="inline-flex items-center gap-2 px-4 py-2.5 text-xs font-bold text-white bg-[#0F6E56] hover:bg-[#0c5744] active:bg-[#094132] rounded-lg transition-colors shadow-sm cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            Subir Gráfico R
          </button>
        </div>
      </div>

      {/* Filter Bar */}
      {charts.length > 0 && (
        <div className="bg-white p-5 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.03)] border border-gray-100/60 mb-8 flex flex-col sm:flex-row gap-4">
          <div className="flex-1 sm:max-w-xs">
            <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5 flex items-center gap-1.5">
              <Filter className="w-3 h-3 text-gray-400" />
              Tipo de Gráfico
            </label>
            <select
              value={filterType}
              onChange={(e) => setFilterType(e.target.value)}
              className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
            >
              <option value="all">Todos los tipos</option>
              <option value="png">Imágenes estáticas (PNG)</option>
              <option value="svg">Vectoriales (SVG)</option>
              <option value="html">Interactivos (HTML / Plotly)</option>
              <option value="pdf">Documentos científicos (PDF)</option>
            </select>
          </div>

          <div className="flex-1 sm:max-w-xs">
            <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5 flex items-center gap-1.5">
              <Tag className="w-3 h-3 text-gray-400" />
              Filtrar por Etiqueta
            </label>
            <select
              value={filterTag}
              onChange={(e) => setFilterTag(e.target.value)}
              className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
            >
              <option value="all">Todas las etiquetas</option>
              {allTags.map(tag => (
                <option key={tag} value={tag}>{tag}</option>
              ))}
            </select>
          </div>
        </div>
      )}

      {/* Main Display Area */}
      {error ? (
        <ErrorState message={error} onRetry={loadChartsList} />
      ) : loading && charts.length === 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 animate-pulse">
          {Array.from({ length: 3 }).map((_, idx) => (
            <div key={idx} className="bg-white rounded-xl border border-gray-100 p-5 h-64 flex flex-col justify-between">
              <div className="h-4 bg-gray-100 rounded w-24 mb-2"></div>
              <div className="h-32 bg-gray-50 rounded w-full"></div>
              <div className="h-4 bg-gray-100 rounded w-16 mt-2"></div>
            </div>
          ))}
        </div>
      ) : charts.length === 0 ? (
        <EmptyState
          title="No hay gráficos registrados"
          description="Sube gráficos generados desde R (.PNG, .SVG, .HTML, .PDF) para compartirlos con el equipo científico."
          action={
            <div className="text-left bg-gray-50 border border-gray-200 rounded-xl p-5 max-w-lg mx-auto overflow-x-auto shadow-inner">
              <span className="text-[10px] text-gray-400 font-bold uppercase tracking-wider block mb-2">Instrucciones R</span>
              <pre className="text-[10px] text-slate-700 font-mono leading-relaxed select-all">
                {rSnippet}
              </pre>
            </div>
          }
        />
      ) : filteredCharts.length === 0 ? (
        <EmptyState 
          title="Sin resultados" 
          description="Ningún gráfico coincide con los filtros aplicados." 
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {filteredCharts.map(chart => (
            <div 
              key={chart.id}
              onClick={() => setSelectedChart(chart)}
              className="bg-white rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.03)] hover:shadow-[0_8px_24px_rgba(0,0,0,0.05)] border border-gray-100 overflow-hidden flex flex-col justify-between cursor-pointer transition-all duration-200 h-72"
            >
              {/* Chart Thumbnail preview based on type */}
              <div className="bg-gray-50/50 flex-1 flex items-center justify-center p-4 border-b border-gray-100/50 overflow-hidden">
                {chart.chart_type === 'png' || chart.chart_type === 'svg' ? (
                  <img 
                    src={chart.storage_url} 
                    alt={chart.title} 
                    className="max-h-full max-w-full object-contain rounded"
                  />
                ) : (
                  <div className="flex flex-col items-center text-gray-400 gap-2">
                    <FileCode className="w-10 h-10 stroke-[1.2]" />
                    <span className="text-[10px] font-bold uppercase tracking-wider">
                      Interactive {chart.chart_type}
                    </span>
                  </div>
                )}
              </div>

              {/* Title & Info */}
              <div className="p-4">
                <div className="flex justify-between items-start gap-2">
                  <h3 className="text-xs font-bold text-gray-800 line-clamp-1">{chart.title}</h3>
                  <div className="flex items-center gap-1.5 shrink-0">
                    <span className="text-[9px] font-bold px-1.5 py-0.5 rounded uppercase border border-[#0F6E56]/20 bg-[#0F6E56]/5 text-[#0F6E56]">
                      {chart.chart_type}
                    </span>
                    {currentUser && (currentUser.roles?.includes('admin') || currentUser.roles?.includes('superadmin') || chart.uploaded_by === currentUser.id) && (
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeleteChart(chart.id);
                        }}
                        className="p-1 text-rose-600 hover:bg-rose-50 border border-transparent hover:border-rose-100 rounded transition-colors"
                        title="Eliminar gráfico"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                </div>
                
                {chart.r_package && (
                  <span className="text-[9px] text-gray-400 font-semibold block mt-1.5">
                    Paquete: <span className="text-gray-600">{chart.r_package}</span>
                  </span>
                )}

                {/* Tags */}
                {chart.tags?.length > 0 && (
                  <div className="flex flex-wrap gap-1 mt-2.5">
                    {chart.tags.slice(0, 3).map(tag => (
                      <span key={tag} className="text-[9px] bg-gray-50 text-gray-500 font-semibold px-2 py-0.5 rounded border border-gray-100">
                        {tag}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* 1. Upload Modal */}
      {showUploadModal && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-50 animate-in fade-in duration-200">
          <div className="bg-white rounded-[12px] shadow-2xl w-full max-w-lg p-6 flex flex-col gap-5 max-h-[90vh] overflow-y-auto animate-in zoom-in-95 duration-200">
            <div className="flex justify-between items-center border-b border-gray-100 pb-3">
              <h3 className="text-sm font-bold text-gray-800 uppercase tracking-wider flex items-center gap-2">
                <Plus className="w-4 h-4 text-[#0F6E56]" />
                Registrar Gráfico de R
              </h3>
              <button 
                onClick={() => setShowUploadModal(false)}
                className="p-1 hover:bg-gray-100 rounded-lg text-gray-400 hover:text-gray-600 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleUploadSubmit} className="space-y-4">
              {uploadError && (
                <div className="bg-rose-50 border border-rose-100 rounded-lg p-3 text-xs text-rose-600 font-medium">
                  {uploadError}
                </div>
              )}

              {/* Title input */}
              <div>
                <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                  Título del Gráfico
                </label>
                <input
                  type="text"
                  required
                  value={formTitle}
                  onChange={(e) => setFormTitle(e.target.value)}
                  placeholder="ej: Monitoreo de Temperatura de Coral"
                  className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
                />
              </div>

              {/* Description input */}
              <div>
                <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                  Descripción
                </label>
                <textarea
                  value={formDescription}
                  onChange={(e) => setFormDescription(e.target.value)}
                  placeholder="ej: Análisis estacional mediante regresión spline..."
                  rows={2}
                  className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                {/* R Package */}
                <div>
                  <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                    Paquete de R
                  </label>
                  <select
                    value={formRPackage}
                    onChange={(e) => setFormRPackage(e.target.value)}
                    className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
                  >
                    <option value="ggplot2">ggplot2</option>
                    <option value="plotly">plotly</option>
                    <option value="ggOceanMaps">ggOceanMaps</option>
                    <option value="leaflet">leaflet</option>
                    <option value="dygraphs">dygraphs</option>
                    <option value="highcharter">highcharter</option>
                  </select>
                </div>

                {/* Associated Dataset */}
                <div>
                  <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                    Dataset Asociado
                  </label>
                  <select
                    value={formDatasetId}
                    onChange={(e) => setFormDatasetId(e.target.value)}
                    className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
                  >
                    <option value="">Ninguno</option>
                    {datasets.map(ds => (
                      <option key={ds.id} value={ds.id}>{ds.name}</option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Tags */}
              <div>
                <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                  Etiquetas (Separadas por coma)
                </label>
                <input
                  type="text"
                  value={formTags}
                  onChange={(e) => setFormTags(e.target.value)}
                  placeholder="ej: temperatura, arrecife, prediccion"
                  className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
                />
              </div>

              {/* Drag and drop file select */}
              <div 
                {...getRootProps()} 
                className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-all ${
                  isDragActive 
                    ? 'border-[#0F6E56] bg-[#0F6E56]/5' 
                    : 'border-gray-200 hover:border-gray-300 bg-gray-50/50'
                }`}
              >
                <input {...getInputProps()} />
                <Upload className="w-6 h-6 mx-auto mb-2 text-gray-400" />
                <span className="text-xs font-bold text-gray-800">
                  {uploadFile ? `Archivo: ${uploadFile.name}` : 'Arrastra o selecciona tu archivo de gráfico'}
                </span>
                <span className="text-[9px] text-gray-400 block mt-1">Soporta .PNG, .SVG, .HTML, .PDF</span>
              </div>

              <div className="flex gap-3 justify-end pt-3 border-t border-gray-100">
                <button
                  type="button"
                  onClick={() => setShowUploadModal(false)}
                  className="px-4 py-2 text-xs font-bold text-gray-500 hover:bg-gray-50 active:bg-gray-100 rounded-lg border border-gray-200 cursor-pointer"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={uploading}
                  className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-bold text-white bg-[#0F6E56] hover:bg-[#0c5744] rounded-lg shadow-sm disabled:opacity-50 cursor-pointer"
                >
                  {uploading && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                  Subir Gráfico
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 2. Detail Preview Modal */}
      {selectedChart && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50 animate-in fade-in duration-200">
          <div className="bg-white rounded-[12px] shadow-2xl w-full max-w-4xl p-6 flex flex-col gap-4 h-[85vh] animate-in zoom-in-95 duration-200">
            <div className="flex justify-between items-center border-b border-gray-100 pb-3">
              <div>
                <h3 className="text-sm font-bold text-gray-800 uppercase tracking-wider">{selectedChart.title}</h3>
                <p className="text-[10px] text-gray-400 font-semibold mt-1">
                  Cargado el {new Date(selectedChart.created_at).toLocaleDateString('es-ES')}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <a 
                  href={selectedChart.storage_url} 
                  target="_blank" 
                  rel="noopener noreferrer"
                  className="p-2 border border-gray-200 hover:bg-gray-50 rounded-lg text-gray-500 hover:text-[#0F6E56] transition-colors cursor-pointer"
                  title="Abrir en pestaña nueva"
                >
                  <ExternalLink className="w-4 h-4" />
                </a>
                <button 
                  onClick={() => setSelectedChart(null)}
                  className="p-1.5 hover:bg-gray-100 rounded-lg text-gray-400 hover:text-gray-600 cursor-pointer"
                >
                  <X className="w-4.5 h-4.5" />
                </button>
              </div>
            </div>

            {/* Main Preview Container */}
            <div className="flex-1 min-h-0 bg-gray-50 border border-gray-100 rounded-xl overflow-hidden relative">
              {selectedChart.chart_type === 'png' || selectedChart.chart_type === 'svg' ? (
                <div className="w-full h-full flex items-center justify-center p-6">
                  <img 
                    src={selectedChart.storage_url} 
                    alt={selectedChart.title} 
                    className="max-h-full max-w-full object-contain"
                  />
                </div>
              ) : selectedChart.chart_type === 'html' ? (
                // Sandboxed iframe without allow-same-origin for top security
                <iframe 
                  src={selectedChart.storage_url} 
                  sandbox="allow-scripts" 
                  className="w-full h-full border-none"
                  title={selectedChart.title}
                />
              ) : selectedChart.chart_type === 'pdf' ? (
                <iframe 
                  src={selectedChart.storage_url} 
                  className="w-full h-full border-none"
                  title={selectedChart.title}
                />
              ) : (
                <div className="absolute inset-0 flex items-center justify-center text-gray-400">
                  Formato de previsualización no soportado.
                </div>
              )}
            </div>

            {/* Description & tags */}
            {selectedChart.description && (
              <p className="text-xs text-gray-600 font-medium leading-relaxed bg-gray-50 p-3 rounded-lg border border-gray-100">
                {selectedChart.description}
              </p>
            )}
          </div>
        </div>
      )}
    </main>
  )
}
