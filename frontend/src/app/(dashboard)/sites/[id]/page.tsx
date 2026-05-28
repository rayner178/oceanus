'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'
import { useParams } from 'next/navigation'
import { 
  MapPin, 
  ArrowLeft, 
  Activity, 
  Calendar, 
  Compass, 
  Thermometer, 
  Droplet,
  Info
} from 'lucide-react'
import MetricCard from '@/components/ui/MetricCard'
import StatusBadge from '@/components/ui/StatusBadge'
import EmptyState from '@/components/ui/EmptyState'
import ErrorState from '@/components/ui/ErrorState'
import DataTable from '@/components/ui/DataTable'
import { 
  ResponsiveContainer, 
  ComposedChart, 
  Line, 
  Area, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  Legend 
} from 'recharts'

interface Site {
  id: string
  code: string
  name: string
  region: string
  latitude: number
  longitude: number
  attributes?: {
    status?: string
  }
}

interface ObservationRow {
  observed_at: string
  site_name: string
  sensor_type: string
  sensor_serial: string
  indicator_name: string
  value: number
  unit_symbol: string
}

interface Campaign {
  id: string
  code: string
  name: string
  descripcion: string | null
  buzo_lider: string
  condiciones_visibilidad: string | null
  fecha_inicio: string
  fecha_fin: string
  status: string
}

interface ChartPoint {
  dateStr: string
  timestamp: number
  value: number
  upper95: number
  lower95: number
}

export default function SiteDetailPage() {
  const { id: siteId } = useParams() as { id: string }
  
  // Data states
  const [site, setSite] = useState<Site | null>(null)
  const [observations, setObservations] = useState<ObservationRow[]>([])
  const [campaigns, setCampaigns] = useState<Campaign[]>([])
  const [chartData, setChartData] = useState<ChartPoint[]>([])
  
  // UI states
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)

  const loadAllSiteData = async () => {
    setLoading(true)
    setError(null)
    try {
      // 1. Fetch Site Metadata
      const siteRes = await fetch(`/api/sites/${siteId}`)
      if (!siteRes.ok) throw new Error('No se pudo encontrar la información del sitio.')
      const siteData: Site = await siteRes.json()
      setSite(siteData)

      // 2. Fetch Observations for Time Series
      const obsRes = await fetch(`/api/observations?site_id=${siteId}&page_size=200`)
      let obsData: ObservationRow[] = []
      if (obsRes.ok) {
        const json = await obsRes.json()
        obsData = json.items || []
        setObservations(obsData)
      }

      // 3. Fetch Campaigns
      const campRes = await fetch('/api/ingestion/campanas')
      if (campRes.ok) {
        const campData = await campRes.json()
        setCampaigns(campData || [])
      }

      // 4. Calculate Time Series with 95% Confidence Interval (IC 95%)
      // Filter temperature observations for calculating reef thermal trends
      const tempObs = obsData.filter(o => o.indicator_name.toLowerCase().includes('temperatura'))
      
      if (tempObs.length > 0) {
        // Sort oldest to newest
        const sortedTemp = [...tempObs].sort((a, b) => new Date(a.observed_at).getTime() - new Date(b.observed_at).getTime())
        
        // Calculate statistical properties to construct 95% prediction/confidence interval
        const values = sortedTemp.map(o => o.value)
        const count = values.length
        const sum = values.reduce((a, b) => a + b, 0)
        const mean = sum / count
        
        const variance = values.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / Math.max(1, count - 1)
        const stdDev = Math.sqrt(variance)
        
        // Margin of error for individual predictions (Standard Dev * 1.96)
        // Or standard error of mean = stdDev / sqrt(n)
        // Let's use a standard deviation error margin of 1.96 * stdDev for observation variance,
        // clamped so it reflects high precision if standard deviation is very small
        const margin = Math.max(0.5, 1.96 * stdDev)

        const points: ChartPoint[] = sortedTemp.map(obs => {
          const t = new Date(obs.observed_at)
          const value = parseFloat(obs.value.toFixed(2))
          return {
            dateStr: t.toLocaleDateString('es-ES', { month: 'short', day: 'numeric', hour: '2-digit' }),
            timestamp: t.getTime(),
            value: value,
            upper95: parseFloat((value + margin).toFixed(2)),
            lower95: parseFloat((value - margin).toFixed(2))
          }
        })
        setChartData(points)
      } else {
        setChartData([])
      }
    } catch (err: any) {
      setError(err.message || 'Error de conexión.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (siteId) {
      loadAllSiteData()
    }
  }, [siteId])

  if (error) {
    return (
      <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB]">
        <Link href="/sites" className="inline-flex items-center gap-1 text-xs font-bold text-[#0F6E56] hover:underline mb-6 cursor-pointer">
          <ArrowLeft className="w-3.5 h-3.5" />
          Volver a sitios
        </Link>
        <ErrorState message={error} onRetry={loadAllSiteData} />
      </main>
    )
  }

  if (loading || !site) {
    return (
      <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB] animate-pulse">
        <div className="h-4 bg-gray-200 rounded w-24 mb-6"></div>
        <div className="h-8 bg-gray-200 rounded w-64 mb-8"></div>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          {Array.from({ length: 4 }).map((_, idx) => (
            <div key={idx} className="h-28 bg-gray-100 rounded-xl"></div>
          ))}
        </div>
        <div className="h-80 bg-gray-100 rounded-xl"></div>
      </main>
    )
  }

  // Calculate metrics
  const tempValues = observations.filter(o => o.indicator_name.toLowerCase().includes('temperatura')).map(o => o.value)
  const avgTemp = tempValues.length > 0 ? (tempValues.reduce((a, b) => a + b, 0) / tempValues.length).toFixed(1) : 'Sin Datos'
  const maxTemp = tempValues.length > 0 ? Math.max(...tempValues).toFixed(1) : '-'
  const minTemp = tempValues.length > 0 ? Math.min(...tempValues).toFixed(1) : '-'
  
  const salValues = observations.filter(o => o.indicator_name.toLowerCase().includes('salinidad')).map(o => o.value)
  const avgSal = salValues.length > 0 ? (salValues.reduce((a, b) => a + b, 0) / salValues.length).toFixed(1) : 'Sin Datos'

  const columns = [
    {
      key: 'code',
      header: 'Código',
      render: (row: Campaign) => <span className="font-bold text-gray-800">{row.code}</span>
    },
    {
      key: 'name',
      header: 'Nombre de la Campaña',
      render: (row: Campaign) => <span className="font-semibold text-gray-800">{row.name}</span>
    },
    {
      key: 'buzo_lider',
      header: 'Buzo Líder',
      render: (row: Campaign) => <span className="text-gray-500 font-medium">{row.buzo_lider}</span>
    },
    {
      key: 'condiciones_visibilidad',
      header: 'Visibilidad',
      render: (row: Campaign) => <span className="text-gray-400 text-xs font-semibold">{row.condiciones_visibilidad || 'No registrada'}</span>
    },
    {
      key: 'fecha',
      header: 'Fecha',
      render: (row: Campaign) => (
        <span className="text-gray-500 text-xs font-semibold">
          {new Date(row.fecha_inicio).toLocaleDateString('es-ES')} - {new Date(row.fecha_fin).toLocaleDateString('es-ES')}
        </span>
      )
    },
    {
      key: 'status',
      header: 'Estado',
      render: (row: Campaign) => <StatusBadge status={row.status} />
    }
  ]

  return (
    <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB]">
      {/* Back link & breadcrumbs */}
      <Link href="/sites" className="inline-flex items-center gap-1 text-xs font-bold text-[#0F6E56] hover:underline mb-6 cursor-pointer">
        <ArrowLeft className="w-3.5 h-3.5" />
        Volver a sitios de conservación
      </Link>

      {/* Header Profile Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8 bg-white p-6 rounded-xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)]">
        <div className="flex gap-4 items-start">
          <div className="p-3 bg-[#0F6E56]/10 text-[#0F6E56] rounded-xl border border-[#0F6E56]/20">
            <Compass className="w-7 h-7 stroke-[1.5]" />
          </div>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-xl font-bold text-gray-900 leading-none">{site.name}</h1>
              <span className="text-[10px] font-bold px-2 py-0.5 rounded-full border bg-gray-50 text-gray-500">
                {site.code}
              </span>
            </div>
            <p className="text-xs text-gray-400 font-semibold mt-2 flex items-center gap-1.5">
              <MapPin className="w-3.5 h-3.5 text-gray-400" />
              Región: {site.region} • Coordenadas: Lat: {site.latitude} / Lon: {site.longitude}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3 shrink-0">
          <span className="text-[10px] font-bold text-gray-400 uppercase tracking-wider">Estado Ecológico:</span>
          <StatusBadge status={site.attributes?.status || 'no_data'} />
        </div>
      </div>

      {/* Metrics Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 md:gap-6 mb-8">
        <MetricCard
          title="Temp. Promedio"
          value={avgTemp !== 'Sin Datos' ? `${avgTemp} °C` : 'Sin Datos'}
          icon={<Thermometer className="w-5 h-5" />}
          color="teal"
          loading={false}
        />
        <MetricCard
          title="Máx / Mín Temp."
          value={maxTemp !== '-' ? `${maxTemp} / ${minTemp} °C` : 'Sin Datos'}
          icon={<Activity className="w-5 h-5" />}
          color="amber"
          loading={false}
        />
        <MetricCard
          title="Salinidad Promedio"
          value={avgSal !== 'Sin Datos' ? `${avgSal} PSU` : 'Sin Datos'}
          icon={<Droplet className="w-5 h-5" />}
          color="blue"
          loading={false}
        />
        <MetricCard
          title="Observaciones"
          value={observations.length}
          icon={<Calendar className="w-5 h-5" />}
          color="purple"
          loading={false}
        />
      </div>

      {/* Dynamic Time Series Chart with 95% Confidence Interval (IC 95%) */}
      <div className="bg-white p-6 rounded-xl shadow-[0_1px_3px_rgba(0,0,0,0.03)] border border-gray-100/60 flex flex-col mb-8">
        <div className="flex justify-between items-start mb-6">
          <div>
            <h2 className="text-base font-bold text-gray-800 leading-tight flex items-center gap-2">
              Historial de Salud Térmica de Arrecife
              <span className="inline-flex items-center gap-1 text-[9px] font-bold text-[#0F6E56] bg-[#0F6E56]/10 px-2 py-0.5 rounded border border-[#0F6E56]/20">
                Intervalo de Confianza (IC 95%)
              </span>
            </h2>
            <p className="text-xs text-gray-400 mt-1">Serie temporal de temperatura de agua con banda de dispersión estadística</p>
          </div>
          <div className="p-1 hover:bg-gray-50 rounded-lg text-gray-400 cursor-help" title="La banda sombreada representa el 95% de la dispersión de predicción térmica normal.">
            <Info className="w-4 h-4" />
          </div>
        </div>

        <div className="h-[340px] w-full relative">
          {chartData.length === 0 ? (
            <div className="absolute inset-0 flex items-center justify-center">
              <span className="text-xs text-gray-400 font-semibold">No hay suficientes lecturas térmicas en este sitio para generar la serie histórica.</span>
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={340}>
              <ComposedChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F3F4F6" />
                <XAxis 
                  dataKey="dateStr" 
                  tickLine={false} 
                  axisLine={false} 
                  tick={{ fill: '#9CA3AF', fontSize: 10, fontWeight: 500 }} 
                />
                <YAxis 
                  domain={['auto', 'auto']}
                  tickLine={false} 
                  axisLine={false} 
                  tick={{ fill: '#9CA3AF', fontSize: 10, fontWeight: 500 }} 
                />
                <Tooltip 
                  contentStyle={{ backgroundColor: 'white', borderRadius: '8px', border: '1px solid #E5E7EB', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.05)' }} 
                  labelStyle={{ fontSize: '11px', fontWeight: 600, color: '#374151' }}
                  itemStyle={{ fontSize: '12px', fontWeight: 500 }}
                />
                <Legend iconType="circle" wrapperStyle={{ fontSize: '11px', fontWeight: 600, color: '#4B5563' }} />
                
                {/* 95% Shaded Confidence Interval band Area */}
                <Area 
                  type="monotone" 
                  dataKey="upper95" 
                  name="IC Superior (95%)" 
                  stroke="transparent" 
                  fill="#0F6E56" 
                  fillOpacity={0.06} 
                />
                <Area 
                  type="monotone" 
                  dataKey="lower95" 
                  name="Banda de Confianza 95%" 
                  stroke="transparent" 
                  fill="#0F6E56" 
                  fillOpacity={0.06} 
                />
                
                {/* Historic Temp line */}
                <Line 
                  type="monotone" 
                  dataKey="value" 
                  name="Temperatura Registrada" 
                  stroke="#0F6E56" 
                  strokeWidth={3} 
                  dot={{ r: 2, stroke: '#0F6E56', strokeWidth: 1 }}
                  activeDot={{ r: 5, stroke: 'white', strokeWidth: 2, fill: '#0F6E56' }}
                />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Campaigns list section */}
      <div className="bg-white p-6 rounded-xl border border-gray-100/60 shadow-[0_1px_3px_rgba(0,0,0,0.02)]">
        <h2 className="text-base font-bold text-gray-800 leading-tight mb-1">Campañas Científicas Ejecutadas</h2>
        <p className="text-xs text-gray-400 font-semibold mb-6">Lista histórica de salidas de campo de monitoreo asociadas a este sitio</p>

        {campaigns.length === 0 ? (
          <EmptyState title="Sin Campañas" description="No se han registrado salidas de campo en este inquilino." />
        ) : (
          <DataTable columns={columns} data={campaigns} />
        )}
      </div>
    </main>
  )
}
