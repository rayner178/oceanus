'use client'

import React from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { Award, Users, BookOpen, Heart } from 'lucide-react'

interface TeamSectionProps {
  orgSlug: string
}

interface TeamMember {
  name: string
  roleEs: string
  roleEn: string
  specialtyEs: string
  specialtyEn: string
  avatar: string
}

export default function TeamSection({ orgSlug }: TeamSectionProps) {
  const { language } = useLanguage()

  const translations = {
    es: {
      title: "Nuestro Equipo Científico",
      subtitle: "Los biólogos marinos y técnicos de campo detrás del monitoreo y la restauración ecológica",
      bioText: "Especializados en taxonomía coralina, modelado geoespacial y conservación comunitaria.",
      academic: "Publicaciones Científicas",
      achievements: "Proyectos Activos",
      volunteer: "Apoyo Local"
    },
    en: {
      title: "Our Scientific Team",
      subtitle: "The marine biologists and field technicians behind monitoring and ecological restoration",
      bioText: "Specialized in coral taxonomy, geospatial modeling, and community conservation.",
      academic: "Scientific Publications",
      achievements: "Active Projects",
      volunteer: "Local Support"
    }
  }

  const t = translations[language]

  // Beautiful mock scientific team for FUNDEMAR / TNC
  const teamMembers: TeamMember[] = orgSlug === 'fundemar' ? [
    {
      name: "Dra. Rita Sellares",
      roleEs: "Directora de Conservación Marina",
      roleEn: "Marine Conservation Director",
      specialtyEs: "Especialista en ecología coralina y reproducción sexual de corales",
      specialtyEn: "Specialist in coral ecology and sexual reproduction of corals",
      avatar: "👩‍🔬"
    },
    {
      name: "Lic. Aldo Cróquer",
      roleEs: "Asesor de Monitoreo Ecológico",
      roleEn: "Ecological Monitoring Advisor",
      specialtyEs: "Experto en modelado de resiliencia frente al estrés térmico",
      specialtyEn: "Expert in resilience modeling against thermal stress",
      avatar: "👨‍🔬"
    },
    {
      name: "Ing. Maria Martinez",
      roleEs: "Coordinadora de Calidad de Agua",
      roleEn: "Water Quality Coordinator",
      specialtyEs: "Responsable de sensores telemétricos e instrumentación marina",
      specialtyEn: "Responsible for telemetric sensors and marine instrumentation",
      avatar: "👩‍💻"
    },
    {
      name: "Carlos Guerrero",
      roleEs: "Técnico en Viveros y Siembra",
      roleEn: "Nursery & Outplanting Technician",
      specialtyEs: "Especialista en microfragmentación y monitoreo de macroalgas",
      specialtyEn: "Specialist in microfragmentation and macroalgae monitoring",
      avatar: "🧜‍♂️"
    }
  ] : [
    {
      name: "Dr. Roberto Solano",
      roleEs: "Científico Principal del Caribe",
      roleEn: "Lead Caribbean Scientist",
      specialtyEs: "Especializado en dinámica costera y áreas marinas protegidas",
      specialtyEn: "Specializing in coastal dynamics and marine protected areas",
      avatar: "👨‍🔬"
    },
    {
      name: "Dra. Laura Diaz",
      roleEs: "Investigadora en Carbono Azul",
      roleEn: "Blue Carbon Researcher",
      specialtyEs: "Modelado de sumideros de carbono y restauración de manglares",
      specialtyEn: "Carbon sink modeling and mangrove restoration",
      avatar: "👩‍🔬"
    },
    {
      name: "Ing. Jose Fernandez",
      roleEs: "Coordinador de Oceanografía Física",
      roleEn: "Physical Oceanography Coordinator",
      specialtyEs: "Análisis de corrientes, temperatura superficial y mareómetros",
      specialtyEn: "Analysis of currents, sea surface temperature, and tide gauges",
      avatar: "👨‍💻"
    }
  ]

  return (
    <section className="py-20 bg-gradient-to-b from-white to-[#F9FAFB] border-t border-gray-100 font-sans">
      <div className="max-w-7xl mx-auto px-4">
        {/* Header */}
        <div className="text-center max-w-2xl mx-auto mb-16 space-y-3">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-[#0F6E56]/5 text-[#0F6E56]">
            <Users className="w-3.5 h-3.5" />
            {language === 'es' ? 'Ciencia Aplicada' : 'Applied Science'}
          </span>
          <h2 className="text-2xl md:text-3xl font-extrabold text-gray-900 leading-tight">
            {t.title}
          </h2>
          <p className="text-xs text-gray-400 font-semibold leading-relaxed">
            {t.subtitle}
          </p>
        </div>

        {/* Member cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 mb-16">
          {teamMembers.map((member, idx) => {
            const role = language === 'es' ? member.roleEs : member.roleEn
            const spec = language === 'es' ? member.specialtyEs : member.specialtyEn

            return (
              <div 
                key={idx}
                className="bg-white p-6 rounded-2xl border border-gray-100 shadow-[0_4px_20px_rgba(0,0,0,0.01)] hover:shadow-xl hover:border-[#0F6E56]/20 transition-all duration-300 flex flex-col items-center text-center gap-4"
              >
                {/* Avatar */}
                <div className="w-16 h-16 bg-gray-50 border border-gray-100 rounded-full flex items-center justify-center text-3xl shadow-inner">
                  {member.avatar}
                </div>
                
                <div>
                  <h3 className="text-sm font-extrabold text-gray-800">{member.name}</h3>
                  <span className="text-[10px] text-[#0F6E56] font-bold mt-1 block uppercase tracking-wide">
                    {role}
                  </span>
                </div>

                <div className="w-6 h-[1.5px] bg-[#0F6E56]/20" />

                <p className="text-[11px] text-gray-400 font-semibold leading-normal">
                  {spec}
                </p>
              </div>
            )
          })}
        </div>

        {/* Core numbers */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 bg-white border border-gray-100 p-8 rounded-2xl shadow-sm max-w-4xl mx-auto">
          <div className="flex gap-4 items-start">
            <div className="p-3 bg-emerald-50 text-[#0F6E56] rounded-xl flex-shrink-0">
              <BookOpen className="w-5 h-5" />
            </div>
            <div>
              <h4 className="text-xs font-bold text-gray-800">{t.academic}</h4>
              <p className="text-[11px] text-gray-400 font-semibold leading-relaxed mt-1">
                {orgSlug === 'fundemar' 
                  ? '12 papers revisados por pares publicados sobre propagación clonal adaptativa.'
                  : '45+ publicaciones científicas en revistas internacionales indexadas sobre arrecifes caribeños.'}
              </p>
            </div>
          </div>
          
          <div className="flex gap-4 items-start">
            <div className="p-3 bg-blue-50 text-blue-600 rounded-xl flex-shrink-0">
              <Award className="w-5 h-5" />
            </div>
            <div>
              <h4 className="text-xs font-bold text-gray-800">{t.achievements}</h4>
              <p className="text-[11px] text-gray-400 font-semibold leading-relaxed mt-1">
                {orgSlug === 'fundemar'
                  ? '7 programas gubernamentales de manejo integrado costero activo en Bayahíbe.'
                  : 'Mapeo geoespacial completo de 12 santuarios marinos en la región.'}
              </p>
            </div>
          </div>

          <div className="flex gap-4 items-start">
            <div className="p-3 bg-rose-50 text-rose-500 rounded-xl flex-shrink-0">
              <Heart className="w-5 h-5" />
            </div>
            <div>
              <h4 className="text-xs font-bold text-gray-800">{t.volunteer}</h4>
              <p className="text-[11px] text-gray-400 font-semibold leading-relaxed mt-1">
                {orgSlug === 'fundemar'
                  ? '180 buzos locales entrenados en despesque de algas invasoras y monitoreo AGRRA.'
                  : 'Red regional de 500+ pescadores artesanales reportando avistamiento de especies.'}
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
