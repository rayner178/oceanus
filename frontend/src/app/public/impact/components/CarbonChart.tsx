'use client'

import React from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { CarbonEcosystemPoint } from '@/types/impact'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import { Leaf } from 'lucide-react'

interface CarbonChartProps {
  history: CarbonEcosystemPoint[]
}

export default function CarbonChart({ history }: CarbonChartProps) {
  const { language } = useLanguage()

  const translations = {
    es: {
      title: "Acumulación de Carbono Azul",
      subtitle: "Historial estimado de toneladas de CO₂ capturadas y almacenadas por tipo de ecosistema marino",
      mangroves: "Manglares",
      seagrass: "Pastos Marinos",
      total: "Total acumulado",
      yLabel: "CO₂ Almacenado (t)",
      infoTooltip: "El carbono azul es capturado por manglares y pastos marinos, almacenando CO₂ hasta 10 veces más rápido que los bosques terrestres."
    },
    en: {
      title: "Blue Carbon Accumulation",
      subtitle: "Estimated historical metric tons of CO₂ captured and stored by marine ecosystem type",
      mangroves: "Mangroves",
      seagrass: "Seagrasses",
      total: "Total accumulated",
      yLabel: "CO₂ Sequestered (t)",
      infoTooltip: "Blue carbon is captured by mangroves and seagrasses, storing CO₂ up to 10 times faster than terrestrial forests."
    }
  }

  const t = translations[language]

  return (
    <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)] flex flex-col font-sans h-full">
      {/* Header */}
      <div className="flex justify-between items-start mb-6">
        <div>
          <h3 className="text-base font-extrabold text-gray-800 leading-tight flex items-center gap-2">
            <Leaf className="w-5 h-5 text-[#0F6E56]" />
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
          💡
        </div>
      </div>

      {/* Chart */}
      <div className="flex-1 min-h-[280px] w-full relative">
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={history} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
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
                name === 'mangroves' ? t.mangroves : t.seagrass
              ]}
            />
            <Legend 
              iconType="circle" 
              formatter={(value: any) => (value === 'mangroves' ? t.mangroves : t.seagrass)}
              wrapperStyle={{ fontSize: '11px', fontWeight: 600, color: '#4B5563', paddingTop: '15px' }} 
            />
            
            {/* Stacked Bars */}
            <Bar 
              dataKey="mangroves" 
              name="mangroves"
              stackId="carbon" 
              fill="#0F6E56" 
              radius={[0, 0, 4, 4]} 
            />
            <Bar 
              dataKey="seagrass" 
              name="seagrass"
              stackId="carbon" 
              fill="#0D9488" 
              radius={[4, 4, 0, 0]} 
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
