'use client'

import React from 'react'
import { AlertCircle, RotateCcw } from 'lucide-react'

interface ErrorStateProps {
  message?: string
  onRetry?: () => void
}

export default function ErrorState({
  message = 'Ocurrió un error al cargar los datos.',
  onRetry,
}: ErrorStateProps) {
  return (
    <div className="flex flex-col items-center justify-center p-8 bg-rose-50/50 border border-rose-100 rounded-[12px] text-center max-w-md mx-auto my-6">
      <div className="w-12 h-12 rounded-full bg-rose-100 flex items-center justify-center text-rose-600 mb-4 shadow-sm">
        <AlertCircle className="w-6 h-6" />
      </div>
      <h3 className="text-base font-bold text-gray-900 mb-1.5">Error de Carga</h3>
      <p className="text-sm text-gray-600 leading-relaxed mb-4">{message}</p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="inline-flex items-center gap-2 px-4 py-2 text-sm font-semibold text-white bg-[#E24B4A] hover:bg-[#d13a39] active:bg-[#c22e2d] rounded-lg transition-colors shadow-sm"
        >
          <RotateCcw className="w-4 h-4" />
          Reintentar
        </button>
      )}
    </div>
  )
}
