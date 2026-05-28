'use client'

import { useState, useEffect } from 'react'
import DataTable from '@/components/ui/DataTable'
import EmptyState from '@/components/ui/EmptyState'
import ErrorState from '@/components/ui/ErrorState'
import { Download, Filter, RefreshCw } from 'lucide-react'

interface Site {
  id: string
  name: string
}

interface Observation {
  observed_at: string
  site_name: string
  sensor_type: string
  sensor_serial: string
  indicator_name: string
  value: number | null
  unit_symbol: string | null
}

export default function ObservationsPage() {
  const [data, setData] = useState<Observation[]>([])
  const [sites, setSites] = useState<Site[]>([])
  
  // Filters
  const [selectedSiteId, setSelectedSiteId] = useState<string>('')
  const [dateFrom, setDateFrom] = useState<string>('')
  const [dateTo, setDateTo] = useState<string>('')
  const [page, setPage] = useState<number>(1)
  const [totalPages, setTotalPages] = useState<number>(1)
  const [totalRows, setTotalRows] = useState<number>(0)

  // Loading & error
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)

  // Load sites for the select filter
  useEffect(() => {
    async function loadSites() {
      try {
        const res = await fetch('/api/sites')
        if (res.ok) {
          const sitesData = await res.json()
          setSites(sitesData.items || [])
        }
      } catch (err) {
        console.error('Error al cargar filtros de sitios:', err)
      }
    }
    loadSites()
  }, [])

  // Load observations
  const loadObservations = async () => {
    setLoading(true)
    setError(null)
    try {
      const params = new URLSearchParams()
      params.set('page', page.toString())
      params.set('page_size', '50')
      
      if (selectedSiteId) params.set('site_id', selectedSiteId)
      if (dateFrom) params.set('date_from', new Date(dateFrom).toISOString())
      if (dateTo) params.set('date_to', new Date(dateTo).toISOString())

      const res = await fetch(`/api/observations?${params.toString()}`)
      if (!res.ok) throw new Error('Error al obtener el historial de observaciones.')
      
      const resData = await res.json()
      setData(resData.items || [])
      setTotalPages(resData.total_pages || 1)
      setTotalRows(resData.total || 0)
    } catch (err: any) {
      setError(err.message || 'Error de conexión.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadObservations()
  }, [page, selectedSiteId, dateFrom, dateTo])

  // CSV Export
  const handleExport = () => {
    const params = new URLSearchParams()
    params.set('export', 'true')
    if (selectedSiteId) params.set('site_id', selectedSiteId)
    if (dateFrom) params.set('date_from', new Date(dateFrom).toISOString())
    if (dateTo) params.set('date_to', new Date(dateTo).toISOString())

    // Simple browser direct download
    window.open(`/api/observations?${params.toString()}`)
  }

  const columns = [
    {
      key: 'observed_at',
      header: 'Fecha / Hora',
      render: (row: Observation) => (
        <span className="font-semibold text-gray-800">
          {row.observed_at ? new Date(row.observed_at).toLocaleString('es-ES') : '-'}
        </span>
      )
    },
    {
      key: 'site_name',
      header: 'Sitio',
      render: (row: Observation) => (
        <span className="text-gray-700 font-medium">{row.site_name}</span>
      )
    },
    {
      key: 'sensor_type',
      header: 'Sensor',
      render: (row: Observation) => (
        <div className="flex flex-col">
          <span className="text-gray-800 capitalize font-medium">{row.sensor_type}</span>
          <span className="text-[10px] text-gray-400 font-semibold uppercase">{row.sensor_serial}</span>
        </div>
      )
    },
    {
      key: 'indicator_name',
      header: 'Indicador',
      render: (row: Observation) => (
        <span className="text-gray-500 font-medium">{row.indicator_name}</span>
      )
    },
    {
      key: 'value',
      header: 'Valor',
      render: (row: Observation) => (
        <span className="text-sm font-bold text-gray-900 bg-gray-50 px-2.5 py-1 rounded-lg border border-gray-100">
          {row.value !== null ? Number(row.value).toFixed(2) : '-'}
        </span>
      )
    },
    {
      key: 'unit_symbol',
      header: 'Unidad',
      render: (row: Observation) => (
        <span className="text-xs font-semibold text-[#0F6E56] bg-[#0F6E56]/10 px-2 py-0.5 rounded border border-[#0F6E56]/20">
          {row.unit_symbol || '-'}
        </span>
      )
    }
  ]

  return (
    <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB]">
      {/* Title Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-bold text-gray-900 leading-none">Observaciones Históricas</h1>
          <p className="text-xs text-gray-400 font-semibold mt-1">Historial completo del sensorado de la red marina</p>
        </div>
        
        <div className="flex gap-2">
          <button
            onClick={loadObservations}
            className="p-2 border border-gray-200 hover:bg-gray-50 active:bg-gray-100 rounded-lg text-gray-500 hover:text-gray-700 bg-white transition-colors cursor-pointer"
            title="Refrescar datos"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          
          <button
            onClick={handleExport}
            disabled={loading || data.length === 0}
            className="inline-flex items-center gap-2 px-4 py-2 text-xs font-bold text-white bg-[#0F6E56] hover:bg-[#0c5744] active:bg-[#094132] rounded-lg transition-colors shadow-sm disabled:opacity-50 cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" />
            Exportar CSV
          </button>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="bg-white p-5 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.03)] border border-gray-100/60 mb-6 flex flex-col md:flex-row gap-4 items-end">
        <div className="w-full md:w-auto flex-1">
          <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5 flex items-center gap-1.5">
            <Filter className="w-3 h-3 text-gray-400" />
            Sitio de Monitoreo
          </label>
          <select
            value={selectedSiteId}
            onChange={(e) => {
              setSelectedSiteId(e.target.value)
              setPage(1)
            }}
            className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56] focus:border-[#0F6E56] transition-all"
          >
            <option value="">Todos los sitios</option>
            {sites.map((site) => (
              <option key={site.id} value={site.id}>{site.name}</option>
            ))}
          </select>
        </div>

        <div className="w-full md:w-auto">
          <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
            Desde
          </label>
          <input
            type="date"
            value={dateFrom}
            onChange={(e) => {
              setDateFrom(e.target.value)
              setPage(1)
            }}
            className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56] focus:border-[#0F6E56] transition-all"
          />
        </div>

        <div className="w-full md:w-auto">
          <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
            Hasta
          </label>
          <input
            type="date"
            value={dateTo}
            onChange={(e) => {
              setDateTo(e.target.value)
              setPage(1)
            }}
            className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56] focus:border-[#0F6E56] transition-all"
          />
        </div>

        {(selectedSiteId || dateFrom || dateTo) && (
          <button
            onClick={() => {
              setSelectedSiteId('')
              setDateFrom('')
              setDateTo('')
              setPage(1)
            }}
            className="text-xs font-semibold text-[#E24B4A] hover:underline cursor-pointer py-2 px-1"
          >
            Limpiar filtros
          </button>
        )}
      </div>

      {/* Main Table Display */}
      {error ? (
        <ErrorState message={error} onRetry={loadObservations} />
      ) : !loading && data.length === 0 ? (
        <EmptyState 
          title="Sin Observaciones" 
          description="No se encontraron registros de observaciones que coincidan con los criterios seleccionados." 
        />
      ) : (
        <DataTable
          columns={columns}
          data={data}
          loading={loading}
          pagination={{
            page: page,
            totalPages: totalPages,
            totalRows: totalRows,
            pageSize: 50
          }}
          onPageChange={setPage}
        />
      )}
    </main>
  )
}
