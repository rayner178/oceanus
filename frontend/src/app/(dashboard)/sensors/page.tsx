'use client'

import { useState, useEffect } from 'react'
import DataTable from '@/components/ui/DataTable'
import StatusBadge from '@/components/ui/StatusBadge'
import EmptyState from '@/components/ui/EmptyState'
import ErrorState from '@/components/ui/ErrorState'
import { Cpu, RefreshCw } from 'lucide-react'

interface Sensor {
  id: string
  station_id: string
  sensor_type: string
  serial_number: string | null
  status: string
  installed_at: string | null
  calibration_due_at: string | null
}

export default function SensorsPage() {
  const [sensors, setSensors] = useState<Sensor[]>([])
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)

  const loadSensors = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch('/api/sensors')
      if (!res.ok) throw new Error('Error al cargar la lista de sensores.')
      const data = await res.json()
      setSensors(data || [])
    } catch (err: any) {
      setError(err.message || 'Error de conexión.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadSensors()
  }, [])

  const columns = [
    {
      key: 'serial_number',
      header: 'Número de Serie',
      render: (row: Sensor) => <span className="font-bold text-gray-800">{row.serial_number || 'S/N'}</span>
    },
    {
      key: 'sensor_type',
      header: 'Tipo de Sensor',
      render: (row: Sensor) => (
        <div className="flex items-center gap-2">
          <Cpu className="w-4 h-4 text-[#0F6E56]" />
          <span className="font-semibold text-gray-800 capitalize">{row.sensor_type}</span>
        </div>
      )
    },
    {
      key: 'installed_at',
      header: 'Instalado el',
      render: (row: Sensor) => (
        <span className="text-gray-500 font-medium">
          {row.installed_at ? new Date(row.installed_at).toLocaleDateString('es-ES') : 'N/A'}
        </span>
      )
    },
    {
      key: 'calibration_due_at',
      header: 'Vence Calibración',
      render: (row: Sensor) => (
        <span className="text-gray-500 text-xs font-semibold">
          {row.calibration_due_at ? new Date(row.calibration_due_at).toLocaleDateString('es-ES') : 'N/A'}
        </span>
      )
    },
    {
      key: 'status',
      header: 'Estado',
      render: (row: Sensor) => <StatusBadge status={row.status} />
    }
  ]

  return (
    <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB]">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-bold text-gray-900 leading-none">Sensores Oceanográficos</h1>
          <p className="text-xs text-gray-400 font-semibold mt-1">Dispositivos y sondas activas en boyas de monitoreo</p>
        </div>
        <button
          onClick={loadSensors}
          className="p-2 border border-gray-200 hover:bg-gray-50 active:bg-gray-100 rounded-lg text-gray-500 bg-white transition-all cursor-pointer"
        >
          <RefreshCw className="w-4 h-4" />
        </button>
      </div>

      {error ? (
        <ErrorState message={error} onRetry={loadSensors} />
      ) : loading && sensors.length === 0 ? (
        <div className="bg-white rounded-xl border border-gray-100 p-12 text-center animate-pulse flex flex-col items-center">
          <div className="w-12 h-12 rounded-full bg-gray-50 mb-3"></div>
          <div className="h-4 bg-gray-100 rounded w-24 mb-2"></div>
        </div>
      ) : sensors.length === 0 ? (
        <EmptyState title="Sin Sensores" description="No hay sensores registrados en este inquilino." />
      ) : (
        <DataTable columns={columns} data={sensors} loading={loading} />
      )}
    </main>
  )
}
