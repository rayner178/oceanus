'use client'

import React from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { WQIDistribution } from '@/types/impact'
import { 
  ResponsiveContainer, 
  PieChart, 
  Pie, 
  Cell, 
  Tooltip, 
  Legend 
} from 'recharts'

interface WQIDonutChartProps {
  distribution: WQIDistribution
}

export default function WQIDonutChart({ distribution }: WQIDonutChartProps) {
  const { language } = useLanguage()

  const translations = {
    es: {
      title: "Distribución de Calidad del Agua",
      subtitle: "Evaluación fisicoquímica acumulada en base al índice WQI",
      excellent: "Excelente",
      good: "Buena",
      poor: "Pobre",
      critical: "Crítica",
      analyses: "Análisis",
      total: "Total"
    },
    en: {
      title: "Water Quality Distribution",
      subtitle: "Physicochemical assessment logged via index classes",
      excellent: "Excellent",
      good: "Good",
      poor: "Poor",
      critical: "Critical",
      analyses: "Analyses",
      total: "Total"
    }
  }

  const t = translations[language]

  const chartData = [
    { name: t.excellent, value: distribution.excellent, color: '#0F6E56' }, // Teal
    { name: t.good, value: distribution.good, color: '#38BDF8' },           // Sky Blue
    { name: t.poor, value: distribution.poor, color: '#EF9F27' },           // Amber (Warning)
    { name: t.critical, value: distribution.critical, color: '#D85A30' }     // Red (Critical)
  ].filter(d => d.value > 0) // Hide empty classes

  const totalAnalyses = chartData.reduce((acc, curr) => acc + curr.value, 0)

  return (
    <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)] flex flex-col font-sans h-full">
      {/* Header */}
      <div>
        <h3 className="text-base font-extrabold text-gray-800 leading-tight">
          {t.title}
        </h3>
        <p className="text-[11px] text-gray-400 font-semibold leading-normal mt-1 mb-6">
          {t.subtitle}
        </p>
      </div>

      {/* Donut Chart Container */}
      <div className="flex-1 min-h-[220px] w-full relative flex items-center justify-center">
        {totalAnalyses === 0 ? (
          <span className="text-xs text-gray-400 font-semibold">No hay suficientes análisis</span>
        ) : (
          <div className="h-[220px] w-full relative">
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={chartData}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={80}
                  paddingAngle={3}
                  dataKey="value"
                >
                  {chartData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip 
                  contentStyle={{ backgroundColor: 'white', borderRadius: '8px', border: '1px solid #E5E7EB', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.05)' }}
                  itemStyle={{ fontSize: '11px', fontWeight: 500 }}
                />
                <Legend 
                  layout="horizontal" 
                  align="center" 
                  verticalAlign="bottom" 
                  iconType="circle"
                  iconSize={8}
                  wrapperStyle={{ fontSize: '10px', fontWeight: 600, color: '#4B5563', paddingTop: '10px' }} 
                />
              </PieChart>
            </ResponsiveContainer>
            
            {/* Centered Donut label */}
            <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none mb-6">
              <span className="text-xl font-black text-gray-900 leading-none">{totalAnalyses}</span>
              <span className="text-[9px] font-bold text-gray-400 uppercase tracking-wider mt-1">{t.analyses}</span>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
