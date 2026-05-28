'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'
import { MapPin, Activity, Database, Bell, Sun, Compass } from 'lucide-react'
import MetricCard from '@/components/ui/MetricCard'
import SkeletonCard from '@/components/ui/SkeletonCard'
import ErrorState from '@/components/ui/ErrorState'
import { 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer 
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

interface MetricPoint {
  bucket: string
  value: number
}

export default function Dashboard() {
  // Counts states
  const [siteCount, setSiteCount] = useState<number | null>(null)
  const [obsCount, setObsCount] = useState<number | null>(null)
  const [datasetCount, setDatasetCount] = useState<number | null>(null)
  const [alertCount, setAlertCount] = useState<number | null>(null)
  
  // Site list & details for map
  const [sites, setSites] = useState<Site[]>([])
  const [selectedSite, setSelectedSite] = useState<Site | null>(null)
  
  // Charts & analytics states
  const [metrics, setMetrics] = useState<MetricPoint[]>([])
  const [aggregation, setAggregation] = useState<'hourly' | 'daily'>('daily')
  const [dateRange, setDateRange] = useState<number>(90) // days
  
  // UI states
  const [loadingMetrics, setLoadingMetrics] = useState<boolean>(true)
  const [loadingSites, setLoadingSites] = useState<boolean>(true)
  const [errorMetrics, setErrorMetrics] = useState<string | null>(null)

  // Load counts
  useEffect(() => {
    async function loadCounts() {
      try {
        const fetchCount = async (url: string) => {
          const res = await fetch(url)
          if (!res.ok) return 0
          const data = await res.json()
          return data.count || 0
        }

        const [sitesC, obsC, datasetsC, alertsC] = await Promise.all([
          fetchCount('/api/sites/count'),
          fetchCount('/api/observations/count'),
          fetchCount('/api/datasets/count'),
          fetchCount('/api/alerts/count')
        ])

        setSiteCount(sitesC)
        setObsCount(obsC)
        setDatasetCount(datasetsC)
        setAlertCount(alertsC)
      } catch (err) {
        console.error('Error loading counts:', err)
      }
    }
    loadCounts()
  }, [])

  // Load sites list
  const loadSitesList = async () => {
    setLoadingSites(true)
    try {
      const res = await fetch('/api/sites')
      if (!res.ok) throw new Error('Error al cargar sitios')
      const data = await res.json()
      setSites(data.items || [])
      if (data.items?.length > 0) {
        setSelectedSite(data.items[0]) // Select first by default
      }
    } catch (err) {
      console.error(err)
    } finally {
      setLoadingSites(false)
    }
  }

  useEffect(() => {
    loadSitesList()
  }, [])

  // Load metrics series
  const loadMetricsSeries = async () => {
    setLoadingMetrics(true)
    setErrorMetrics(null)
    try {
      const end = new Date()
      const start = new Date()
      start.setDate(end.getDate() - dateRange)

      const url = `/api/analytics/metrics?indicator_code=temperatura&aggregation=${aggregation}&start_at=${start.toISOString()}&end_at=${end.toISOString()}`
      const res = await fetch(url)
      
      if (!res.ok) throw new Error('Error al obtener datos analíticos')
      const data = await res.json()
      
      // Parse points into formatted chart points
      const points = (data.points || []).map((pt: any) => ({
        bucket: new Date(pt.bucket).toLocaleDateString('es-ES', { month: 'short', day: 'numeric' }),
        value: parseFloat(Number(pt.value).toFixed(2))
      })).reverse() // Order oldest to newest
      
      setMetrics(points)
    } catch (err: any) {
      setErrorMetrics(err.message || 'Error de conexión.')
    } finally {
      setLoadingMetrics(false)
    }
  }

  useEffect(() => {
    loadMetricsSeries()
  }, [aggregation, dateRange])

  // Formatter for observation counts (e.g. 128.4K)
  const formatCount = (count: number | null) => {
    if (count === null) return '...'
    if (count >= 1000) {
      return `${(count / 1000).toFixed(1)}K`
    }
    return count.toString()
  }

  // Lat/Lon bounding box for Caribbean SVG coordinates
  // Lat: 17.5 to 19.0, Lon: -70.5 to -69.2
  const mapWidth = 360
  const mapHeight = 240
  
  const getCoordinates = (lat: number, lon: number) => {
    const minLat = 17.5
    const maxLat = 19.0
    const minLon = -70.5
    const maxLon = -69.2

    // Proportional positioning
    const x = ((lon - minLon) / (maxLon - minLon)) * mapWidth
    // SVG y-axis is inverted
    const y = mapHeight - (((lat - minLat) / (maxLat - minLat)) * mapHeight)
    
    return { x, y }
  }

  const getStatusColor = (status?: string) => {
    switch (status?.toLowerCase()) {
      case 'normal': return '#1D9E75'
      case 'warning': return '#BA7517'
      case 'critical': return '#E24B4A'
      default: return '#888780'
    }
  }

  return (
    <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB]">
      {/* Title Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-bold text-gray-900 leading-none">Panel Principal</h1>
          <p className="text-xs text-gray-400 font-semibold mt-1">Dashboard ecológico de conservación</p>
        </div>
        <div className="text-xs font-bold text-[#0F6E56] bg-[#0F6E56]/10 px-3 py-1.5 rounded-lg border border-[#0F6E56]/20">
          En vivo • Caribe
        </div>
      </div>

      {/* Grid of 4 Metric Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 md:gap-6 mb-8">
        <MetricCard
          title="Sitios Activos"
          value={siteCount !== null ? siteCount : '...'}
          trend="up"
          trendValue="12.5%"
          icon={<MapPin className="w-5 h-5" />}
          color="teal"
          loading={siteCount === null}
          href="/sites"
        />
        <MetricCard
          title="Observaciones"
          value={formatCount(obsCount)}
          trend="up"
          trendValue="8.3%"
          icon={<Activity className="w-5 h-5" />}
          color="blue"
          loading={obsCount === null}
          href="/observations"
        />
        <MetricCard
          title="Datasets Guardados"
          value={datasetCount !== null ? datasetCount : '...'}
          trend="neutral"
          trendValue="0.0%"
          icon={<Database className="w-5 h-5" />}
          color="purple"
          loading={datasetCount === null}
          href="/ingestion"
        />
        <MetricCard
          title="Alertas Activas"
          value={alertCount !== null ? alertCount : '...'}
          trend={alertCount && alertCount > 0 ? 'down' : 'up'}
          trendValue={alertCount && alertCount > 0 ? `${alertCount}` : '0'}
          icon={<Bell className="w-5 h-5" />}
          color={alertCount && alertCount > 0 ? 'amber' : 'green'}
          loading={alertCount === null}
          href="/alerts"
        />
      </div>

      {/* Main Charts & Map Panels */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 md:gap-8 items-start">
        {/* Main Chart Panel */}
        <div className="lg:col-span-2 bg-white p-6 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.03)] border border-gray-100/60 flex flex-col h-[460px]">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-6">
            <div>
              <h2 className="text-base font-bold text-gray-800 leading-tight">Temperatura del Agua (°C)</h2>
              <p className="text-xs text-gray-400 mt-0.5">Indicador físico histórico</p>
            </div>
            
            <div className="flex items-center gap-3.5">
              {/* Aggregation switchers */}
              <div className="flex bg-gray-50 border border-gray-200/80 p-0.5 rounded-lg text-xs font-semibold text-gray-500">
                <button
                  onClick={() => setAggregation('daily')}
                  className={`px-2.5 py-1 rounded-md transition-all cursor-pointer ${
                    aggregation === 'daily' ? 'bg-white text-gray-900 shadow-sm' : 'hover:text-gray-900'
                  }`}
                >
                  Diario
                </button>
                <button
                  onClick={() => setAggregation('hourly')}
                  className={`px-2.5 py-1 rounded-md transition-all cursor-pointer ${
                    aggregation === 'hourly' ? 'bg-white text-gray-900 shadow-sm' : 'hover:text-gray-900'
                  }`}
                >
                  Horario
                </button>
              </div>

              {/* Date range selection */}
              <select
                value={dateRange}
                onChange={(e) => setDateRange(Number(e.target.value))}
                className="bg-white border border-gray-200/80 px-2 py-1 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
              >
                <option value={7}>Últimos 7 días</option>
                <option value={30}>Últimos 30 días</option>
                <option value={90}>Últimos 90 días</option>
              </select>
            </div>
          </div>

          <div className="h-[320px] w-full relative">
            {loadingMetrics ? (
              <div className="absolute inset-0 flex flex-col items-center justify-center bg-white/60">
                <div className="h-4 bg-gray-100 rounded w-full max-w-[200px] mb-2 animate-pulse"></div>
                <div className="h-32 bg-gray-50/50 rounded w-full animate-pulse"></div>
              </div>
            ) : errorMetrics ? (
              <div className="absolute inset-0 flex items-center justify-center">
                <ErrorState message={errorMetrics} onRetry={loadMetricsSeries} />
              </div>
            ) : (
              <ResponsiveContainer width="100%" height={320}>
                <LineChart data={metrics} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F3F4F6" />
                  <XAxis 
                    dataKey="bucket" 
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
                    itemStyle={{ fontSize: '12px', color: '#0F6E56', fontWeight: 500 }}
                  />
                  <Line 
                    type="monotone" 
                    dataKey="value" 
                    name="Temp"
                    stroke="#0F6E56" 
                    strokeWidth={2.5} 
                    dot={false}
                    activeDot={{ r: 5, stroke: 'white', strokeWidth: 2, fill: '#0F6E56' }}
                  />
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Map Panel (Right side) */}
        <div className="bg-white p-6 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.03)] border border-gray-100/60 flex flex-col h-[460px] justify-between">
          <div className="flex justify-between items-start">
            <div>
              <h2 className="text-base font-bold text-gray-800 leading-tight">Mapa del Caribe</h2>
              <p className="text-xs text-gray-400 mt-0.5">Ubicaciones y estado del sensorado</p>
            </div>
            <Link href="/sites" className="text-xs font-bold text-[#0F6E56] hover:underline cursor-pointer">
              Ver todos →
            </Link>
          </div>

          {/* Caribbean SVG Interactive Map Representation */}
          <div className="bg-sky-50/50 rounded-lg p-2 flex items-center justify-center relative border border-sky-100/40 mt-4 overflow-hidden h-[240px]">
            {loadingSites ? (
              <div className="absolute inset-0 flex items-center justify-center bg-white/70 animate-pulse">
                <span className="text-xs font-semibold text-gray-400">Dibujando mapa...</span>
              </div>
            ) : (
              <svg width="100%" height="100%" viewBox={`0 0 ${mapWidth} ${mapHeight}`} className="w-full h-full">
                {/* Caribbean sea subtle grid */}
                <line x1="60" y1="0" x2="60" y2={mapHeight} stroke="#E0F2FE" strokeWidth="0.5" strokeDasharray="3 3" />
                <line x1="180" y1="0" x2="180" y2={mapHeight} stroke="#E0F2FE" strokeWidth="0.5" strokeDasharray="3 3" />
                <line x1="300" y1="0" x2="300" y2={mapHeight} stroke="#E0F2FE" strokeWidth="0.5" strokeDasharray="3 3" />
                <line x1="0" y1="80" x2={mapWidth} y2="80" stroke="#E0F2FE" strokeWidth="0.5" strokeDasharray="3 3" />
                <line x1="0" y1="160" x2={mapWidth} y2="160" stroke="#E0F2FE" strokeWidth="0.5" strokeDasharray="3 3" />

                {/* Conceptual Dominican Republic & Puerto Rico Islands outlines for immersion */}
                {/* DR Island conceptual shape */}
                <path 
                  d="M 20,110 Q 50,90 90,100 T 160,115 T 230,120 Q 250,140 210,150 T 130,145 T 70,135 T 20,110 Z" 
                  fill="#E6F4EA" 
                  stroke="#CEEAD6" 
                  strokeWidth="1.5" 
                />
                {/* PR Island shape */}
                <path 
                  d="M 270,125 L 320,127 L 318,140 L 268,138 Z" 
                  fill="#E6F4EA" 
                  stroke="#CEEAD6" 
                  strokeWidth="1.5" 
                />

                <Compass className="w-7 h-7 absolute top-2 right-2 text-slate-300 stroke-[1.2]" />

                {/* Plot sites points */}
                {sites.map((site) => {
                  const { x, y } = getCoordinates(site.latitude, site.longitude)
                  const isSelected = selectedSite?.id === site.id
                  const status = site.attributes?.status || 'no_data'
                  const color = getStatusColor(status)
                  
                  return (
                    <g 
                      key={site.id} 
                      onClick={() => setSelectedSite(site)}
                      className="cursor-pointer group"
                    >
                      {/* Pulse circle for critical status */}
                      {status.toLowerCase() === 'critical' && (
                        <circle 
                          cx={x} 
                          cy={y} 
                          r={isSelected ? 10 : 8} 
                          fill="transparent" 
                          stroke={color} 
                          strokeWidth="2"
                          className="animate-ping"
                          style={{ transformOrigin: `${x}px ${y}px`, animationDuration: '1.5s' }}
                        />
                      )}
                      
                      {/* Outer boundary hover effect */}
                      <circle 
                        cx={x} 
                        cy={y} 
                        r={isSelected ? 7 : 5} 
                        fill={color} 
                        stroke="white" 
                        strokeWidth="1.5"
                        className="transition-all group-hover:scale-125"
                        style={{ transformOrigin: `${x}px ${y}px` }}
                      />
                    </g>
                  )
                })}
              </svg>
            )}
          </div>

          {/* Selected site tooltip display */}
          <div className="bg-gray-50 border border-gray-200/80 rounded-xl p-3.5 mt-4 min-h-[90px] flex flex-col justify-between">
            {selectedSite ? (
              <>
                <div className="flex justify-between items-start">
                  <div>
                    <h4 className="text-xs font-bold text-gray-800 leading-none">{selectedSite.name}</h4>
                    <span className="text-[9px] text-gray-400 font-semibold uppercase tracking-wider block mt-1">
                      Lat: {selectedSite.latitude} • Lon: {selectedSite.longitude}
                    </span>
                  </div>
                  <span 
                    className="text-[10px] font-bold px-2 py-0.5 rounded-full border"
                    style={{ 
                      color: getStatusColor(selectedSite.attributes?.status),
                      borderColor: `${getStatusColor(selectedSite.attributes?.status)}30`,
                      backgroundColor: `${getStatusColor(selectedSite.attributes?.status)}08`
                    }}
                  >
                    {(selectedSite.attributes?.status || 'No Data').toUpperCase()}
                  </span>
                </div>
                <div className="flex justify-between items-center mt-3 pt-2 border-t border-gray-200/50">
                  <p className="text-[10px] text-gray-500 font-medium">Estaciones transmitiendo en vivo.</p>
                  <Link href={`/sites/${selectedSite.id}`} className="text-[10px] font-bold text-[#0F6E56] hover:underline cursor-pointer">
                    Ver perfil →
                  </Link>
                </div>
              </>
            ) : (
              <div className="flex items-center justify-center h-full">
                <span className="text-xs text-gray-400 font-semibold">Selecciona un punto en el mapa</span>
              </div>
            )}
          </div>

          {/* Legends indicator */}
          <div className="flex items-center justify-center gap-4 text-[10px] font-bold text-gray-400 uppercase tracking-wider mt-4">
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-[#1D9E75]"></span>
              <span>Normal</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-[#BA7517]"></span>
              <span>Warning</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-[#E24B4A]"></span>
              <span>Critical</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-[#888780]"></span>
              <span>No Data</span>
            </div>
          </div>
        </div>
      </div>
    </main>
  )
}
