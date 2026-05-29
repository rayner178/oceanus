'use client'

import React from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { PrioritySitePoint } from '@/types/impact'
import StatusBadge from '@/components/ui/StatusBadge'
import { 
  ResponsiveContainer, 
  LineChart, 
  Line 
} from 'recharts'

interface SitesTableProps {
  sites: PrioritySitePoint[]
}

export default function SitesTable({ sites }: SitesTableProps) {
  const { language } = useLanguage()

  const translations = {
    es: {
      title: "Sitios Marinos de Conservación Prioritaria",
      subtitle: "Detalle de cobertura, calidad fisicoquímica, calentamiento acumulado y telemetría de temperatura",
      thName: "Sitio",
      thRegion: "Región",
      thCoral: "Coral Vivo",
      thWqi: "Calidad de Agua",
      thDhw: "Estrés DHW",
      thStatus: "Estado",
      thSparkline: "Tendencia Térmica (12m)"
    },
    en: {
      title: "Priority Marine Protected Areas",
      subtitle: "Detailed live coral cover, physicochemical quality, thermal stress and monthly temperature trends",
      thName: "Protected Site",
      thRegion: "Region",
      thCoral: "Coral Cover",
      thWqi: "Water Quality",
      thDhw: "SST Stress (DHW)",
      thStatus: "Status",
      thSparkline: "Thermal Trend (12m)"
    }
  }

  const t = translations[language]

  // Map WQI label to class for standard coloring badge
  const _resolveWqiStatus = (label: string) => {
    const l = label.toLowerCase()
    if (l.includes('excel')) return 'normal'
    if (l.includes('buen') || l.includes('good')) return 'normal'
    if (l.includes('pobr') || l.includes('poor')) return 'warning'
    return 'critical'
  }

  return (
    <div className="bg-white rounded-2xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)] p-6 font-sans">
      {/* Header */}
      <div className="mb-6">
        <h3 className="text-base font-extrabold text-gray-800 leading-tight">
          {t.title}
        </h3>
        <p className="text-[11px] text-gray-400 font-semibold leading-normal mt-1">
          {t.subtitle}
        </p>
      </div>

      {/* Responsive Table */}
      <div className="overflow-x-auto w-full">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="border-b border-gray-100">
              <th className="py-4 px-3 text-gray-400 font-bold uppercase tracking-wider">{t.thName}</th>
              <th className="py-4 px-3 text-gray-400 font-bold uppercase tracking-wider">{t.thRegion}</th>
              <th className="py-4 px-3 text-gray-400 font-bold uppercase tracking-wider text-center">{t.thCoral}</th>
              <th className="py-4 px-3 text-gray-400 font-bold uppercase tracking-wider text-center">{t.thWqi}</th>
              <th className="py-4 px-3 text-gray-400 font-bold uppercase tracking-wider text-center">{t.thDhw}</th>
              <th className="py-4 px-3 text-gray-400 font-bold uppercase tracking-wider text-center">{t.thSparkline}</th>
              <th className="py-4 px-3 text-gray-400 font-bold uppercase tracking-wider text-center">{t.thStatus}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {sites.map((site, index) => {
              const sparklineData = site.temp_sparkline.map((temp, idx) => ({ id: idx, temp }))

              return (
                <tr key={index} className="hover:bg-gray-50/50 transition-colors">
                  {/* Name */}
                  <td className="py-4 px-3 font-bold text-gray-800">{site.name}</td>
                  
                  {/* Region */}
                  <td className="py-4 px-3 text-gray-500 font-medium">{site.region}</td>
                  
                  {/* Coral Pct */}
                  <td className="py-4 px-3 text-center">
                    <span className="font-extrabold text-gray-800">{site.coral_pct}%</span>
                  </td>

                  {/* WQI */}
                  <td className="py-4 px-3 text-center">
                    <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold border ${
                      _resolveWqiStatus(site.wqi_label) === 'normal'
                        ? 'bg-emerald-50 border-emerald-100 text-emerald-600'
                        : _resolveWqiStatus(site.wqi_label) === 'warning'
                        ? 'bg-amber-50 border-amber-100 text-amber-600'
                        : 'bg-rose-50 border-rose-100 text-rose-600'
                    }`}>
                      {site.wqi_label}
                    </span>
                  </td>

                  {/* DHW */}
                  <td className="py-4 px-3 text-center font-bold text-gray-500">
                    {site.dhw.toFixed(1)} °C-wk
                  </td>

                  {/* Temperature Sparkline */}
                  <td className="py-4 px-3 align-middle">
                    <div className="w-[100px] h-[22px] mx-auto">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={sparklineData}>
                          <Line 
                            type="monotone" 
                            dataKey="temp" 
                            stroke="#0F6E56" 
                            strokeWidth={1.8} 
                            dot={false} 
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </td>

                  {/* Status Badge */}
                  <td className="py-4 px-3 text-center align-middle">
                    <StatusBadge status={site.status} />
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
