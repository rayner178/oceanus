'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

export default function AnalyticsRedirectPage() {
  const router = useRouter()

  useEffect(() => {
    router.replace('/')
  }, [router])

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F9FAFB]">
      <div className="text-center">
        <div className="w-8 h-8 border-4 border-[#0F6E56] border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
        <span className="text-xs font-semibold text-gray-500">Cargando panel principal...</span>
      </div>
    </div>
  )
}
