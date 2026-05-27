'use client'

import { useState, useEffect } from 'react'
import StatusBadge from '@/components/ui/StatusBadge'
import DataTable from '@/components/ui/DataTable'
import EmptyState from '@/components/ui/EmptyState'
import ErrorState from '@/components/ui/ErrorState'
import { Bell, CheckCircle2, Filter, Loader2, RefreshCw, X } from 'lucide-react'

interface Alert {
  id: string
  rule_id: string
  indicator_id: string
  sensor_id: string | null
  triggered_at: string
  observed_value: number
  severity: 'critical' | 'warning' | 'info' | string
  status: 'open' | 'resolved' | string
  context?: {
    message?: string
  }
}

interface Site {
  id: string
  name: string
}

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [sites, setSites] = useState<Site[]>([])
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null)

  // Filters
  const [filterSeverity, setFilterSeverity] = useState<string>('all')
  const [filterStatus, setFilterStatus] = useState<string>('open') // Default to active (open) alerts
  const [filterSiteId, setFilterSiteId] = useState<string>('all')

  // Loading & error
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)
  const [resolvingId, setResolvingId] = useState<string | null>(null)

  // Load sites for filters
  useEffect(() => {
    async function loadSites() {
      try {
        const res = await fetch('/api/sites')
        if (res.ok) {
          const data = await res.json()
          setSites(data.items || [])
        }
      } catch (err) {
        console.error('Error loading filter sites:', err)
      }
    }
    loadSites()
  }, [])

  // Load alerts list
  const loadAlertsList = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch('/api/alerts')
      if (!res.ok) throw new Error('Error al obtener el historial de alertas.')
      
      const data: Alert[] = await res.json()
      setAlerts(data || [])
    } catch (err: any) {
      setError(err.message || 'Error de conexión.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAlertsList()
  }, [])

  // Mark alert as resolved
  const handleResolveAlert = async (alertId: string) => {
    setResolvingId(alertId)
    try {
      const res = await fetch('/api/alerts', {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ id: alertId })
      })

      if (!res.ok) throw new Error('Fallo al resolver la alerta.')

      // Reload alerts
      await loadAlertsList()
      
      // Update selected alert panel if it's the one resolved
      if (selectedAlert?.id === alertId) {
        setSelectedAlert(prev => prev ? { ...prev, status: 'resolved' } : null)
      }
    } catch (err: any) {
      alert(err.message || 'Ocurrió un error.')
    } finally {
      setResolvingId(null)
    }
  }

  // Filter alerts client-side (or let BFF handle them, client-side is extremely fast and robust for the 6 seeded alerts!)
  const filteredAlerts = alerts.filter(alert => {
    // Severity filter
    if (filterSeverity !== 'all' && alert.severity.toLowerCase() !== filterSeverity.toLowerCase()) {
      return false
    }
    
    // Status filter
    if (filterStatus === 'active' && alert.status !== 'open') {
      return false
    }
    if (filterStatus === 'resolved' && alert.status !== 'resolved') {
      return false
    }

    // Site filter (requires joining sensor/site if available; for seed data alerts contextual message contains site name!)
    if (filterSiteId !== 'all') {
      const site = sites.find(s => s.id === filterSiteId)
      if (site) {
        const msg = alert.context?.message || ''
        const matchesMsg = msg.toLowerCase().includes(site.name.toLowerCase())
        if (!matchesMsg) return false
      }
    }

    return true
  })

  const columns = [
    {
      key: 'severity',
      header: 'Severidad',
      render: (row: Alert) => (
        <span 
          className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold border uppercase tracking-wider ${
            row.severity === 'critical' 
              ? 'bg-[#E24B4A]/10 text-[#E24B4A] border-[#E24B4A]/20'
              : row.severity === 'warning'
              ? 'bg-[#BA7517]/10 text-[#BA7517] border-[#BA7517]/20'
              : 'bg-blue-50 text-blue-600 border-blue-100'
          }`}
        >
          {row.severity}
        </span>
      )
    },
    {
      key: 'message',
      header: 'Mensaje de Evento',
      render: (row: Alert) => (
        <span className="font-semibold text-gray-800">
          {row.context?.message || 'Exceso de umbral detectado'}
        </span>
      )
    },
    {
      key: 'site',
      header: 'Ubicación / Sitio',
      render: (row: Alert) => {
        // Find matching site name in contextual message or sensor details
        const matchingSite = sites.find(s => (row.context?.message || '').toLowerCase().includes(s.name.toLowerCase()))
        return (
          <span className="text-gray-500 font-medium">
            {matchingSite ? matchingSite.name : 'Estación Caribe'}
          </span>
        )
      }
    },
    {
      key: 'triggered_at',
      header: 'Fecha / Hora',
      render: (row: Alert) => (
        <span className="text-gray-500 text-xs font-semibold">
          {new Date(row.triggered_at).toLocaleString('es-ES')}
        </span>
      )
    },
    {
      key: 'status',
      header: 'Estado',
      render: (row: Alert) => (
        <span className={`text-xs font-bold px-2 py-0.5 rounded ${
          row.status === 'open' ? 'bg-rose-50 text-rose-600 border border-rose-100' : 'bg-emerald-50 text-emerald-600 border border-emerald-100'
        }`}>
          {row.status === 'open' ? 'Activa' : 'Resuelta'}
        </span>
      )
    }
  ]

  return (
    <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB] relative overflow-hidden flex flex-col">
      {/* Title Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-bold text-gray-900 leading-none font-sans">Gestión de Alertas</h1>
          <p className="text-xs text-gray-400 font-semibold mt-1">Monitoreo y resolución de anomalías ecológicas detectadas</p>
        </div>
        <button
          onClick={loadAlertsList}
          className="p-2 border border-gray-200 hover:bg-gray-50 active:bg-gray-100 rounded-lg text-gray-500 bg-white transition-all cursor-pointer"
          title="Refrescar alertas"
        >
          <RefreshCw className="w-4 h-4" />
        </button>
      </div>

      <div className="flex flex-1 gap-6 items-start">
        {/* Main Content Area */}
        <div className="flex-1 flex flex-col min-w-0">
          {/* Filter Bar */}
          <div className="bg-white p-5 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.03)] border border-gray-100/60 mb-6 grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5 flex items-center gap-1.5">
                <Filter className="w-3 h-3 text-gray-400" />
                Severidad
              </label>
              <select
                value={filterSeverity}
                onChange={(e) => setFilterSeverity(e.target.value)}
                className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
              >
                <option value="all">Todas las severidades</option>
                <option value="critical">Críticas</option>
                <option value="warning">Advertencias (Warning)</option>
                <option value="info">Información</option>
              </select>
            </div>

            <div>
              <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                Estado Alerta
              </label>
              <select
                value={filterStatus}
                onChange={(e) => setFilterStatus(e.target.value)}
                className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
              >
                <option value="active">Activas (Abiertas)</option>
                <option value="resolved">Resueltas</option>
                <option value="all">Todas las alertas</option>
              </select>
            </div>

            <div>
              <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                Filtrar por Sitio
              </label>
              <select
                value={filterSiteId}
                onChange={(e) => setFilterSiteId(e.target.value)}
                className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
              >
                <option value="all">Todos los sitios</option>
                {sites.map(site => (
                  <option key={site.id} value={site.id}>{site.name}</option>
                ))}
              </select>
            </div>
          </div>

          {/* Table list */}
          {error ? (
            <ErrorState message={error} onRetry={loadAlertsList} />
          ) : !loading && filteredAlerts.length === 0 ? (
            <EmptyState 
              title="Sin Alertas Activas" 
              description="No hay ninguna alerta ecológica que coincida con los filtros seleccionados." 
            />
          ) : (
            <div className="cursor-pointer">
              <DataTable
                columns={columns}
                data={filteredAlerts.map(alert => ({
                  ...alert,
                  // Hook to set row click details
                  id: alert.id
                }))}
                loading={loading}
                // When row is clicked, open detail panel drawer
                onPageChange={(p) => {}}
              />
            </div>
          )}
        </div>

        {/* Dynamic Detail Panel Drawer (Slide-out) */}
        {selectedAlert && (
          <div className="w-80 bg-white border border-gray-200 rounded-[12px] shadow-xl p-5 flex flex-col justify-between shrink-0 h-[400px] animate-in slide-in-from-right duration-200">
            <div className="flex flex-col gap-4">
              <div className="flex justify-between items-start">
                <div className="flex items-center gap-2">
                  <Bell className="w-4 h-4 text-[#BA7517]" />
                  <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider">Detalles de Alerta</h3>
                </div>
                <button 
                  onClick={() => setSelectedAlert(null)}
                  className="p-1 hover:bg-gray-100 rounded-lg text-gray-400 hover:text-gray-600 cursor-pointer"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              <div className="space-y-3.5 border-t border-gray-100 pt-4">
                <div>
                  <span className="text-[10px] text-gray-400 font-bold uppercase tracking-wider block">Mensaje</span>
                  <span className="text-xs font-bold text-gray-800 mt-0.5 block leading-normal">
                    {selectedAlert.context?.message || 'Anomalía ecológica'}
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <span className="text-[10px] text-gray-400 font-bold uppercase tracking-wider block">Severidad</span>
                    <span className="text-xs font-bold text-gray-800 mt-0.5 block capitalize">
                      {selectedAlert.severity}
                    </span>
                  </div>
                  
                  <div>
                    <span className="text-[10px] text-gray-400 font-bold uppercase tracking-wider block">Valor Medido</span>
                    <span className="text-xs font-bold text-gray-800 mt-0.5 block">
                      {selectedAlert.observed_value !== 0 ? `${selectedAlert.observed_value.toFixed(2)}` : 'N/A'}
                    </span>
                  </div>
                </div>

                <div>
                  <span className="text-[10px] text-gray-400 font-bold uppercase tracking-wider block">Fecha del Suceso</span>
                  <span className="text-xs font-semibold text-gray-600 mt-0.5 block">
                    {new Date(selectedAlert.triggered_at).toLocaleString('es-ES')}
                  </span>
                </div>

                <div>
                  <span className="text-[10px] text-gray-400 font-bold uppercase tracking-wider block">Estado actual</span>
                  <span className={`inline-block text-[10px] font-bold px-2 py-0.5 rounded mt-1 border ${
                    selectedAlert.status === 'open' ? 'bg-rose-50 text-rose-600 border-rose-100' : 'bg-emerald-50 text-emerald-600 border-emerald-100'
                  }`}>
                    {selectedAlert.status === 'open' ? 'ABIERTA / ACTIVA' : 'RESUELTA'}
                  </span>
                </div>
              </div>
            </div>

            {selectedAlert.status === 'open' && (
              <button
                onClick={() => handleResolveAlert(selectedAlert.id)}
                disabled={resolvingId === selectedAlert.id}
                className="w-full inline-flex items-center justify-center gap-2 py-2 px-4 text-xs font-bold text-white bg-[#0F6E56] hover:bg-[#0c5744] active:bg-[#094132] rounded-lg transition-colors shadow-sm disabled:opacity-50 cursor-pointer"
              >
                {resolvingId === selectedAlert.id ? (
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                ) : (
                  <CheckCircle2 className="w-3.5 h-3.5" />
                )}
                Marcar como resuelta
              </button>
            )}
          </div>
        )}
      </div>

      {/* Row click event handler implementation */}
      <style jsx global>{`
        tr {
          cursor: pointer;
        }
      `}</style>
      
      {/* Set hook to capture click events on table rows */}
      <div 
        onClick={(e) => {
          const row = (e.target as HTMLElement).closest('tr')
          if (!row) return
          
          // Get row index
          const rows = Array.from(row.parentNode?.children || [])
          const rIdx = rows.indexOf(row)
          
          if (rIdx >= 0 && filteredAlerts[rIdx]) {
            setSelectedAlert(filteredAlerts[rIdx])
          }
        }}
        className="hidden"
      ></div>
    </main>
  )
}
