'use client'

import React from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { useImpactData } from '@/hooks/useImpactData'
import { ImpactReportResponse } from '@/types/impact'

import Navbar from './Navbar'
import HeroSection from './HeroSection'
import ImpactKPIs from './ImpactKPIs'
import CoralTrendChart from './CoralTrendChart'
import CarbonChart from './CarbonChart'
import WQIDonutChart from './WQIDonutChart'
import SitesTable from './SitesTable'
import RestorationProgress from './RestorationProgress'
import BlueCarbonSimulator from './BlueCarbonSimulator'
import CarbonProjection from './CarbonProjection'
import SiteGallery from './SiteGallery'
import TeamSection from './TeamSection'
import DonationForm from './DonationForm'
import Footer from './Footer'

interface ClientImpactPageProps {
  orgSlug: string
  initialData: ImpactReportResponse | null
}

export default function ClientImpactPage({ orgSlug, initialData }: ClientImpactPageProps) {
  const { language } = useLanguage()
  const { data: clientData, isLoading } = useImpactData(orgSlug)

  // Fallback to client loaded data if server side pre-fetch was empty
  const data = initialData || clientData

  const translations = {
    es: {
      loading: "Cargando portal de impacto...",
      errorTitle: "Organización no encontrada",
      errorDesc: "No pudimos cargar los datos de impacto de la organización solicitada.",
      backHome: "Volver al inicio",
      title: "Portal de Impacto"
    },
    en: {
      loading: "Loading impact portal...",
      errorTitle: "Organization Not Found",
      errorDesc: "We couldn't load the impact data for the requested organization.",
      backHome: "Go back home",
      title: "Impact Portal"
    }
  }

  const t = translations[language]

  if (isLoading && !data) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F9FAFB]">
        <div className="flex flex-col items-center gap-4">
          <div className="w-10 h-10 border-4 border-[#0F6E56] border-t-transparent rounded-full animate-spin" />
          <span className="text-xs text-gray-500 font-semibold uppercase tracking-wider">{t.loading}</span>
        </div>
      </div>
    )
  }

  if (!data) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F9FAFB] p-6 text-center">
        <div className="max-w-md bg-white p-8 rounded-2xl shadow-sm border border-gray-100 flex flex-col items-center gap-4">
          <span className="text-red-500 text-5xl">⚠️</span>
          <h2 className="text-xl font-bold text-gray-900">{t.errorTitle}</h2>
          <p className="text-xs text-gray-400 font-medium leading-relaxed">{t.errorDesc}</p>
        </div>
      </div>
    )
  }

  return (
    <div className="overflow-x-hidden min-h-screen bg-[#F9FAFB] font-sans selection:bg-[#0F6E56]/10 selection:text-[#0F6E56]">
      <Navbar orgSlug={orgSlug} />
      <HeroSection kpis={data.kpis} orgSlug={orgSlug} />
      
      <div id="impact-kpis" className="scroll-mt-20">
        <ImpactKPIs kpis={data.kpis} />
      </div>

      <section id="scientific-data" className="py-20 px-4 max-w-7xl mx-auto scroll-mt-20 space-y-16">
        {/* Coral Trend & WQI Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-2">
            <CoralTrendChart trend={data.coral_trend} />
          </div>
          <div>
            <WQIDonutChart distribution={data.wqi_distribution} />
          </div>
        </div>

        {/* Priority Sites with sparklines */}
        <SitesTable sites={data.priority_sites} />
      </section>

      {/* Blue Carbon Simulator section */}
      <div id="blue-carbon" className="scroll-mt-20">
        <BlueCarbonSimulator initialMangroves={data.kpis.hectares_restored * 0.27} initialSeagrasses={data.kpis.hectares_restored * 0.73} />
      </div>

      <section className="py-20 px-4 max-w-7xl mx-auto space-y-16">
        {/* Carbon Accumulation stack bar plot & scenarios */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          <CarbonChart history={data.carbon_by_ecosystem} />
          <CarbonProjection projection={data.carbon_projection} />
        </div>
        
        {/* Restoration Goals & Site Gallery */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 items-start">
          <div className="lg:col-span-1">
            <RestorationProgress goals={data.restoration_goals} />
          </div>
          <div className="lg:col-span-2">
            <SiteGallery sites={data.priority_sites} />
          </div>
        </div>
      </section>

      {/* Team Profile list */}
      <TeamSection orgSlug={orgSlug} />

      {/* Donation amount selector & message form */}
      <div id="donate" className="scroll-mt-20">
        <DonationForm orgSlug={orgSlug} />
      </div>

      <Footer orgSlug={orgSlug} />
    </div>
  )
}
