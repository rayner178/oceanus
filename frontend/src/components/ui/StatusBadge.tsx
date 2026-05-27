'use client'

import React from 'react'
import { CheckCircle2, AlertTriangle, AlertOctagon, HelpCircle, Loader2 } from 'lucide-react'

type StatusType = 'normal' | 'warning' | 'critical' | 'no_data' | 'processing' | 'completed' | 'failed'

interface StatusBadgeProps {
  status: StatusType | string
}

export default function StatusBadge({ status }: StatusBadgeProps) {
  const normStatus = (status || '').toLowerCase() as StatusType

  const configs: Record<StatusType, { label: string; bg: string; text: string; border: string; icon: React.ReactNode }> = {
    normal: {
      label: 'Normal',
      bg: 'bg-[#1D9E75]/10',
      text: 'text-[#1D9E75]',
      border: 'border-[#1D9E75]/20',
      icon: <CheckCircle2 className="w-3.5 h-3.5" />,
    },
    warning: {
      label: 'Warning',
      bg: 'bg-[#BA7517]/10',
      text: 'text-[#BA7517]',
      border: 'border-[#BA7517]/20',
      icon: <AlertTriangle className="w-3.5 h-3.5" />,
    },
    critical: {
      label: 'Critical',
      bg: 'bg-[#E24B4A]/10',
      text: 'text-[#E24B4A]',
      border: 'border-[#E24B4A]/20',
      icon: <AlertOctagon className="w-3.5 h-3.5" />,
    },
    no_data: {
      label: 'No Data',
      bg: 'bg-[#888780]/10',
      text: 'text-[#888780]',
      border: 'border-[#888780]/20',
      icon: <HelpCircle className="w-3.5 h-3.5" />,
    },
    processing: {
      label: 'Procesando',
      bg: 'bg-blue-50',
      text: 'text-blue-600',
      border: 'border-blue-100',
      icon: <Loader2 className="w-3.5 h-3.5 animate-spin" />,
    },
    completed: {
      label: 'Completado',
      bg: 'bg-emerald-50',
      text: 'text-emerald-600',
      border: 'border-emerald-100',
      icon: <CheckCircle2 className="w-3.5 h-3.5" />,
    },
    failed: {
      label: 'Fallido',
      bg: 'bg-rose-50',
      text: 'text-rose-600',
      border: 'border-rose-100',
      icon: <AlertOctagon className="w-3.5 h-3.5" />,
    },
  }

  const current = configs[normStatus] || {
    label: status,
    bg: 'bg-gray-50',
    text: 'text-gray-600',
    border: 'border-gray-100',
    icon: <HelpCircle className="w-3.5 h-3.5" />,
  }

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border ${current.bg} ${current.text} ${current.border}`}>
      {current.icon}
      {current.label}
    </span>
  )
}
