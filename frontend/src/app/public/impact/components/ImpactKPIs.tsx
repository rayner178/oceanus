'use client'

import React from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { KPIDeltas } from '@/types/impact'
import { 
  Compass, 
  Activity, 
  TrendingUp, 
  Leaf, 
  AlertTriangle, 
  Eye, 
  ArrowUpRight, 
  ArrowDownRight 
} from 'lucide-react'

interface ImpactKPIsProps {
  kpis: KPIDeltas
}

export default function ImpactKPIs({ kpis }: ImpactKPIsProps) {
  const { language } = useLanguage()

  const translations = {
    es: {
      headerTitle: "Nuestras Métricas de Impacto Ecológico",
      headerDesc: "Datos e indicadores agregados y validados científicamente en tiempo real.",
      sitesTitle: "Sitios Protegidos",
      sitesDesc: "Áreas marinas protegidas monitoreadas de forma constante.",
      coralTitle: "Cobertura de Coral",
      coralDesc: "Porcentaje promedio de cobertura de arrecife de coral vivo.",
      co2Title: "Carbono Azul Capturado",
      co2Desc: "Toneladas de dióxido de carbono fijadas por ecosistemas costeros.",
      restoredTitle: "Área de Restauración",
      restoredDesc: "Hectáreas totales restauradas de manglares y pastos marinos.",
      alertsTitle: "Alertas Ecológicas",
      alertsDesc: "Incidentes o anomalías ecológicas detectadas en los últimos 12 meses.",
      speciesTitle: "Especies Registradas",
      speciesDesc: "Conteo de especies marinas endémicas y amenazadas catalogadas.",
      vsPrevious: "vs año anterior"
    },
    en: {
      headerTitle: "Our Ecological Impact Metrics",
      headerDesc: "Scientifically validated aggregates and indicators tracked in real time.",
      sitesTitle: "Protected Sites",
      sitesDesc: "Marine protected areas monitored constantly by our scientific teams.",
      coralTitle: "Live Coral Cover",
      coralDesc: "Average percentage of live, healthy reef-building coral coverage.",
      co2Title: "CO₂ Sequestered",
      co2Desc: "Metric tonnes of carbon dioxide captured by coastal blue carbon sinks.",
      restoredTitle: "Restored Habitats",
      restoredDesc: "Total combined hectares of red mangroves and seagrass meadows restored.",
      alertsTitle: "Ecological Alerts",
      alertsDesc: "Ecosystem anomalies or pollution incidents flagged in the last 12 months.",
      speciesTitle: "Species Logged",
      speciesDesc: "Unique endemic and critically endangered marine species documented.",
      vsPrevious: "vs previous year"
    }
  }

  const t = translations[language]

  // Render delta badge helper
  const renderDelta = (val: number, invertColor: boolean = false) => {
    if (val === 0) return null
    const isPositive = val > 0
    const absVal = Math.abs(val).toFixed(1)
    
    // Determine color
    let isGood = isPositive
    if (invertColor) {
      isGood = !isPositive // Lower alerts is better!
    }

    return (
      <span className={`inline-flex items-center gap-0.5 px-2 py-0.5 rounded-full text-[10px] font-bold border transition-colors ${
        isGood 
          ? 'bg-emerald-50 border-emerald-100 text-emerald-600' 
          : 'bg-rose-50 border-rose-100 text-rose-600'
      }`}>
        {isPositive ? <ArrowUpRight className="w-3 h-3" /> : <ArrowDownRight className="w-3 h-3" />}
        {absVal}%
      </span>
    )
  }

  return (
    <section className="py-20 px-4 bg-white border-y border-gray-100 font-sans">
      <div className="max-w-7xl mx-auto">
        {/* Section Header */}
        <div className="text-center mb-16">
          <h2 className="text-2xl sm:text-3xl font-extrabold text-gray-900 leading-tight">
            {t.headerTitle}
          </h2>
          <p className="text-xs text-gray-400 font-semibold mt-2.5 max-w-lg mx-auto">
            {t.headerDesc}
          </p>
        </div>

        {/* 6-Card Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 md:gap-8">
          {/* 1. Sites Monitored */}
          <div className="bg-[#F9FAFB]/30 border border-gray-100 p-6 rounded-2xl flex flex-col gap-4 hover:shadow-md hover:border-gray-200/60 transition-all duration-300">
            <div className="flex justify-between items-start">
              <div className="p-3 bg-[#0F6E56]/10 text-[#0F6E56] rounded-xl border border-[#0F6E56]/15">
                <Compass className="w-5 h-5" />
              </div>
              <div className="flex items-center gap-1.5 text-right">
                {renderDelta(kpis.sites_monitored_delta_pct)}
                <span className="text-[9px] text-gray-400 font-bold uppercase tracking-wider">{t.vsPrevious}</span>
              </div>
            </div>
            <div>
              <span className="text-3xl font-black text-gray-900 leading-none">{kpis.sites_monitored}</span>
              <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider mt-2">{t.sitesTitle}</h3>
              <p className="text-[11px] text-gray-400 leading-relaxed font-semibold mt-2.5">{t.sitesDesc}</p>
            </div>
          </div>

          {/* 2. Live Coral Cover */}
          <div className="bg-[#F9FAFB]/30 border border-gray-100 p-6 rounded-2xl flex flex-col gap-4 hover:shadow-md hover:border-gray-200/60 transition-all duration-300">
            <div className="flex justify-between items-start">
              <div className="p-3 bg-[#0F6E56]/10 text-[#0F6E56] rounded-xl border border-[#0F6E56]/15">
                <Activity className="w-5 h-5" />
              </div>
              <div className="flex items-center gap-1.5 text-right">
                {renderDelta(kpis.live_coral_cover_pct_delta_pct)}
                <span className="text-[9px] text-gray-400 font-bold uppercase tracking-wider">{t.vsPrevious}</span>
              </div>
            </div>
            <div>
              <span className="text-3xl font-black text-gray-900 leading-none">{kpis.live_coral_cover_pct}%</span>
              <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider mt-2">{t.coralTitle}</h3>
              <p className="text-[11px] text-gray-400 leading-relaxed font-semibold mt-2.5">{t.coralDesc}</p>
            </div>
          </div>

          {/* 3. CO2 Sequestered */}
          <div className="bg-[#F9FAFB]/30 border border-gray-100 p-6 rounded-2xl flex flex-col gap-4 hover:shadow-md hover:border-gray-200/60 transition-all duration-300">
            <div className="flex justify-between items-start">
              <div className="p-3 bg-[#0F6E56]/10 text-[#0F6E56] rounded-xl border border-[#0F6E56]/15">
                <TrendingUp className="w-5 h-5" />
              </div>
              <div className="flex items-center gap-1.5 text-right">
                {renderDelta(kpis.co2_sequestered_tonnes_delta_pct)}
                <span className="text-[9px] text-gray-400 font-bold uppercase tracking-wider">{t.vsPrevious}</span>
              </div>
            </div>
            <div>
              <span className="text-3xl font-black text-gray-900 leading-none">
                {Number(kpis.co2_sequestered_tonnes).toLocaleString(language === 'es' ? 'es-ES' : 'en-US', { maximumFractionDigits: 0 })} t
              </span>
              <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider mt-2">{t.co2Title}</h3>
              <p className="text-[11px] text-gray-400 leading-relaxed font-semibold mt-2.5">{t.co2Desc}</p>
            </div>
          </div>

          {/* 4. Hectares Restored */}
          <div className="bg-[#F9FAFB]/30 border border-gray-100 p-6 rounded-2xl flex flex-col gap-4 hover:shadow-md hover:border-gray-200/60 transition-all duration-300">
            <div className="flex justify-between items-start">
              <div className="p-3 bg-[#0F6E56]/10 text-[#0F6E56] rounded-xl border border-[#0F6E56]/15">
                <Leaf className="w-5 h-5" />
              </div>
              <div className="flex items-center gap-1.5 text-right">
                {renderDelta(kpis.hectares_restored_delta_pct)}
                <span className="text-[9px] text-gray-400 font-bold uppercase tracking-wider">{t.vsPrevious}</span>
              </div>
            </div>
            <div>
              <span className="text-3xl font-black text-gray-900 leading-none">{kpis.hectares_restored} ha</span>
              <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider mt-2">{t.restoredTitle}</h3>
              <p className="text-[11px] text-gray-400 leading-relaxed font-semibold mt-2.5">{t.restoredDesc}</p>
            </div>
          </div>

          {/* 5. Ecological Alerts */}
          <div className="bg-[#F9FAFB]/30 border border-gray-100 p-6 rounded-2xl flex flex-col gap-4 hover:shadow-md hover:border-gray-200/60 transition-all duration-300">
            <div className="flex justify-between items-start">
              <div className="p-3 bg-rose-600/10 text-rose-600 rounded-xl border border-rose-600/15">
                <AlertTriangle className="w-5 h-5" />
              </div>
              <div className="flex items-center gap-1.5 text-right">
                {renderDelta(kpis.ecological_alerts_delta_pct, true)}
                <span className="text-[9px] text-gray-400 font-bold uppercase tracking-wider">{t.vsPrevious}</span>
              </div>
            </div>
            <div>
              <span className="text-3xl font-black text-gray-900 leading-none">{kpis.ecological_alerts}</span>
              <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider mt-2">{t.alertsTitle}</h3>
              <p className="text-[11px] text-gray-400 leading-relaxed font-semibold mt-2.5">{t.alertsDesc}</p>
            </div>
          </div>

          {/* 6. Species Cataloged */}
          <div className="bg-[#F9FAFB]/30 border border-gray-100 p-6 rounded-2xl flex flex-col gap-4 hover:shadow-md hover:border-gray-200/60 transition-all duration-300">
            <div className="flex justify-between items-start">
              <div className="p-3 bg-[#0F6E56]/10 text-[#0F6E56] rounded-xl border border-[#0F6E56]/15">
                <Eye className="w-5 h-5" />
              </div>
              <div className="flex items-center gap-1.5 text-right">
                {renderDelta(kpis.species_observed_delta_pct)}
                <span className="text-[9px] text-gray-400 font-bold uppercase tracking-wider">{t.vsPrevious}</span>
              </div>
            </div>
            <div>
              <span className="text-3xl font-black text-gray-900 leading-none">{kpis.species_observed}</span>
              <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider mt-2">{t.speciesTitle}</h3>
              <p className="text-[11px] text-gray-400 leading-relaxed font-semibold mt-2.5">{t.speciesDesc}</p>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
