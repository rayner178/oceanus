'use client'

import React from 'react'
import { Inbox } from 'lucide-react'

interface EmptyStateProps {
  title?: string
  description?: string
  action?: React.ReactNode
}

export default function EmptyState({
  title = 'No hay datos disponibles',
  description = 'No se encontraron registros en este momento.',
  action,
}: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center p-12 bg-white border border-gray-100 rounded-[12px] text-center max-w-md mx-auto my-6 shadow-[0_1px_3px_rgba(0,0,0,0.02)]">
      <div className="w-16 h-16 rounded-full bg-gray-50 flex items-center justify-center text-gray-400 mb-5 border border-gray-100">
        <Inbox className="w-8 h-8 stroke-[1.5]" />
      </div>
      <h3 className="text-lg font-bold text-gray-900 mb-2">{title}</h3>
      <p className="text-sm text-gray-500 leading-relaxed mb-6">{description}</p>
      {action && <div className="flex justify-center">{action}</div>}
    </div>
  )
}
