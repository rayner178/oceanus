import { useState, useEffect } from 'react'
import { ImpactReportResponse } from '@/types/impact'

export function useImpactData(orgSlug: string = 'fundemar') {
  const [data, setData] = useState<ImpactReportResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState<boolean>(true)

  useEffect(() => {
    let active = true
    async function fetchData() {
      setIsLoading(true)
      setError(null)
      try {
        const response = await fetch(`/api/public/impact-report?org=${orgSlug}`)
        if (!response.ok) {
          throw new Error('Fallo al cargar datos de impacto')
        }
        const json = await response.json()
        if (active) {
          setData(json)
        }
      } catch (err: any) {
        if (active) {
          setError(err.message || 'Error de conexión')
        }
      } finally {
        if (active) {
          setIsLoading(false)
        }
      }
    }

    if (orgSlug) {
      fetchData()
    }
    return () => {
      active = false
    }
  }, [orgSlug])

  return { data, error, isLoading }
}
