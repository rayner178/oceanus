'use client'

import React from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { Waves, Heart, Globe } from 'lucide-react'

interface FooterProps {
  orgSlug: string
}

export default function Footer({ orgSlug }: FooterProps) {
  const { language } = useLanguage()

  const translations = {
    es: {
      tagline: "Plataforma SaaS Multitenant de Conservación y Monitoreo Marino del Caribe.",
      poweredBy: "Desarrollado sobre Oceanus & TimescaleDB",
      rights: "Todos los derechos reservados.",
      links: "Enlaces Públicos",
      tech: "Capa Tecnológica",
      dashboard: "Acceso Científico",
      impact: "Reporte de Impacto",
      github: "Repositorio"
    },
    en: {
      tagline: "Multitenant SaaS Platform for Caribbean Marine Conservation and Monitoring.",
      poweredBy: "Powered by Oceanus & TimescaleDB",
      rights: "All rights reserved.",
      links: "Public Links",
      tech: "Tech Stack",
      dashboard: "Scientific Access",
      impact: "Impact Report",
      github: "Repository"
    }
  }

  const t = translations[language]

  const orgName = orgSlug === 'fundemar' ? 'FUNDEMAR' : orgSlug === 'tnc' ? 'The Nature Conservancy' : orgSlug.toUpperCase()

  return (
    <footer className="bg-white border-t border-gray-100 font-sans text-gray-500 py-12">
      <div className="max-w-7xl mx-auto px-4 grid grid-cols-1 md:grid-cols-4 gap-8">
        
        {/* Brand */}
        <div className="space-y-4 col-span-1 md:col-span-2">
          <div className="flex items-center gap-2 text-[#0F6E56] font-extrabold text-sm tracking-wide">
            <Waves className="w-5 h-5" />
            <span>OCEANUS × {orgName}</span>
          </div>
          <p className="text-xs text-gray-400 font-semibold leading-relaxed max-w-sm">
            {t.tagline}
          </p>
          <div className="text-[10px] text-gray-400 font-medium">
            © {new Date().getFullYear()} {orgName}. {t.rights}
          </div>
        </div>

        {/* Links */}
        <div className="space-y-3">
          <h4 className="text-xs font-bold text-gray-800 uppercase tracking-wider">{t.links}</h4>
          <ul className="space-y-2 text-xs font-semibold">
            <li>
              <a href="#impact-kpis" className="hover:text-[#0F6E56] transition-colors">{t.impact}</a>
            </li>
            <li>
              <a href="/login" className="hover:text-[#0F6E56] transition-colors">{t.dashboard}</a>
            </li>
          </ul>
        </div>

        {/* Tech Stack info */}
        <div className="space-y-3">
          <h4 className="text-xs font-bold text-gray-800 uppercase tracking-wider">{t.tech}</h4>
          <p className="text-[11px] text-gray-400 font-semibold leading-relaxed">
            {t.poweredBy}.<br />
            Next.js 16 (App Router) + FastAPI + TimescaleDB Hypertables + Redis blacklists.
          </p>
          <div className="flex gap-2.5 pt-1 text-gray-400">
            <a 
              href="https://github.com" 
              target="_blank" 
              rel="noreferrer" 
              className="hover:text-[#0F6E56] transition-colors"
              title={t.github}
            >
              <svg 
                className="w-4 h-4 fill-current" 
                viewBox="0 0 24 24" 
                aria-hidden="true"
              >
                <path 
                  fillRule="evenodd" 
                  clipRule="evenodd" 
                  d="M12 2C6.477 2 2 6.477 2 12c0 4.42 2.865 8.166 6.839 9.489.5.092.682-.217.682-.482 0-.237-.008-.866-.013-1.7-2.782.603-3.369-1.34-3.369-1.34-.454-1.156-1.11-1.464-1.11-1.464-.908-.62.069-.608.069-.608 1.003.07 1.531 1.03 1.531 1.03.892 1.529 2.341 1.087 2.91.831.092-.646.35-1.086.636-1.336-2.22-.253-4.555-1.11-4.555-4.943 0-1.091.39-1.984 1.029-2.683-.103-.253-.446-1.27.098-2.647 0 0 .84-.269 2.75 1.025A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.294 2.747-1.025 2.747-1.025.546 1.377.203 2.394.1 2.647.64.699 1.028 1.592 1.028 2.683 0 3.842-2.339 4.687-4.566 4.935.359.309.678.919.678 1.852 0 1.336-.012 2.415-.012 2.743 0 .267.18.579.688.481C19.137 20.162 22 16.418 22 12c0-5.523-4.477-10-10-10z" 
                />
              </svg>
            </a>
            <span className="flex items-center gap-1 text-[10px] font-bold">
              <Globe className="w-3.5 h-3.5" />
              Caribbean
            </span>
          </div>
        </div>

      </div>
      
      {/* Love note */}
      <div className="max-w-7xl mx-auto px-4 pt-8 mt-8 border-t border-gray-50 flex items-center justify-between text-[10px] text-gray-400 font-semibold">
        <span>Oceanus Conservation Cloud v2.1.0</span>
        <span className="flex items-center gap-1">
          Made with <Heart className="w-3 h-3 text-[#0F6E56] fill-[#0F6E56]" /> in the Dominican Republic & Caribbean islands
        </span>
      </div>
    </footer>
  )
}
