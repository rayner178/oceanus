'use client'

import React from 'react'
import Link from 'next/link'

interface MetricCardProps {
  title: string
  value: string | number
  trend?: 'up' | 'down' | 'neutral'
  trendValue?: string
  icon?: React.ReactNode
  color?: 'teal' | 'blue' | 'purple' | 'amber' | 'green'
  loading?: boolean
  href?: string
}

export default function MetricCard({
  title,
  value,
  trend,
  trendValue,
  icon,
  color = 'teal',
  loading = false,
  href,
}: MetricCardProps) {
  if (loading) {
    return (
      <div className="bg-white p-6 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.05)] border border-gray-100 flex flex-col justify-between h-[140px] animate-pulse">
        <div className="flex justify-between items-start">
          <div className="h-4 bg-gray-200 rounded w-24"></div>
          <div className="w-10 h-10 bg-gray-200 rounded-lg"></div>
        </div>
        <div className="space-y-2 mt-4">
          <div className="h-8 bg-gray-200 rounded w-20"></div>
          <div className="h-3 bg-gray-200 rounded w-32"></div>
        </div>
      </div>
    )
  }

  const colorClasses = {
    teal: {
      bg: 'bg-teal-50',
      text: 'text-teal-700',
      border: 'border-teal-100',
      accent: '#0F6E56',
    },
    blue: {
      bg: 'bg-blue-50',
      text: 'text-blue-700',
      border: 'border-blue-100',
      accent: '#3B82F6',
    },
    purple: {
      bg: 'bg-purple-50',
      text: 'text-purple-700',
      border: 'border-purple-100',
      accent: '#8B5CF6',
    },
    amber: {
      bg: 'bg-amber-50',
      text: 'text-amber-700',
      border: 'border-amber-100',
      accent: '#BA7517',
    },
    green: {
      bg: 'bg-green-50',
      text: 'text-green-700',
      border: 'border-green-100',
      accent: '#1D9E75',
    },
  }

  const selectedColor = colorClasses[color] || colorClasses.teal

  // Mini sparkline mock line path
  const sparklinePath = trend === 'up' 
    ? 'M 0 15 Q 10 5, 20 18 T 40 2'
    : trend === 'down'
    ? 'M 0 2 Q 10 15, 20 5 T 40 18'
    : 'M 0 10 Q 15 10, 30 10 T 40 10'

  return (
    <div className="bg-white p-6 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.04)] hover:shadow-[0_4px_12px_rgba(0,0,0,0.05)] border border-gray-100 transition-all flex flex-col justify-between h-[140px]">
      <div className="flex justify-between items-start">
        <div className="flex flex-col min-w-0">
          <span className="text-sm font-medium text-gray-500 truncate">{title}</span>
          {href && (
            <Link href={href} className="text-[10px] font-bold text-[#0F6E56] hover:underline mt-0.5 w-max">
              Ver todos →
            </Link>
          )}
        </div>
        <div className={`w-10 h-10 rounded-lg flex items-center justify-center shrink-0 ${selectedColor.bg} ${selectedColor.text} border ${selectedColor.border}`}>
          {icon}
        </div>
      </div>

      <div className="flex items-end justify-between mt-4">
        <div>
          <span className="text-2xl font-bold text-gray-900 leading-none">{value}</span>
          <div className="flex items-center gap-1.5 mt-1.5">
            {trend && (
              <span className={`text-xs font-semibold flex items-center ${
                trend === 'up' ? 'text-emerald-600' : trend === 'down' ? 'text-rose-600' : 'text-gray-500'
              }`}>
                {trend === 'up' ? '↑' : trend === 'down' ? '↓' : '•'} {trendValue}
              </span>
            )}
            <span className="text-xs text-gray-400">vs anterior</span>
          </div>
        </div>

        {/* Mini sparkline */}
        <div className="w-12 h-6 flex items-end">
          <svg className="w-full h-full overflow-visible" viewBox="0 0 40 20">
            <path
              d={sparklinePath}
              fill="none"
              stroke={trend === 'up' ? '#1D9E75' : trend === 'down' ? '#E24B4A' : '#888780'}
              strokeWidth="2"
              strokeLinecap="round"
            />
          </svg>
        </div>
      </div>
    </div>
  )
}
