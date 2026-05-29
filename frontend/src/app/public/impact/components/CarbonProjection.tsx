'use client'

import React from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { CarbonProjectionPoint } from '@/types/impact'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import { TrendingUp } from 'lucide-react'

interface CarbonProjectionProps {
  projection: CarbonProjectionPoint[]
}

export default function CarbonProjection({ projection }: CarbonProjectionProps) {
  const { language } = useLanguage()

  const translations = {
    es: {
      title: "Proyección de Secuestro de Carbono",
      subtitle: "Escenarios proyectados de secuestro acumulado de CO₂ a 10 años en base a esfuerzos de restauración",
      optimistic: "Escenario Optimista (Alta densidad)",
      base: "Escenario Base (Restauración planeada)",
      conservative: "Escenario Conservador (Mantenimiento)",
      yLabel: "CO₂ Proyectado (t)",
      infoTooltip: "El modelo simula el impacto de la tasa de restauración de hábitats marinos frente a factores de estrés ambiental en la bahía."
    },
    en: {
      title: "Carbon Sequestration Projection",
      subtitle: "10-year projected scenarios of cumulative CO₂ sequestration based on restoration efforts",
      optimistic: "Optimistic Scenario (High density)",
      base: "Base Scenario (Planned restoration)",
      conservative: "Conservative Scenario (Maintenance)",
      yLabel: "Projected CO₂ (t)",
      infoTooltip: "The model simulates the impact of marine habitat restoration rates vs environmental stressors in the bay."
    }
  }

  const t = translations[language]

  return (
    <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)] flex flex-col font-sans h-full">
      {/* Header */}
      <div className="flex justify-between items-start mb-6">
        <div>
          <h3 className="text-base font-extrabold text-gray-800 leading-tight flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-[#0F6E56]" />
            {t.title}
          </h3>
          <p className="text-[11px] text-gray-400 font-semibold leading-normal mt-1">
            {t.subtitle}
          </p>
        </div>
        <div 
          className="p-1.5 bg-gray-50 rounded-lg text-gray-400 hover:text-[#0F6E56] transition-colors cursor-help" 
          title={t.infoTooltip}
        >
          📈
        </div>
      </div>

      {/* Chart */}
      <div className="flex-1 min-h-[280px] w-full relative">
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={projection} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#F3F4F6" />
            <XAxis 
              dataKey="year" 
              tickLine={false} 
              axisLine={false} 
              tick={{ fill: '#9CA3AF', fontSize: 10, fontWeight: 600 }} 
            />
            <YAxis 
              tickLine={false} 
              axisLine={false} 
              tick={{ fill: '#9CA3AF', fontSize: 10, fontWeight: 600 }} 
            />
            <Tooltip 
              contentStyle={{ backgroundColor: 'white', borderRadius: '8px', border: '1px solid #E5E7EB', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.05)' }} 
              labelStyle={{ fontSize: '11px', fontWeight: 600, color: '#374151' }}
              itemStyle={{ fontSize: '11px', fontWeight: 500 }}
              formatter={(value: any, name: any) => [
                `${Number(value).toLocaleString()} t CO₂`,
                name === 'optimistic' ? t.optimistic : name === 'base' ? t.base : t.conservative
              ]}
            />
            <Legend 
              iconType="circle" 
              formatter={(value: any) => (value === 'optimistic' ? t.optimistic : value === 'base' ? t.base : t.conservative)}
              wrapperStyle={{ fontSize: '10px', fontWeight: 600, color: '#4B5563', paddingTop: '15px' }} 
            />
            
            {/* Optimistic Scenario (Emerald Green) */}
            <Line 
              type="monotone" 
              dataKey="optimistic" 
              name="optimistic" 
              stroke="#10B981" 
              strokeWidth={2.5} 
              dot={{ r: 2.5 }}
              activeDot={{ r: 5 }}
            />
            {/* Base Scenario (Teal Theme Accent) */}
            <Line 
              type="monotone" 
              dataKey="base" 
              name="base" 
              stroke="#0F6E56" 
              strokeWidth={3} 
              dot={{ r: 3 }}
              activeDot={{ r: 6 }}
            />
            {/* Conservative Scenario (Amber/Orange) */}
            <Line 
              type="monotone" 
              dataKey="conservative" 
              name="conservative" 
              stroke="#F59E0B" 
              strokeWidth={2} 
              dot={{ r: 2 }}
              activeDot={{ r: 4 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
