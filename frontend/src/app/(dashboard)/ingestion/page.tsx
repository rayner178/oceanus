'use client'

import { useState, useEffect, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import StatusBadge from '@/components/ui/StatusBadge'
import DataTable from '@/components/ui/DataTable'
import EmptyState from '@/components/ui/EmptyState'
import { Upload, FileText, CheckCircle2, AlertOctagon, RefreshCw, Loader2 } from 'lucide-react'

interface Job {
  id: string
  dataset_id: string | null
  source_type: string
  status: string
  started_at: string
  completed_at: string | null
  records_received: number
  records_persisted: number
  error_message: string | null
}

export default function IngestionPage() {
  // Upload states
  const [uploading, setUploading] = useState<boolean>(false)
  const [uploadProgress, setUploadProgress] = useState<number>(0)
  const [activeJobId, setActiveJobId] = useState<string | null>(null)
  const [uploadStatus, setUploadStatus] = useState<'idle' | 'uploading' | 'processing' | 'success' | 'error'>('idle')
  const [uploadedJob, setUploadedJob] = useState<Job | null>(null)
  const [uploadErrorMsg, setUploadErrorMsg] = useState<string | null>(null)

  // Dataset code and name inputs for CSV uploads
  const [datasetCode, setDatasetCode] = useState<string>('')
  const [datasetName, setDatasetName] = useState<string>('')

  // Jobs history list states
  const [jobs, setJobs] = useState<Job[]>([])
  const [loadingJobs, setLoadingJobs] = useState<boolean>(true)
  const [page, setPage] = useState<number>(1)
  const [totalPages, setTotalPages] = useState<number>(1)
  const [totalRows, setTotalRows] = useState<number>(0)

  // Load jobs history list
  const loadJobsHistory = async () => {
    setLoadingJobs(true)
    try {
      const res = await fetch(`/api/ingestion/jobs?page=${page}&page_size=10`)
      if (res.ok) {
        const data = await res.json()
        setJobs(data.items || [])
        setTotalPages(data.total_pages || 1)
        setTotalRows(data.total || 0)
      }
    } catch (err) {
      console.error('Error loading ingestion jobs:', err)
    } finally {
      setLoadingJobs(false)
    }
  }

  // Cancel ingestion job handler
  const handleCancelJob = async (jobId: string) => {
    if (!confirm('¿Estás seguro de que deseas cancelar este trabajo de ingesta?')) return
    
    try {
      const res = await fetch(`/api/ingestion/jobs/${jobId}/cancel`, {
        method: 'POST',
      })
      if (!res.ok) {
        const errData = await res.json().catch(() => ({ error: 'Error al cancelar.' }))
        throw new Error(errData.error || 'Fallo al cancelar.')
      }
      
      // If active uploading job is cancelled, update local upload status
      if (activeJobId === jobId) {
        setActiveJobId(null)
        setUploadStatus('error')
        setUploadErrorMsg('Cancelado por el usuario.')
        setUploading(false)
      }
      
      alert('Trabajo cancelado correctamente.')
      loadJobsHistory()
    } catch (err: any) {
      alert(err.message || 'Error al intentar cancelar.')
    }
  }

  useEffect(() => {
    loadJobsHistory()
  }, [page])

  // Polling helper for active job status
  useEffect(() => {
    if (!activeJobId) return

    let isSubscribed = true
    const interval = setInterval(async () => {
      try {
        const res = await fetch(`/api/ingestion/jobs/${activeJobId}`)
        if (!res.ok) return

        const job: Job = await res.json()
        if (!isSubscribed) return

        setUploadedJob(job)

        if (job.status === 'completed' || job.status === 'success') {
          setUploadStatus('success')
          setUploading(false)
          setActiveJobId(null)
          loadJobsHistory() // Refresh job history list
        } else if (job.status === 'failed') {
          setUploadStatus('error')
          setUploadErrorMsg(job.error_message || 'El procesamiento de los datos falló.')
          setUploading(false)
          setActiveJobId(null)
          loadJobsHistory() // Refresh job history list
        }
      } catch (err) {
        console.error('Polling job error:', err)
      }
    }, 2000)

    return () => {
      isSubscribed = false
      clearInterval(interval)
    }
  }, [activeJobId])

  // Auto-refresh jobs history list every 30s if there are active jobs in history
  useEffect(() => {
    const hasActiveJobs = jobs.some(j => j.status === 'pending' || j.status === 'processing')
    if (!hasActiveJobs) return

    const interval = setInterval(() => {
      loadJobsHistory()
    }, 30000)

    return () => clearInterval(interval)
  }, [jobs])

  // File Drop handler
  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    if (acceptedFiles.length === 0) return

    const file = acceptedFiles[0]
    
    // Auto-generate code and name if empty
    const code = datasetCode.trim() || `DS-${Date.now()}`
    const name = datasetName.trim() || `Carga Manual - ${file.name}`

    setUploading(true)
    setUploadStatus('uploading')
    setUploadProgress(20) // Initial progress mock
    setUploadErrorMsg(null)
    setUploadedJob(null)

    try {
      const formData = new FormData()
      formData.append('code', code)
      formData.append('name', name)
      formData.append('description', 'Carga de dataset vía panel web')
      formData.append('source_type', 'file_upload')
      formData.append('file', file)

      setUploadProgress(50)

      const response = await fetch('/api/ingestion/upload', {
        method: 'POST',
        body: formData,
      })

      const resData = await response.json()

      if (!response.ok) {
        throw new Error(resData.error || 'Fallo al subir el archivo CSV.')
      }

      setUploadProgress(90)
      setUploadStatus('processing')
      
      // Start polling for this job status
      const job = resData.job || resData
      if (job && job.id) {
        setActiveJobId(job.id)
        setUploadedJob(job)
      } else {
        // Instant success if no job returned
        setUploadStatus('success')
        setUploading(false)
        loadJobsHistory()
      }
    } catch (err: any) {
      setUploadStatus('error')
      setUploadErrorMsg(err.message || 'Error de conexión durante la subida.')
      setUploading(false)
    }
  }, [datasetCode, datasetName])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    multiple: false,
    accept: {
      'text/csv': ['.csv'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
      'application/vnd.ms-excel': ['.xlsx', '.xls']
    }
  })

  const columns = [
    {
      key: 'started_at',
      header: 'Fecha de Carga',
      render: (row: Job) => (
        <span className="font-semibold text-gray-700">
          {new Date(row.started_at).toLocaleString('es-ES')}
        </span>
      )
    },
    {
      key: 'source_type',
      header: 'Método / Archivo',
      render: (row: Job) => (
        <div className="flex items-center gap-2">
          <FileText className="w-4 h-4 text-gray-400" />
          <span className="font-medium text-gray-800">
            {row.source_type === 'file_upload' ? 'Subida CSV/XLSX' : 'Carga Manual'}
          </span>
        </div>
      )
    },
    {
      key: 'status',
      header: 'Estado',
      render: (row: Job) => <StatusBadge status={row.status} />
    },
    {
      key: 'records_received',
      header: 'Registros Procesados',
      render: (row: Job) => (
        <div className="flex items-center gap-1 text-xs">
          <span className="font-bold text-gray-800">{row.records_persisted}</span>
          <span className="text-gray-400">/</span>
          <span className="text-gray-500 font-semibold">{row.records_received}</span>
        </div>
      )
    },
    {
      key: 'completed_at',
      header: 'Duración / Detalle',
      render: (row: Job) => {
        if (row.status === 'failed') {
          return (
            <span className="text-[10px] text-rose-500 font-bold bg-rose-50 border border-rose-100 rounded px-2 py-0.5 max-w-[200px] truncate block" title={row.error_message || ''}>
              {row.error_message || 'Fallo'}
            </span>
          )
        }
        if (!row.completed_at) return <span className="text-gray-400 text-xs">En ejecución...</span>
        
        const start = new Date(row.started_at).getTime()
        const end = new Date(row.completed_at).getTime()
        const diffMs = end - start
        const diffSecs = (diffMs / 1000).toFixed(2)
        
        return <span className="text-gray-500 text-xs font-semibold">{diffSecs}s</span>
      }
    },
    {
      key: 'actions',
      header: 'Acciones',
      render: (row: Job) => {
        const isCancelable = row.status === 'pending' || row.status === 'processing'
        if (!isCancelable) return <span className="text-gray-300 font-medium text-xs">-</span>
        
        return (
          <button
            onClick={() => handleCancelJob(row.id)}
            className="text-[10px] font-bold text-rose-600 bg-rose-50 border border-rose-100 hover:bg-rose-100/50 rounded px-2 py-1 cursor-pointer transition-colors"
          >
            Cancelar
          </button>
        )
      }
    }
  ]

  return (
    <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB]">
      {/* Title Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-bold text-gray-900 leading-none">Ingesta de Datos</h1>
          <p className="text-xs text-gray-400 font-semibold mt-1">Carga masiva de observaciones oceánicas desde planillas</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 md:gap-8 items-start mb-8">
        {/* Upload panel (Left/Top) */}
        <div className="lg:col-span-1 bg-white p-6 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.03)] border border-gray-100/60 flex flex-col gap-5">
          <div>
            <h2 className="text-sm font-bold text-gray-800 uppercase tracking-wider">Subir Archivo</h2>
            <p className="text-xs text-gray-400 mt-1">Ingresa el identificador del nuevo dataset y arrastra la planilla</p>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                Código del Dataset
              </label>
              <input
                type="text"
                value={datasetCode}
                onChange={(e) => setDatasetCode(e.target.value)}
                placeholder="ej: DS-MAYO-2024"
                className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2.5 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56] focus:border-[#0F6E56] transition-all"
              />
            </div>
            
            <div>
              <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                Nombre del Dataset
              </label>
              <input
                type="text"
                value={datasetName}
                onChange={(e) => setDatasetName(e.target.value)}
                placeholder="ej: Monitoreo Mayo 2024"
                className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2.5 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56] focus:border-[#0F6E56] transition-all"
              />
            </div>
          </div>

          {/* Drag & drop dropzone container */}
          <div 
            {...getRootProps()} 
            className={`border-2 border-dashed rounded-xl p-8 text-center flex flex-col items-center justify-center cursor-pointer transition-all ${
              isDragActive 
                ? 'border-[#0F6E56] bg-[#0F6E56]/5' 
                : 'border-gray-200 hover:border-gray-300 bg-gray-50/50'
            }`}
          >
            <input {...getInputProps()} />
            <Upload className={`w-8 h-8 mb-3 stroke-[1.5] ${isDragActive ? 'text-[#0F6E56]' : 'text-gray-400'}`} />
            <span className="text-xs font-bold text-gray-800">
              {isDragActive ? 'Suelta el archivo aquí...' : 'Selecciona o arrastra tu archivo'}
            </span>
            <span className="text-[10px] text-gray-400 mt-1">Soporta formato .CSV o .XLSX</span>
          </div>

          {/* Upload Status displays */}
          {uploadStatus !== 'idle' && (
            <div className="bg-gray-50 border border-gray-200/80 rounded-xl p-4 mt-1 flex flex-col gap-3">
              {uploadStatus === 'uploading' && (
                <div className="space-y-2">
                  <div className="flex justify-between items-center text-xs font-semibold text-gray-600">
                    <span className="flex items-center gap-1.5">
                      <Loader2 className="w-3.5 h-3.5 animate-spin text-[#0F6E56]" />
                      Subiendo archivo...
                    </span>
                    <span>{uploadProgress}%</span>
                  </div>
                  <div className="w-full h-1.5 bg-gray-200 rounded-full overflow-hidden">
                    <div className="h-full bg-[#0F6E56] transition-all duration-300" style={{ width: `${uploadProgress}%` }}></div>
                  </div>
                </div>
              )}

              {uploadStatus === 'processing' && (
                <div className="flex items-center gap-3">
                  <Loader2 className="w-4 h-4 animate-spin text-[#0F6E56]" />
                  <span className="text-xs font-semibold text-gray-700">Procesando y validando base de datos...</span>
                </div>
              )}

              {uploadStatus === 'success' && (
                <div className="flex items-start gap-3 text-[#1D9E75]">
                  <CheckCircle2 className="w-5 h-5 shrink-0 mt-0.5" />
                  <div>
                    <h4 className="text-xs font-bold text-gray-800">Carga Completada</h4>
                    <p className="text-[10px] text-gray-500 font-semibold leading-relaxed mt-1">
                      Dataset creado con éxito. Registros persistidos:{' '}
                      <span className="text-[#1D9E75] font-bold">{uploadedJob?.records_persisted || 0}</span>.
                    </p>
                  </div>
                </div>
              )}

              {uploadStatus === 'error' && (
                <div className="flex items-start gap-3 text-[#E24B4A]">
                  <AlertOctagon className="w-5 h-5 shrink-0 mt-0.5" />
                  <div>
                    <h4 className="text-xs font-bold text-gray-800">Carga Fallida</h4>
                    <p className="text-[10px] text-gray-500 font-semibold leading-relaxed mt-1">
                      {uploadErrorMsg || 'Hubo un error de validación en la estructura.'}
                    </p>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Jobs List history (Right/Bottom) */}
        <div className="lg:col-span-2 flex flex-col gap-4">
          <div className="flex justify-between items-center">
            <div>
              <h2 className="text-sm font-bold text-gray-800 uppercase tracking-wider">Historial de Trabajos</h2>
              <p className="text-xs text-gray-400 mt-1">Listado histórico de todas las importaciones realizadas</p>
            </div>
            <button
              onClick={loadJobsHistory}
              className="p-2 border border-gray-200 hover:bg-gray-50 active:bg-gray-100 rounded-lg text-gray-500 bg-white transition-all cursor-pointer"
              title="Refrescar historial"
            >
              <RefreshCw className="w-4 h-4" />
            </button>
          </div>

          {loadingJobs && jobs.length === 0 ? (
            <div className="bg-white rounded-xl border border-gray-100 p-12 text-center animate-pulse flex flex-col items-center">
              <div className="w-12 h-12 rounded-full bg-gray-50 mb-3"></div>
              <div className="h-4 bg-gray-100 rounded w-24 mb-2"></div>
              <div className="h-3 bg-gray-50 rounded w-44"></div>
            </div>
          ) : jobs.length === 0 ? (
            <EmptyState 
              title="Sin Historial de Trabajos" 
              description="No hay ningún trabajo registrado en este inquilino." 
            />
          ) : (
            <DataTable
              columns={columns}
              data={jobs}
              loading={loadingJobs}
              pagination={{
                page: page,
                totalPages: totalPages,
                totalRows: totalRows,
                pageSize: 10
              }}
              onPageChange={setPage}
            />
          )}
        </div>
      </div>
    </main>
  )
}
