'use client'

import React, { useState, useEffect } from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { Shield, Globe, Menu, X } from 'lucide-react'

interface NavbarProps {
  orgSlug: string
}

export default function Navbar({ orgSlug }: NavbarProps) {
  const { language, setLanguage } = useLanguage()
  const [scrolled, setScrolled] = useState(false)
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 20)
    }
    window.addEventListener('scroll', handleScroll)
    return () => window.removeEventListener('scroll', handleScroll)
  }, [])

  const translations = {
    es: {
      scientificData: "Ciencia",
      blueCarbon: "Carbono Azul",
      donate: "Donar",
      cta: "Apoyar Causa",
      orgName: orgSlug === 'fundemar' ? 'FUNDEMAR' : orgSlug.toUpperCase()
    },
    en: {
      scientificData: "Science",
      blueCarbon: "Blue Carbon",
      donate: "Donate",
      cta: "Support Us",
      orgName: orgSlug === 'fundemar' ? 'FUNDEMAR' : orgSlug.toUpperCase()
    }
  }

  const t = translations[language]

  const scrollToSection = (id: string) => {
    setMobileMenuOpen(false)
    const element = document.getElementById(id)
    if (element) {
      element.scrollIntoView({ behavior: 'smooth' })
    }
  }

  return (
    <nav className={`fixed top-0 left-0 w-full z-50 transition-all duration-300 ${
      scrolled 
        ? 'bg-white/80 backdrop-blur-md shadow-sm border-b border-gray-100 py-3' 
        : 'bg-transparent py-5'
    }`}>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center justify-between">
        {/* Brand logo */}
        <div className="flex items-center gap-2.5 cursor-pointer" onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}>
          <div className="w-9 h-9 rounded-lg bg-[#0F6E56] flex items-center justify-center text-white shadow-md shadow-[#0F6E56]/15">
            <Shield className="w-5 h-5" />
          </div>
          <div>
            <span className="text-sm font-bold text-gray-900 leading-none block">Oceanus Impact</span>
            <span className="text-[9px] font-bold text-[#0F6E56] uppercase tracking-wider block mt-0.5">{t.orgName}</span>
          </div>
        </div>

        {/* Desktop nav links */}
        <div className="hidden md:flex items-center gap-8">
          <button onClick={() => scrollToSection('impact-kpis')} className="text-xs font-semibold text-gray-600 hover:text-[#0F6E56] cursor-pointer transition-colors">
            Impacto
          </button>
          <button onClick={() => scrollToSection('scientific-data')} className="text-xs font-semibold text-gray-600 hover:text-[#0F6E56] cursor-pointer transition-colors">
            {t.scientificData}
          </button>
          <button onClick={() => scrollToSection('blue-carbon')} className="text-xs font-semibold text-gray-600 hover:text-[#0F6E56] cursor-pointer transition-colors">
            {t.blueCarbon}
          </button>
        </div>

        {/* Secondary CTAs */}
        <div className="hidden md:flex items-center gap-4">
          {/* Bilingual Toggle */}
          <button 
            onClick={() => setLanguage(language === 'es' ? 'en' : 'es')}
            className="inline-flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-gray-500 hover:text-[#0F6E56] px-2.5 py-1.5 rounded-lg border border-gray-200 bg-gray-50/50 cursor-pointer transition-all"
          >
            <Globe className="w-3.5 h-3.5" />
            {language === 'es' ? 'EN' : 'ES'}
          </button>

          {/* Support CTA Button */}
          <button 
            onClick={() => scrollToSection('donate')}
            className="text-xs font-bold text-white bg-[#0F6E56] hover:bg-[#0c5744] active:bg-[#094132] px-4 py-2 rounded-lg transition-all shadow-sm shadow-[#0F6E56]/10 cursor-pointer"
          >
            {t.cta}
          </button>
        </div>

        {/* Mobile menu toggle */}
        <div className="flex md:hidden items-center gap-3">
          <button 
            onClick={() => setLanguage(language === 'es' ? 'en' : 'es')}
            className="inline-flex items-center gap-1 text-[9px] font-bold uppercase tracking-wider text-gray-500 px-2 py-1 rounded border border-gray-200 cursor-pointer"
          >
            <Globe className="w-3.5 h-3.5" />
            {language === 'es' ? 'EN' : 'ES'}
          </button>
          <button onClick={() => setMobileMenuOpen(!mobileMenuOpen)} className="text-gray-600 hover:text-[#0F6E56] cursor-pointer">
            {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
      </div>

      {/* Mobile nav menu overlay */}
      {mobileMenuOpen && (
        <div className="md:hidden absolute top-full left-0 w-full bg-white shadow-lg border-b border-gray-100 py-6 px-4 flex flex-col gap-4 animate-in slide-in-from-top duration-200">
          <button onClick={() => scrollToSection('impact-kpis')} className="text-left text-sm font-semibold text-gray-700 hover:text-[#0F6E56] py-2">
            Impacto
          </button>
          <button onClick={() => scrollToSection('scientific-data')} className="text-left text-sm font-semibold text-gray-700 hover:text-[#0F6E56] py-2">
            {t.scientificData}
          </button>
          <button onClick={() => scrollToSection('blue-carbon')} className="text-left text-sm font-semibold text-gray-700 hover:text-[#0F6E56] py-2">
            {t.blueCarbon}
          </button>
          
          <button 
            onClick={() => scrollToSection('donate')}
            className="w-full text-center text-sm font-bold text-white bg-[#0F6E56] hover:bg-[#0c5744] py-3 rounded-lg mt-2 cursor-pointer"
          >
            {t.cta}
          </button>
        </div>
      )}
    </nav>
  )
}
