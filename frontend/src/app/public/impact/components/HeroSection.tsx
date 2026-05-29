'use client'

import React from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { useCountUp } from '@/hooks/useCountUp'
import { KPIDeltas } from '@/types/impact'
import { Compass, Waves, Activity } from 'lucide-react'

interface HeroSectionProps {
  kpis: KPIDeltas
  orgSlug: string
}

export default function HeroSection({ kpis, orgSlug }: HeroSectionProps) {
  const { language } = useLanguage()

  // Animate values when they enter the viewport
  const sitesCounter = useCountUp(kpis.sites_monitored, 1500)
  const hectaresCounter = useCountUp(Math.floor(kpis.hectares_restored), 1500)
  const coralCounter = useCountUp(Math.floor(kpis.live_coral_cover_pct), 1500)

  const translations = {
    es: {
      tagline: orgSlug === 'fundemar' 
        ? "CUIDANDO LOS ARRECIFES DE LA REPÚBLICA DOMINICANA" 
        : "PRESERVANDO EL FUTURO DE NUESTRO OCÉANO",
      title: orgSlug === 'fundemar'
        ? "Monitoreo Científico e Impacto de Conservación Marina"
        : "Monitoreando el Impacto Ecológico en el Caribe",
      desc: orgSlug === 'fundemar'
        ? "Apoyamos a científicos y comunidades para restaurar los corales, proteger los ecosistemas de pastos marinos y estimar el carbono azul para combatir el cambio climático."
        : "Plataforma de código abierto para documentar las métricas de restauración costera y el secuestro de carbono azul en el Caribe.",
      cta: "Conoce Nuestro Impacto",
      statSites: "Sitios Monitoreados",
      statHectares: "Hectáreas Restauradas",
      statCoral: "Cobertura de Coral Vivo",
    },
    en: {
      tagline: orgSlug === 'fundemar' 
        ? "GUARDIANS OF DOMINICAN REPUBLIC'S CORAL REEFS" 
        : "PRESERVING THE FUTURE OF OUR OCEAN",
      title: orgSlug === 'fundemar'
        ? "Scientific Monitoring and Marine Conservation Impact"
        : "Monitoring Ecological Conservation in the Caribbean",
      desc: orgSlug === 'fundemar'
        ? "We empower scientists and local communities to restore corals, safeguard seagrass meadows, and calculate blue carbon stocks to combat climate change."
        : "Open-source SaaS platform documenting coastal restoration metrics and blue carbon sequestration in the Caribbean.",
      cta: "Explore Our Impact",
      statSites: "Protected Sites",
      statHectares: "Hectares Restored",
      statCoral: "Live Coral Cover",
    }
  }

  const t = translations[language]

  const handleLearnMore = () => {
    const element = document.getElementById('impact-kpis')
    if (element) {
      element.scrollIntoView({ behavior: 'smooth' })
    }
  }

  return (
    <header className="relative min-h-[92vh] flex items-center justify-center text-white overflow-hidden font-sans">
      {/* Background Image with high contrast styling */}
      <div 
        className="absolute inset-0 bg-cover bg-center transition-all duration-700 transform scale-105"
        style={{ 
          backgroundImage: `url('/caribbean_reef_hero.png')`,
        }}
      />
      {/* Premium dark gradient overlay */}
      <div className="absolute inset-0 bg-gradient-to-b from-slate-900/60 via-slate-900/40 to-[#F9FAFB] z-10" />

      {/* Main Content */}
      <div className="relative z-20 max-w-5xl mx-auto text-center px-4 sm:px-6 lg:px-8 mt-12">
        {/* Ecological Tag */}
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#0F6E56]/40 backdrop-blur-sm border border-[#0F6E56]/40 text-[#54d2b2] text-[10px] font-bold uppercase tracking-wider mb-6 animate-in fade-in duration-300">
          <Waves className="w-3.5 h-3.5 animate-pulse" />
          {t.tagline}
        </span>

        {/* Title */}
        <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight leading-[1.1] mb-6 text-slate-100 max-w-4xl mx-auto drop-shadow-sm">
          {t.title}
        </h1>

        {/* Description */}
        <p className="text-sm sm:text-base text-slate-200/90 max-w-2xl mx-auto leading-relaxed mb-10 font-medium">
          {t.desc}
        </p>

        {/* CTA Button */}
        <div className="mb-16">
          <button 
            onClick={handleLearnMore}
            className="text-xs font-bold text-white bg-[#0F6E56] hover:bg-[#0c5744] active:bg-[#094132] px-6 py-3 rounded-lg transition-all shadow-md shadow-[#0F6E56]/20 cursor-pointer"
          >
            {t.cta}
          </button>
        </div>

        {/* Micro-animated Counters Row */}
        <div className="grid grid-cols-3 gap-4 md:gap-8 max-w-3xl mx-auto bg-slate-900/20 backdrop-blur-md rounded-2xl p-6 border border-white/10 shadow-lg">
          {/* Stat 1: Sites */}
          <div ref={sitesCounter.setRef} className="flex flex-col items-center">
            <div className="p-2 bg-white/10 rounded-lg text-slate-200 mb-2 shrink-0">
              <Compass className="w-4 h-4" />
            </div>
            <span className="text-xl sm:text-3xl font-extrabold tracking-tight text-white leading-none">
              {sitesCounter.count}
            </span>
            <span className="text-[9px] sm:text-[10px] font-semibold text-slate-300 uppercase tracking-wider mt-1.5 text-center">
              {t.statSites}
            </span>
          </div>

          {/* Stat 2: Hectares */}
          <div ref={hectaresCounter.setRef} className="flex flex-col items-center border-x border-white/10">
            <div className="p-2 bg-white/10 rounded-lg text-slate-200 mb-2 shrink-0">
              <Waves className="w-4 h-4" />
            </div>
            <span className="text-xl sm:text-3xl font-extrabold tracking-tight text-white leading-none">
              {hectaresCounter.count} ha
            </span>
            <span className="text-[9px] sm:text-[10px] font-semibold text-slate-300 uppercase tracking-wider mt-1.5 text-center">
              {t.statHectares}
            </span>
          </div>

          {/* Stat 3: Coral Cover */}
          <div ref={coralCounter.setRef} className="flex flex-col items-center">
            <div className="p-2 bg-white/10 rounded-lg text-slate-200 mb-2 shrink-0">
              <Activity className="w-4 h-4" />
            </div>
            <span className="text-xl sm:text-3xl font-extrabold tracking-tight text-white leading-none">
              {coralCounter.count}%
            </span>
            <span className="text-[9px] sm:text-[10px] font-semibold text-slate-300 uppercase tracking-wider mt-1.5 text-center">
              {t.statCoral}
            </span>
          </div>
        </div>
      </div>
    </header>
  )
}
