'use client'

import React, { useState } from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { PrioritySitePoint } from '@/types/impact'
import { Compass, X, Activity, ShieldAlert, Heart, Droplets, Thermometer } from 'lucide-react'
import { LineChart, Line, ResponsiveContainer, XAxis, YAxis, Tooltip } from 'recharts'

interface SiteGalleryProps {
  sites: PrioritySitePoint[]
}

export default function SiteGallery({ sites }: SiteGalleryProps) {
  const { language } = useLanguage()
  const [selectedSite, setSelectedSite] = useState<PrioritySitePoint | null>(null)

  const translations = {
    es: {
      title: "Galería de Sitios de Conservación",
      subtitle: "Haz clic en cualquier santuario coralino para inspeccionar sus parámetros en tiempo real",
      exploreBtn: "Explorar Parámetros",
      coralCover: "Cobertura de Coral Vivo",
      waterQuality: "Calidad de Agua (ICA)",
      thermalStress: "Estrés Térmico (DHW)",
      status: "Estado de Salud",
      tempTrend: "Tendencia de Temperatura Semanal (°C)",
      close: "Cerrar",
      normal: "Estable / Óptimo",
      warning: "Alerta de Estrés",
      critical: "Blanqueamiento Crítico",
      region: "Región"
    },
    en: {
      title: "Conservation Site Gallery",
      subtitle: "Click on any coral sanctuary to inspect its parameters in real time",
      exploreBtn: "Explore Parameters",
      coralCover: "Live Coral Cover",
      waterQuality: "Water Quality (WQI)",
      thermalStress: "Thermal Stress (DHW)",
      status: "Health Status",
      tempTrend: "Weekly Temperature Trend (°C)",
      close: "Close",
      normal: "Stable / Optimal",
      warning: "Stress Warning",
      critical: "Critical Bleaching",
      region: "Region"
    }
  }

  const t = translations[language]

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'normal': return 'bg-emerald-50 text-emerald-700 border-emerald-100'
      case 'warning': return 'bg-amber-50 text-amber-700 border-amber-100'
      case 'critical': return 'bg-rose-50 text-rose-700 border-rose-100'
      default: return 'bg-gray-50 text-gray-700 border-gray-100'
    }
  }

  const getStatusText = (status: string) => {
    switch (status) {
      case 'normal': return t.normal
      case 'warning': return t.warning
      case 'critical': return t.critical
      default: return status
    }
  }

  return (
    <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)] flex flex-col font-sans h-full">
      {/* Header */}
      <div className="mb-6">
        <h3 className="text-base font-extrabold text-gray-800 leading-tight flex items-center gap-2">
          <Compass className="w-5 h-5 text-[#0F6E56]" />
          {t.title}
        </h3>
        <p className="text-[11px] text-gray-400 font-semibold leading-normal mt-1">
          {t.subtitle}
        </p>
      </div>

      {/* Grid of Site Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 flex-1">
        {sites.map((site, idx) => (
          <div 
            key={idx}
            onClick={() => setSelectedSite(site)}
            className="group cursor-pointer p-4 bg-[#F9FAFB] hover:bg-white hover:shadow-lg hover:border-[#0F6E56]/30 border border-gray-100 rounded-xl transition-all duration-300 flex flex-col justify-between gap-4"
          >
            <div>
              <div className="flex justify-between items-start">
                <h4 className="text-sm font-extrabold text-gray-800 group-hover:text-[#0F6E56] transition-colors leading-tight">
                  {site.name}
                </h4>
                <span className={`text-[9px] font-extrabold px-2 py-0.5 rounded-full border ${getStatusColor(site.status)}`}>
                  {getStatusText(site.status)}
                </span>
              </div>
              <p className="text-[10px] text-gray-400 font-semibold mt-1">
                📍 {site.region}
              </p>
            </div>

            <div className="flex justify-between items-center text-[10px] font-semibold text-gray-500 bg-white/50 group-hover:bg-gray-50/50 p-2 rounded-lg transition-colors border border-gray-100/50">
              <span className="flex items-center gap-1">
                <Heart className="w-3.5 h-3.5 text-[#0F6E56]" />
                {site.coral_pct.toFixed(1)}%
              </span>
              <span className="flex items-center gap-1">
                <Droplets className="w-3.5 h-3.5 text-blue-500" />
                {site.wqi_label}
              </span>
              <span className="flex items-center gap-1">
                <Thermometer className="w-3.5 h-3.5 text-orange-500" />
                {site.dhw.toFixed(1)} DHW
              </span>
            </div>
          </div>
        ))}
      </div>

      {/* Interactive Detail Modal */}
      {selectedSite && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white w-full max-w-lg rounded-2xl shadow-2xl border border-gray-100 overflow-hidden relative animate-in fade-in zoom-in-95 duration-200">
            {/* Close button */}
            <button 
              onClick={() => setSelectedSite(null)}
              className="absolute top-4 right-4 p-2 text-gray-400 hover:text-gray-600 rounded-full hover:bg-gray-100 transition-all"
            >
              <X className="w-4 h-4" />
            </button>

            {/* Content */}
            <div className="p-6 space-y-6">
              <div>
                <span className="text-[10px] text-[#0F6E56] font-bold uppercase tracking-wider">
                  {t.region}: {selectedSite.region}
                </span>
                <h3 className="text-lg font-extrabold text-gray-900 leading-tight mt-1">
                  {selectedSite.name}
                </h3>
              </div>

              {/* Grid indicators */}
              <div className="grid grid-cols-3 gap-3">
                <div className="p-3 bg-emerald-50/30 border border-emerald-100/20 rounded-xl flex flex-col">
                  <span className="text-[9px] text-gray-400 font-semibold">{t.coralCover}</span>
                  <span className="text-base font-extrabold text-[#0F6E56] mt-1">{selectedSite.coral_pct.toFixed(1)}%</span>
                </div>
                <div className="p-3 bg-blue-50/30 border border-blue-100/20 rounded-xl flex flex-col">
                  <span className="text-[9px] text-gray-400 font-semibold">{t.waterQuality}</span>
                  <span className="text-base font-extrabold text-blue-600 mt-1">{selectedSite.wqi_label}</span>
                </div>
                <div className="p-3 bg-orange-50/30 border border-orange-100/20 rounded-xl flex flex-col">
                  <span className="text-[9px] text-gray-400 font-semibold">{t.thermalStress}</span>
                  <span className="text-base font-extrabold text-orange-600 mt-1">{selectedSite.dhw.toFixed(1)} °C-w</span>
                </div>
              </div>

              {/* Health status alert card */}
              <div className={`p-4 rounded-xl border flex gap-3 items-center ${getStatusColor(selectedSite.status)}`}>
                <ShieldAlert className="w-5 h-5 flex-shrink-0" />
                <div>
                  <h4 className="text-xs font-bold leading-tight">{t.status}: {getStatusText(selectedSite.status)}</h4>
                  <p className="text-[10px] opacity-80 mt-0.5 leading-normal">
                    {selectedSite.status === 'normal' 
                      ? 'Este santuario se encuentra en condiciones óptimas y resilientes de temperatura y salinidad.' 
                      : selectedSite.status === 'warning' 
                      ? 'Nuestros sensores detectan anomalías de temperatura. El monitoreo preventivo se ha intensificado.' 
                      : 'Nivel crítico. Se activaron protocolos de sombreado y rescate de micro-fragmentos genéticos.'}
                  </p>
                </div>
              </div>

              {/* Sparkline Expanded Chart */}
              <div>
                <h4 className="text-xs font-bold text-gray-700 leading-tight mb-3 flex items-center gap-1.5">
                  <Activity className="w-4 h-4 text-[#0F6E56]" />
                  {t.tempTrend}
                </h4>
                <div className="h-32 w-full bg-gray-50/50 rounded-xl p-3 border border-gray-100">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={selectedSite.temp_sparkline.map((val, idx) => ({ week: `W${idx+1}`, temp: val }))}>
                      <XAxis dataKey="week" hide />
                      <YAxis domain={['dataMin - 1', 'dataMax + 1']} hide />
                      <Tooltip 
                        contentStyle={{ backgroundColor: 'white', borderRadius: '6px', border: '1px solid #E5E7EB', padding: '4px 8px' }}
                        itemStyle={{ fontSize: '10px', color: '#0F6E56', fontWeight: 600 }}
                        labelStyle={{ display: 'none' }}
                      />
                      <Line 
                        type="monotone" 
                        dataKey="temp" 
                        stroke="#0F6E56" 
                        strokeWidth={2.5} 
                        dot={{ r: 2 }} 
                        activeDot={{ r: 4 }} 
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Footer btn */}
              <div className="flex justify-end pt-2">
                <button 
                  onClick={() => setSelectedSite(null)}
                  className="px-4 py-2 bg-[#0F6E56] hover:bg-[#0A4D3C] text-white text-xs font-bold rounded-lg shadow-sm hover:shadow transition-all"
                >
                  {t.close}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
