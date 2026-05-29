'use client'

import React from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { CoralTrendPoint } from '@/types/impact'
import { Info } from 'lucide-react'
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

interface CoralTrendChartProps {
  trend: CoralTrendPoint[]
}

export default function CoralTrendChart({ trend }: CoralTrendChartProps) {
  const { language } = useLanguage()

  const translations = {
    es: {
      title: "Evolución Histórica de Cobertura Coralina",
      subtitle: "Tendencia de cobertura de coral vivo promedio anual con intervalo de confianza del 95%",
      avgLabel: "Cobertura de Coral Promedio",
      ciLabel: "Banda de Confianza (IC 95%)",
      infoTooltip: "El sombreado representa el 95% de confianza estadística en base a muestreos de transectos anuales.",
      yAxisLabel: "Cobertura (%)"
    },
    en: {
      title: "Historical Coral Cover Evolution",
      subtitle: "Annual average live coral cover trend with 95% statistical confidence interval",
      avgLabel: "Average Coral Cover",
      ciLabel: "Confidence Interval (95% CI)",
      infoTooltip: "Shaded area represents 95% statistical confidence based on annual transect samplings.",
      yAxisLabel: "Coverage (%)"
    }
  }

  const t = translations[language]

  return (
    <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)] flex flex-col font-sans h-full">
      {/* Header */}
      <div className="flex justify-between items-start mb-6">
        <div>
          <h3 className="text-base font-extrabold text-gray-800 leading-tight">
            {t.title}
          </h3>
          <p className="text-[11px] text-gray-400 font-semibold leading-normal mt-1">
            {t.subtitle}
          </p>
        </div>
        <div className="p-1.5 bg-gray-50 rounded-lg text-gray-400 hover:text-[#0F6E56] transition-colors cursor-help" title={t.infoTooltip}>
          <Info className="w-4 h-4" />
        </div>
      </div>

      {/* Chart container */}
      <div className="flex-1 min-h-[280px] w-full relative">
        <ResponsiveContainer width="100%" height={280}>
          <ComposedChart data={trend} margin={{ top: 10, right: 10, left: -22, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F3F4F6" />
            <XAxis 
              dataKey="year" 
              tickLine={false} 
              axisLine={false} 
              tick={{ fill: '#9CA3AF', fontSize: 10, fontWeight: 600 }} 
            />
            <YAxis 
              domain={[0, 40]}
              tickLine={false} 
              axisLine={false} 
              tick={{ fill: '#9CA3AF', fontSize: 10, fontWeight: 600 }} 
            />
            <Tooltip 
              contentStyle={{ backgroundColor: 'white', borderRadius: '8px', border: '1px solid #E5E7EB', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.05)' }} 
              labelStyle={{ fontSize: '11px', fontWeight: 600, color: '#374151' }}
              itemStyle={{ fontSize: '11px', fontWeight: 500 }}
              formatter={(value: any) => [`${Number(value).toFixed(1)}%`]}
            />
            <Legend iconType="circle" wrapperStyle={{ fontSize: '11px', fontWeight: 600, color: '#4B5563', paddingTop: '15px' }} />
            
            {/* 95% Shaded Confidence Interval band Area */}
            <Area 
              type="monotone" 
              dataKey="ci_high" 
              name={t.ciLabel}
              stroke="transparent" 
              fill="#0F6E56" 
              fillOpacity={0.06} 
            />
            <Area 
              type="monotone" 
              dataKey="ci_low" 
              name={t.ciLabel}
              stroke="transparent" 
              fill="#0F6E56" 
              fillOpacity={0.06} 
            />
            
            {/* Historic Avg Coral line */}
            <Line 
              type="monotone" 
              dataKey="mean" 
              name={t.avgLabel} 
              stroke="#0F6E56" 
              strokeWidth={3.5} 
              dot={{ r: 3.5, stroke: '#0F6E56', strokeWidth: 1 }}
              activeDot={{ r: 6.5, stroke: 'white', strokeWidth: 2.5, fill: '#0F6E56' }}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
