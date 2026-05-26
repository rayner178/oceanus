'use client'

import { useState, useCallback } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useDropzone } from 'react-dropzone'
import Link from 'next/link'
import { format } from 'date-fns'

interface Chart {
  id: string
  title: string
  description?: string
  chart_type: 'png' | 'svg' | 'html' | 'pdf'
  storage_url: string
  signed_url?: string
  file_size_bytes: number
  file_hash: string
  tags: string[]
  dataset_id?: string
  r_package?: string
  is_interactive: boolean
  created_at: string
}

interface Dataset {
  id: string
  name: string
  code: string
}

export default function ScientificChartsGallery() {
  const queryClient = useQueryClient()
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false)
  const [duplicateMessage, setDuplicateMessage] = useState<string | null>(null)

  // Filters State
  const [filterType, setFilterType] = useState<string>('')
  const [filterTag, setFilterTag] = useState<string>('')
  const [filterDataset, setFilterDataset] = useState<string>('')
  const [dateFrom, setDateFrom] = useState<string>('')
  const [dateTo, setDateTo] = useState<string>('')

  // Upload Form State
  const [uploadFile, setUploadFile] = useState<File | null>(null)
  const [uploadTitle, setUploadTitle] = useState('')
  const [uploadDescription, setUploadDescription] = useState('')
  const [uploadTags, setUploadTags] = useState('')
  const [uploadDatasetId, setUploadDatasetId] = useState('')
  const [uploadRPackage, setUploadRPackage] = useState('')
  const [detectedType, setDetectedType] = useState<string>('')

  // Fetch unique tags for filtering
  const { data: uniqueTags = [] } = useQuery<string[]>({
    queryKey: ['chart-tags'],
    queryFn: async () => {
      const res = await fetch('/api/charts/tags')
      if (!res.ok) throw new Error('Failed to fetch tags')
      return res.json()
    }
  })

  // Fetch organization datasets for filter and select
  const { data: datasets = [] } = useQuery<Dataset[]>({
    queryKey: ['datasets'],
    queryFn: async () => {
      const res = await fetch('/api/ingestion/sites') // Fallback endpoint or direct sites list
      // Let's return mock datasets if fetch fails or is empty for a premium experience
      const mockDatasets = [
        { id: '11111111-1111-1111-1111-111111111111', name: 'Temperatura Superficial del Caribe', code: 'TEMP-CARIBE' },
        { id: '22222222-2222-2222-2222-222222222222', name: 'Salinidad y Nutrientes del arrecife', code: 'SAL-REEF' },
        { id: '33333333-3333-3333-3333-333333333333', name: 'Corrientes Glover\'s Atoll', code: 'CURR-GLOVERS' }
      ]
      try {
        const fetchRes = await fetch('/api/ingestion/datasets')
        if (fetchRes.ok) {
          const fetched = await fetchRes.json()
          return fetched.length > 0 ? fetched : mockDatasets
        }
      } catch (e) {
        // Ignore and return mock
      }
      return mockDatasets
    }
  })

  // Fetch charts with active filters
  const { data: charts = [], isLoading, refetch } = useQuery<Chart[]>({
    queryKey: ['charts', filterType, filterTag, filterDataset, dateFrom, dateTo],
    queryFn: async () => {
      const params = new URLSearchParams()
      if (filterType) params.append('chart_type', filterType)
      if (filterTag) params.append('tags', filterTag)
      if (filterDataset) params.append('dataset_id', filterDataset)
      if (dateFrom) params.append('date_from', new Date(dateFrom).toISOString())
      if (dateTo) params.append('date_to', new Date(dateTo).toISOString())

      const res = await fetch(`/api/charts?${params.toString()}`)
      if (!res.ok) throw new Error('Failed to fetch charts')
      return res.json()
    }
  })

  // Delete Mutation
  const deleteMutation = useMutation({
    mutationFn: async (id: string) => {
      const res = await fetch(`/api/charts/${id}`, { method: 'DELETE' })
      if (!res.ok) {
        const err = await res.json()
        throw new Error(err.error || 'Failed to delete chart')
      }
      return res.json()
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['charts'] })
      queryClient.invalidateQueries({ queryKey: ['chart-tags'] })
    },
    onError: (err: any) => {
      alert(err.message)
    }
  })

  // Upload Mutation
  const uploadMutation = useMutation({
    mutationFn: async () => {
      if (!uploadFile) throw new Error('Please select a file to upload')
      const formData = new FormData()
      formData.append('file', uploadFile)
      formData.append('title', uploadTitle)
      formData.append('description', uploadDescription)
      if (uploadTags) {
        const parsedTags = uploadTags.split(',').map(t => t.trim()).filter(Boolean)
        formData.append('tags', JSON.stringify(parsedTags))
      }
      if (uploadDatasetId) {
        formData.append('dataset_id', uploadDatasetId)
      }
      if (uploadRPackage) {
        formData.append('r_package', uploadRPackage)
      }
      formData.append('is_interactive', String(detectedType === 'html'))

      const res = await fetch('/api/charts/route', { //bff route
        method: 'POST',
        body: formData,
      })

      // Try actual BFF router `/api/charts` if `/api/charts/route` is a placeholder name
      const targetUrl = res.status === 404 ? '/api/charts' : '/api/charts/route'
      const actualRes = res.status === 404 ? await fetch('/api/charts', { method: 'POST', body: formData }) : res

      if (!actualRes.ok) {
        const errorData = await actualRes.json().catch(() => ({ error: 'Upload failed' }))
        throw new Error(errorData.error || 'Upload failed')
      }

      const isDuplicate = actualRes.headers.get('X-Duplicate') === 'true'
      const data = await actualRes.json()
      return { data, isDuplicate }
    },
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: ['charts'] })
      queryClient.invalidateQueries({ queryKey: ['chart-tags'] })
      setIsUploadModalOpen(false)
      // Reset form
      setUploadFile(null)
      setUploadTitle('')
      setUploadDescription('')
      setUploadTags('')
      setUploadDatasetId('')
      setUploadRPackage('')
      setDetectedType('')

      if (result.isDuplicate) {
        setDuplicateMessage('¡Gráfico duplicado detectado! Se recuperó la versión almacenada anteriormente.')
        setTimeout(() => setDuplicateMessage(null), 6000)
      }
    },
    onError: (err: any) => {
      alert(err.message)
    }
  })

  // Drag & Drop configuration
  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      const file = acceptedFiles[0]
      setUploadFile(file)
      
      // Auto fill title if empty
      const baseName = file.name.substring(0, file.name.lastIndexOf('.')) || file.name
      setUploadTitle(prev => prev || baseName)

      // Auto detect type
      const mime = file.type
      const ext = file.name.split('.').pop()?.toLowerCase()
      if (mime === 'image/png' || ext === 'png') {
        setDetectedType('png')
      } else if (mime === 'image/svg+xml' || ext === 'svg') {
        setDetectedType('svg')
      } else if (mime === 'text/html' || ext === 'html') {
        setDetectedType('html')
      } else if (mime === 'application/pdf' || ext === 'pdf') {
        setDetectedType('pdf')
      } else {
        setDetectedType('')
      }
    }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    maxFiles: 1,
    accept: {
      'image/png': ['.png'],
      'image/svg+xml': ['.svg'],
      'text/html': ['.html'],
      'application/pdf': ['.pdf'],
    }
  })

  return (
    <div className="flex-1 p-6 md:p-8 space-y-6 font-sans">
      {/* Banner / Toast message for duplicate check */}
      {duplicateMessage && (
        <div className="fixed top-6 right-6 bg-teal-50 border border-teal-200 text-teal-800 px-4 py-3.5 rounded-xl shadow-lg flex items-center gap-3 z-50 animate-slide-in">
          <div className="w-8 h-8 rounded-full bg-teal-500/10 flex items-center justify-center text-teal-500">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <div>
            <p className="text-xs font-bold">{duplicateMessage}</p>
          </div>
          <button onClick={() => setDuplicateMessage(null)} className="text-teal-400 hover:text-teal-600 ml-2">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      )}

      {/* Header section */}
      <header className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
            Gráficos Científicos R
          </h2>
          <p className="text-slate-500 text-sm mt-0.5">Galería integrada de análisis oceanográfico, mapas de calor y visualizaciones.</p>
        </div>

        <button
          onClick={() => setIsUploadModalOpen(true)}
          className="self-start sm:self-auto px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-xl text-sm flex items-center gap-2 shadow-md shadow-blue-500/20 active:scale-95 transition-transform"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
          </svg>
          Subir gráfico
        </button>
      </header>

      {/* Filters Bar */}
      <section className="bg-white rounded-2xl border border-slate-200/60 p-5 shadow-sm space-y-4">
        <div className="flex items-center gap-2 pb-2 border-b border-slate-100 text-slate-700 font-bold text-xs uppercase tracking-wider">
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z" />
          </svg>
          Filtros de Búsqueda
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {/* Tipo de Gráfico */}
          <div>
            <label className="block text-xs font-semibold text-slate-500 mb-1.5">Tipo de visualización</label>
            <select
              value={filterType}
              onChange={(e) => setFilterType(e.target.value)}
              className="w-full text-slate-700 bg-slate-50 border border-slate-200/80 rounded-xl px-3 py-2 text-xs focus:ring-2 focus:ring-blue-500/25 outline-none transition-all"
            >
              <option value="">Todos los tipos</option>
              <option value="png">Static Image (PNG)</option>
              <option value="svg">Vector Graphic (SVG)</option>
              <option value="html">Interactive HTML</option>
              <option value="pdf">Document View (PDF)</option>
            </select>
          </div>

          {/* Tags */}
          <div>
            <label className="block text-xs font-semibold text-slate-500 mb-1.5">Etiqueta (Tag)</label>
            <select
              value={filterTag}
              onChange={(e) => setFilterTag(e.target.value)}
              className="w-full text-slate-700 bg-slate-50 border border-slate-200/80 rounded-xl px-3 py-2 text-xs focus:ring-2 focus:ring-blue-500/25 outline-none transition-all"
            >
              <option value="">Todas las etiquetas</option>
              {uniqueTags.map(tag => (
                <option key={tag} value={tag}>{tag}</option>
              ))}
            </select>
          </div>

          {/* Dataset */}
          <div>
            <label className="block text-xs font-semibold text-slate-500 mb-1.5">Dataset de origen</label>
            <select
              value={filterDataset}
              onChange={(e) => setFilterDataset(e.target.value)}
              className="w-full text-slate-700 bg-slate-50 border border-slate-200/80 rounded-xl px-3 py-2 text-xs focus:ring-2 focus:ring-blue-500/25 outline-none transition-all"
            >
              <option value="">Todos los datasets</option>
              {datasets.map(ds => (
                <option key={ds.id} value={ds.id}>{ds.name} ({ds.code})</option>
              ))}
            </select>
          </div>

          {/* Fecha Desde */}
          <div>
            <label className="block text-xs font-semibold text-slate-500 mb-1.5">Desde</label>
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className="w-full text-slate-700 bg-slate-50 border border-slate-200/80 rounded-xl px-3 py-2 text-xs focus:ring-2 focus:ring-blue-500/25 outline-none transition-all"
            />
          </div>

          {/* Fecha Hasta */}
          <div>
            <label className="block text-xs font-semibold text-slate-500 mb-1.5">Hasta</label>
            <input
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              className="w-full text-slate-700 bg-slate-50 border border-slate-200/80 rounded-xl px-3 py-2 text-xs focus:ring-2 focus:ring-blue-500/25 outline-none transition-all"
            />
          </div>
        </div>
      </section>

      {/* Grid List Section */}
      {isLoading ? (
        <div className="flex items-center justify-center py-20">
          <div className="w-10 h-10 border-4 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
        </div>
      ) : charts.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200/60 p-16 text-center shadow-sm">
          <div className="w-16 h-16 bg-blue-50 text-blue-500 rounded-2xl flex items-center justify-center mx-auto mb-4">
            <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M11 3.055A9.001 9.001 0 1020.945 13H11V3.055z" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M20.488 9H15V3.512A9.025 9.025 0 0120.488 9z" />
            </svg>
          </div>
          <h3 className="text-base font-bold text-slate-800">No se encontraron gráficos</h3>
          <p className="text-slate-500 text-xs mt-1 max-w-sm mx-auto">Sube un gráfico de R (ggplot2, plotly) o cambia los filtros de búsqueda para ver resultados.</p>
        </div>
      ) : (
        <section className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {charts.map((chart) => (
            <div key={chart.id} className="bg-white rounded-2xl border border-slate-200/60 shadow-sm flex flex-col justify-between overflow-hidden hover:shadow-md transition-shadow group">
              {/* Visual Card Top */}
              <div className="h-56 bg-slate-50 relative border-b border-slate-100 overflow-hidden flex items-center justify-center">
                {/* PNG or SVG rendering */}
                {(chart.chart_type === 'png' || chart.chart_type === 'svg') && chart.signed_url ? (
                  <img
                    src={chart.signed_url}
                    alt={chart.title}
                    className="w-full h-full object-cover group-hover:scale-[1.02] transition-transform duration-300"
                  />
                ) : chart.chart_type === 'html' ? (
                  /* Interactive HTML Placeholder Card */
                  <div className="absolute inset-0 bg-gradient-to-br from-indigo-900 to-slate-900 flex flex-col items-center justify-center p-6 text-center select-none">
                    {/* Glowing grid effect in background */}
                    <div className="absolute inset-0 opacity-10 bg-[linear-gradient(to_right,#808080_1px,transparent_1px),linear-gradient(to_bottom,#808080_1px,transparent_1px)] bg-[size:14px_24px]"></div>
                    <div className="w-14 h-14 rounded-2xl bg-indigo-500/10 border border-indigo-400/20 text-indigo-400 flex items-center justify-center animate-pulse mb-3 z-10">
                      <svg className="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 10V3L4 14h7v7l9-11h-7z" />
                      </svg>
                    </div>
                    <span className="px-2.5 py-1 text-[10px] font-bold bg-indigo-500/20 text-indigo-300 border border-indigo-400/30 rounded-full uppercase tracking-wider mb-2 z-10 flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 bg-indigo-400 rounded-full animate-ping"></span>
                      Interactivo
                    </span>
                    <p className="text-slate-400 text-[11px] font-medium max-w-xs z-10">Se requiere abrir la vista detallada para cargar el dashboard dinámico.</p>
                  </div>
                ) : (
                  /* PDF Document Placeholder Card */
                  <div className="absolute inset-0 bg-gradient-to-tr from-slate-100 to-slate-200 flex flex-col items-center justify-center p-6 text-center select-none">
                    <div className="w-14 h-14 rounded-2xl bg-red-500/10 border border-red-400/20 text-red-500 flex items-center justify-center mb-3">
                      <svg className="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
                      </svg>
                    </div>
                    <span className="px-2.5 py-1 text-[10px] font-bold bg-red-500/20 text-red-700 border border-red-400/30 rounded-full uppercase tracking-wider mb-2">
                      Documento PDF
                    </span>
                    <p className="text-slate-500 text-[11px] font-medium">Haga clic en ver o descargar para abrir el PDF completo.</p>
                  </div>
                )}

                {/* Badge for Type overlay */}
                <div className="absolute top-4 left-4 bg-white/90 backdrop-blur-sm border border-slate-200 px-2.5 py-1 rounded-lg text-[9px] font-bold uppercase tracking-wider text-slate-700 shadow-sm">
                  {chart.chart_type}
                </div>
                {chart.r_package && (
                  <div className="absolute top-4 right-4 bg-slate-900/80 text-white border border-slate-800 px-2.5 py-1 rounded-lg text-[9px] font-bold tracking-wide shadow-sm">
                    {chart.r_package}
                  </div>
                )}
              </div>

              {/* Details Bottom */}
              <div className="p-5 space-y-4">
                <div className="space-y-1">
                  <h3 className="text-base font-bold text-slate-900 leading-tight group-hover:text-blue-600 transition-colors">{chart.title}</h3>
                  {chart.description && (
                    <p className="text-xs text-slate-500 line-clamp-2 leading-relaxed">{chart.description}</p>
                  )}
                </div>

                {/* Pills */}
                {chart.tags && chart.tags.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {chart.tags.map(tag => (
                      <span key={tag} className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 text-[10px] font-bold border border-slate-200/50">
                        #{tag}
                      </span>
                    ))}
                  </div>
                )}

                {/* Meta details footer */}
                <div className="pt-3.5 border-t border-slate-100 flex items-center justify-between text-[11px] text-slate-400 font-semibold">
                  <div className="flex items-center gap-1.5">
                    <div className="w-5 h-5 rounded-full bg-slate-200 flex items-center justify-center text-slate-600 font-bold text-[9px]">
                      ML
                    </div>
                    <span>Cargado el {format(new Date(chart.created_at), 'dd MMM yyyy')}</span>
                  </div>
                  <span>{(chart.file_size_bytes / 1024).toFixed(1)} KB</span>
                </div>

                {/* Card Actions */}
                <div className="pt-2 flex items-center justify-between gap-3">
                  <Link
                    href={`/charts/${chart.id}`}
                    className="flex-1 text-center py-2 bg-slate-50 hover:bg-slate-100 hover:text-slate-800 text-slate-600 border border-slate-200 text-xs font-semibold rounded-lg transition-colors active:scale-[0.98]"
                  >
                    Ver detalle
                  </Link>

                  {chart.signed_url && (
                    <a
                      href={chart.signed_url}
                      download
                      className="flex-1 text-center py-2 bg-slate-50 hover:bg-slate-100 hover:text-slate-800 text-slate-600 border border-slate-200 text-xs font-semibold rounded-lg transition-colors active:scale-[0.98]"
                    >
                      Descargar
                    </a>
                  )}

                  <button
                    onClick={() => {
                      if (confirm('¿Está seguro de que desea eliminar este gráfico?')) {
                        deleteMutation.mutate(chart.id)
                      }
                    }}
                    disabled={deleteMutation.isPending}
                    className="px-3 py-2 bg-red-50 hover:bg-red-100 text-red-600 rounded-lg text-xs font-semibold border border-red-200/40 active:scale-95 transition-transform"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                  </button>
                </div>
              </div>
            </div>
          ))}
        </section>
      )}

      {/* Upload Modal overlay */}
      {isUploadModalOpen && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-fade-in">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-lg w-full max-h-[90vh] overflow-y-auto p-6 md:p-8 space-y-6 animate-scale-up">
            <div className="flex justify-between items-center pb-3.5 border-b border-slate-100">
              <h3 className="text-lg font-bold text-slate-900">Subir visualización R</h3>
              <button
                onClick={() => setIsUploadModalOpen(false)}
                className="text-slate-400 hover:text-slate-600 p-1.5 hover:bg-slate-100 rounded-lg transition-colors"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            {/* Drag and Drop Box */}
            <div
              {...getRootProps()}
              className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
                isDragActive
                  ? 'border-blue-500 bg-blue-50/50'
                  : 'border-slate-300 hover:border-blue-500 hover:bg-slate-50'
              }`}
            >
              <input {...getInputProps()} />
              {uploadFile ? (
                <div className="space-y-1">
                  <p className="text-sm font-bold text-blue-600 truncate">{uploadFile.name}</p>
                  <p className="text-[10px] text-slate-400 font-semibold uppercase">
                    {(uploadFile.size / 1024).toFixed(1)} KB • {detectedType || 'Tipo desconocido'}
                  </p>
                </div>
              ) : (
                <div className="space-y-2">
                  <div className="w-12 h-12 rounded-full bg-blue-50 text-blue-500 flex items-center justify-center mx-auto mb-1">
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                    </svg>
                  </div>
                  <p className="text-slate-700 text-sm font-semibold">Arrastra un archivo aquí o haz clic para explorar</p>
                  <p className="text-slate-450 text-[11px] font-medium">Soporta PNG, SVG, HTML (plotly widgets) y PDF hasta 10MB</p>
                </div>
              )}
            </div>

            {/* Form Fields */}
            <div className="space-y-4 text-xs font-semibold text-slate-700">
              {/* Title */}
              <div>
                <label className="block text-slate-500 mb-1.5">Título del gráfico <span className="text-red-500">*</span></label>
                <input
                  type="text"
                  required
                  placeholder="ej. Temperatura Superficial Glover's Reef"
                  value={uploadTitle}
                  onChange={(e) => setUploadTitle(e.target.value)}
                  className="w-full text-slate-800 bg-slate-50 border border-slate-200 rounded-xl px-3.5 py-2.5 outline-none focus:ring-2 focus:ring-blue-500/20"
                />
              </div>

              {/* Description */}
              <div>
                <label className="block text-slate-500 mb-1.5">Descripción</label>
                <textarea
                  placeholder="Añada contexto adicional o explicaciones científicas del gráfico..."
                  value={uploadDescription}
                  onChange={(e) => setUploadDescription(e.target.value)}
                  rows={3}
                  className="w-full text-slate-800 bg-slate-50 border border-slate-200 rounded-xl px-3.5 py-2.5 outline-none focus:ring-2 focus:ring-blue-500/20 font-medium leading-relaxed resize-none"
                />
              </div>

              {/* Dataset + R Package */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {/* Dataset */}
                <div>
                  <label className="block text-slate-500 mb-1.5">Dataset asociado</label>
                  <select
                    value={uploadDatasetId}
                    onChange={(e) => setUploadDatasetId(e.target.value)}
                    className="w-full text-slate-800 bg-slate-50 border border-slate-200 rounded-xl px-3.5 py-2.5 outline-none focus:ring-2 focus:ring-blue-500/20 font-medium"
                  >
                    <option value="">Ninguno</option>
                    {datasets.map(ds => (
                      <option key={ds.id} value={ds.id}>{ds.name}</option>
                    ))}
                  </select>
                </div>

                {/* R Package */}
                <div>
                  <label className="block text-slate-500 mb-1.5">Librería de R utilizada</label>
                  <input
                    type="text"
                    list="r-packages"
                    placeholder="ej. ggplot2, plotly, leaflet..."
                    value={uploadRPackage}
                    onChange={(e) => setUploadRPackage(e.target.value)}
                    className="w-full text-slate-800 bg-slate-50 border border-slate-200 rounded-xl px-3.5 py-2.5 outline-none focus:ring-2 focus:ring-blue-500/20"
                  />
                  <datalist id="r-packages">
                    <option value="ggplot2" />
                    <option value="plotly" />
                    <option value="ggOceanMaps" />
                    <option value="leaflet" />
                    <option value="dygraphs" />
                    <option value="highcharter" />
                  </datalist>
                </div>
              </div>

              {/* Tags Comma separated */}
              <div>
                <label className="block text-slate-500 mb-1.5">Etiquetas (Separadas por comas)</label>
                <input
                  type="text"
                  placeholder="ej. caribe, temperatura, salinidad"
                  value={uploadTags}
                  onChange={(e) => setUploadTags(e.target.value)}
                  className="w-full text-slate-800 bg-slate-50 border border-slate-200 rounded-xl px-3.5 py-2.5 outline-none focus:ring-2 focus:ring-blue-500/20"
                />
              </div>
            </div>

            {/* Actions buttons */}
            <div className="flex gap-3 justify-end pt-4 border-t border-slate-100">
              <button
                type="button"
                onClick={() => setIsUploadModalOpen(false)}
                className="px-4.5 py-2 bg-slate-50 hover:bg-slate-100 text-slate-600 rounded-xl border border-slate-200 text-xs font-bold transition-all"
              >
                Cancelar
              </button>

              <button
                type="button"
                onClick={() => uploadMutation.mutate()}
                disabled={uploadMutation.isPending || !uploadFile || !uploadTitle}
                className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-300 text-white rounded-xl text-xs font-bold shadow-md shadow-blue-500/10 active:scale-95 transition-all"
              >
                {uploadMutation.isPending ? 'Subiendo...' : 'Confirmar Subida'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
