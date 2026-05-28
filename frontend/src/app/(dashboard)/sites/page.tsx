'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'
import DataTable from '@/components/ui/DataTable'
import StatusBadge from '@/components/ui/StatusBadge'
import EmptyState from '@/components/ui/EmptyState'
import ErrorState from '@/components/ui/ErrorState'
import { MapPin, RefreshCw } from 'lucide-react'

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

export default function SitesPage() {
  const [sites, setSites] = useState<Site[]>([])
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)

  const loadSites = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch('/api/sites')
      if (!res.ok) throw new Error('Error al cargar la lista de sitios.')
      const data = await res.json()
      setSites(data.items || [])
    } catch (err: any) {
      setError(err.message || 'Error de conexión.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadSites()
  }, [])

  const columns = [
    {
      key: 'code',
      header: 'Código',
      render: (row: Site) => <span className="font-bold text-gray-800">{row.code}</span>
    },
    {
      key: 'name',
      header: 'Nombre del Sitio',
      render: (row: Site) => (
        <Link href={`/sites/${row.id}`} className="flex items-center gap-2 hover:underline text-[#0F6E56] font-semibold cursor-pointer">
          <MapPin className="w-4 h-4 text-[#0F6E56] shrink-0" />
          <span>{row.name}</span>
        </Link>
      )
    },
    {
      key: 'region',
      header: 'Región',
      render: (row: Site) => <span className="text-gray-500 font-medium">{row.region}</span>
    },
    {
      key: 'coordinates',
      header: 'Coordenadas',
      render: (row: Site) => (
        <span className="text-gray-500 text-xs font-semibold">
          Lat: {Number(row.latitude).toFixed(4)} • Lon: {Number(row.longitude).toFixed(4)}
        </span>
      )
    },
    {
      key: 'status',
      header: 'Estado Ecológico',
      render: (row: Site) => <StatusBadge status={row.attributes?.status || 'no_data'} />
    }
  ]

  return (
    <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB]">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-bold text-gray-900 leading-none">Sitios de Conservación</h1>
          <p className="text-xs text-gray-400 font-semibold mt-1">Puntos geográficos controlados en la red de monitoreo</p>
        </div>
        <button
          onClick={loadSites}
          className="p-2 border border-gray-200 hover:bg-gray-50 active:bg-gray-100 rounded-lg text-gray-500 bg-white transition-all cursor-pointer"
        >
          <RefreshCw className="w-4 h-4" />
        </button>
      </div>

      {error ? (
        <ErrorState message={error} onRetry={loadSites} />
      ) : loading && sites.length === 0 ? (
        <div className="bg-white rounded-xl border border-gray-100 p-12 text-center animate-pulse flex flex-col items-center">
          <div className="w-12 h-12 rounded-full bg-gray-50 mb-3"></div>
          <div className="h-4 bg-gray-100 rounded w-24 mb-2"></div>
        </div>
      ) : sites.length === 0 ? (
        <EmptyState title="Sin Sitios" description="No hay sitios registrados en este inquilino." />
      ) : (
        <DataTable columns={columns} data={sites} loading={loading} />
      )}
    </main>
  )
}
