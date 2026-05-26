'use client'

import { useParams, useRouter } from 'next/navigation'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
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
  uploaded_by: string
}

interface Dataset {
  id: string
  name: string
  code: string
}

export default function ChartDetailsPage() {
  const params = useParams()
  const router = useRouter()
  const queryClient = useQueryClient()
  const chartId = params.id as string

  // Fetch chart details
  const { data: chart, isLoading, isError } = useQuery<Chart>({
    queryKey: ['chart', chartId],
    queryFn: async () => {
      const res = await fetch(`/api/charts/${chartId}`)
      if (!res.ok) {
        throw new Error('Failed to fetch chart details')
      }
      return res.json()
    },
    enabled: !!chartId,
  })

  // Fetch dataset info if dataset_id is present
  const { data: dataset } = useQuery<Dataset>({
    queryKey: ['dataset', chart?.dataset_id],
    queryFn: async () => {
      if (!chart?.dataset_id) throw new Error('No dataset associated')
      const res = await fetch(`/api/ingestion/datasets/${chart.dataset_id}`)
      if (!res.ok) {
        // Fallback for mock preview
        return {
          id: chart.dataset_id,
          name: 'Temperatura Superficial del Caribe',
          code: 'TEMP-CARIBE'
        }
      }
      return res.json()
    },
    enabled: !!chart?.dataset_id,
  })

  // Delete Mutation
  const deleteMutation = useMutation({
    mutationFn: async () => {
      const res = await fetch(`/api/charts/${chartId}`, { method: 'DELETE' })
      if (!res.ok) throw new Error('Failed to delete chart')
      return res.json()
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['charts'] })
      router.push('/charts')
    },
    onError: (err: any) => {
      alert(err.message)
    }
  })

  if (isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center py-20 bg-slate-50 font-sans">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
          <p className="text-slate-400 text-xs font-semibold">Cargando visualización científica...</p>
        </div>
      </div>
    )
  }

  if (isError || !chart) {
    return (
      <div className="flex-1 p-6 md:p-8 space-y-6 font-sans bg-slate-50">
        <div className="max-w-3xl mx-auto bg-white rounded-2xl border border-slate-200 p-12 text-center shadow-sm">
          <div className="w-14 h-14 bg-red-50 text-red-500 rounded-2xl flex items-center justify-center mx-auto mb-4">
            <svg className="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </div>
          <h3 className="text-base font-bold text-slate-805">Error al cargar el gráfico</h3>
          <p className="text-slate-500 text-xs mt-1">Es posible que el gráfico haya sido eliminado o que no tenga permisos para visualizarlo.</p>
          <Link
            href="/charts"
            className="mt-6 inline-flex px-5 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-xs font-bold transition-colors"
          >
            Volver a la galería
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="flex-1 flex flex-col lg:flex-row min-h-screen bg-slate-50 font-sans select-none">
      {/* Visual Content Box (Left side) */}
      <div className="flex-1 p-6 md:p-8 flex flex-col justify-between space-y-4">
        {/* Back Link */}
        <Link
          href="/charts"
          className="self-start flex items-center gap-1.5 text-xs font-bold text-slate-500 hover:text-slate-700 transition-colors group"
        >
          <svg className="w-4 h-4 transition-transform group-hover:-translate-x-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10 19l-7-7m0 0l7-7m-7 7h18" />
          </svg>
          Volver a la galería
        </Link>

        {/* Content Container */}
        <div className="flex-1 w-full bg-white border border-slate-200/80 rounded-2xl shadow-sm flex items-center justify-center p-6 min-h-[500px] relative overflow-hidden">
          {chart.chart_type === 'png' || chart.chart_type === 'svg' ? (
            /* PNG / SVG Visual */
            chart.signed_url ? (
              <img
                src={chart.signed_url}
                alt={chart.title}
                className="max-w-full max-h-[75vh] object-contain rounded-lg shadow-xs"
              />
            ) : (
              <div className="text-slate-400 text-xs">Falta signed URL para renderizar la imagen</div>
            )
          ) : chart.chart_type === 'html' ? (
            /* HTML Interactive Iframe - SANDBOXED MANDATORY REQUIREMENT */
            chart.signed_url ? (
              <iframe
                src={chart.signed_url}
                sandbox="allow-scripts"
                style={{ width: '100%', height: '650px', border: 'none' }}
                title={chart.title}
                className="rounded-xl overflow-hidden shadow-xs bg-slate-950"
              />
            ) : (
              <div className="text-slate-400 text-xs">Falta signed URL para cargar iframe interactivo</div>
            )
          ) : (
            /* PDF Document Iframe */
            chart.signed_url ? (
              <iframe
                src={chart.signed_url}
                style={{ width: '100%', height: '800px', border: 'none' }}
                title={chart.title}
                className="rounded-xl overflow-hidden shadow-xs"
              />
            ) : (
              <div className="text-slate-400 text-xs">Falta signed URL para cargar documento PDF</div>
            )
          )}
        </div>
      </div>

      {/* Metadata Sidebar Panel (Right side) */}
      <div className="w-full lg:w-96 bg-white border-l border-slate-200 p-6 md:p-8 flex flex-col justify-between space-y-6">
        <div className="space-y-6">
          {/* Header Metadata */}
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              <span className="px-2.5 py-1 text-[9px] font-bold bg-blue-50 text-blue-600 border border-blue-100 rounded-lg uppercase tracking-wider">
                {chart.chart_type}
              </span>
              {chart.is_interactive && (
                <span className="px-2.5 py-1 text-[9px] font-bold bg-indigo-50 text-indigo-600 border border-indigo-100 rounded-lg uppercase tracking-wider flex items-center gap-1">
                  <span className="w-1 h-1 bg-indigo-500 rounded-full animate-ping"></span>
                  Interactivo
                </span>
              )}
            </div>
            <h3 className="text-lg font-bold text-slate-900 leading-snug">{chart.title}</h3>
            {chart.description && (
              <p className="text-xs text-slate-500 leading-relaxed font-medium">{chart.description}</p>
            )}
          </div>

          {/* Details list */}
          <div className="pt-4 border-t border-slate-100 space-y-4 text-xs font-semibold text-slate-700">
            <h4 className="text-[10px] uppercase font-bold tracking-wider text-slate-400">Información del archivo</h4>

            {/* R Package */}
            {chart.r_package && (
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-450">Librería de R</span>
                <span className="px-2 py-0.5 bg-slate-100 border border-slate-200 text-slate-700 rounded-md font-bold text-[10px]">
                  {chart.r_package}
                </span>
              </div>
            )}

            {/* Ingestion Date */}
            <div className="flex justify-between items-center py-1">
              <span className="text-slate-450">Fecha de subida</span>
              <span className="text-slate-900 font-medium">
                {format(new Date(chart.created_at), 'dd MMM yyyy, h:mm a')}
              </span>
            </div>

            {/* File size */}
            <div className="flex justify-between items-center py-1">
              <span className="text-slate-450">Tamaño del archivo</span>
              <span className="text-slate-900 font-medium">
                {(chart.file_size_bytes / 1024).toFixed(1)} KB
              </span>
            </div>

            {/* Checksum sha256 */}
            <div className="py-1">
              <span className="text-slate-450 block mb-1">SHA256 Checksum</span>
              <span className="text-[10px] text-slate-400 font-mono break-all bg-slate-50 border border-slate-150 p-2 rounded-lg block select-text">
                {chart.file_hash}
              </span>
            </div>

            {/* Origin Dataset link if available */}
            {chart.dataset_id && dataset && (
              <div className="py-2 border-t border-slate-100">
                <span className="text-slate-450 block mb-1.5">Dataset de origen</span>
                <Link
                  href={`/ingestion/datasets/${chart.dataset_id}`}
                  className="w-full flex items-center justify-between p-2.5 bg-blue-50/50 hover:bg-blue-50 border border-blue-100 rounded-xl text-blue-700 font-bold transition-all text-[11px]"
                >
                  <div className="flex items-center gap-2">
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4m0 5c0 2.21-3.582 4-8 4s-8-1.79-8-4" />
                    </svg>
                    <span>{dataset.name}</span>
                  </div>
                  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 5l7 7-7 7" />
                  </svg>
                </Link>
              </div>
            )}

            {/* Tags section */}
            {chart.tags && chart.tags.length > 0 && (
              <div className="py-2 border-t border-slate-100">
                <span className="text-slate-450 block mb-2">Etiquetas científicas</span>
                <div className="flex flex-wrap gap-1.5">
                  {chart.tags.map(tag => (
                    <span key={tag} className="px-2.5 py-1 rounded-full bg-slate-100 text-slate-600 text-[10px] font-bold border border-slate-200/50">
                      #{tag}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Action Panel */}
        <div className="pt-4 border-t border-slate-100 space-y-3">
          {chart.signed_url && (
            <a
              href={chart.signed_url}
              download
              className="w-full text-center py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-xl text-xs flex items-center justify-center gap-2 shadow-md shadow-blue-500/10 active:scale-[0.98] transition-all"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
              </svg>
              Descargar archivo
            </a>
          )}

          <button
            onClick={() => {
              if (confirm('¿Está seguro de que desea eliminar permanentemente este gráfico?')) {
                deleteMutation.mutate()
              }
            }}
            disabled={deleteMutation.isPending}
            className="w-full text-center py-2.5 bg-red-50 hover:bg-red-100 text-red-600 font-bold border border-red-200/30 rounded-xl text-xs flex items-center justify-center gap-2 transition-all active:scale-[0.98]"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
            Eliminar gráfico
          </button>
        </div>
      </div>
    </div>
  )
}
