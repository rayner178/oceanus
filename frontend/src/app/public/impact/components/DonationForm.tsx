'use client'

import React, { useState, useEffect } from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { Mail, Landmark, Send, CheckCircle, ShieldAlert, Award } from 'lucide-react'

interface DonationFormProps {
  orgSlug: string
}

export default function DonationForm({ orgSlug }: DonationFormProps) {
  const { language } = useLanguage()

  // Form states
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [organization, setOrganization] = useState('')
  const [message, setMessage] = useState('')
  
  // Pledge tier states
  const [selectedTier, setSelectedTier] = useState<number | 'custom' | null>(100)
  const [customAmount, setCustomAmount] = useState('')

  // Submit and feedback states
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [status, setStatus] = useState<'idle' | 'success' | 'error'>('idle')
  const [errorMessage, setErrorMessage] = useState('')

  const translations = {
    es: {
      title: "Haz un Impacto Hoy",
      subtitle: "Apoya nuestros esfuerzos de conservación científica marina. Tu donación financia directamente la restauración de corales y manglares.",
      pledgeTitle: "1. Selecciona un Monto de Impacto (USD)",
      formTitle: "2. Información del Donante",
      name: "Nombre Completo",
      email: "Correo Electrónico",
      org: "Organización / Institución (Opcional)",
      message: "Mensaje / Comentarios sobre tu donación o interés",
      submit: "Enviar Intención de Impacto",
      submitting: "Procesando intención...",
      custom: "Monto Personalizado",
      placeholderMsg: "Me gustaría contribuir al portal de impacto marino y recibir reportes periódicos...",
      successTitle: "¡Intención de Impacto Recibida!",
      successDesc: "Muchas gracias por tu compromiso. Hemos enviado un correo electrónico de confirmación a tu dirección con los pasos para realizar tu donación de forma segura.",
      sendAnother: "Enviar otro mensaje",
      errorTitle: "Hubo un inconveniente",
      rateLimitErr: "Has alcanzado el límite de mensajes por hora (máximo 5). Por favor, intenta de nuevo en unos minutos.",
      requiredFields: "Por favor, completa todos los campos requeridos.",
      tier10: "Restaura 1 m² de pastos marinos degradados.",
      tier50: "Propaga y siembra 5 microfragmentos de coral Cuerno de Alce.",
      tier100: "Mantiene boyas oceanográficas telemétricas por un mes entero.",
      tier250: "Financia 2 salidas científicas de buceo y monitoreo ecológico.",
      tier500: "Construye e instala una estructura metálica completa de arrecife artificial.",
      tierCustom: "Tu aporte financia equipamiento científico e iniciativas locales."
    },
    en: {
      title: "Make an Impact Today",
      subtitle: "Support our marine scientific conservation efforts. Your donation directly funds coral outplanting and mangrove restoration.",
      pledgeTitle: "1. Select an Impact Amount (USD)",
      formTitle: "2. Donor Information",
      name: "Full Name",
      email: "Email Address",
      org: "Organization / Institution (Optional)",
      message: "Message / Comments about your donation or interest",
      submit: "Send Impact Pledge",
      submitting: "Processing pledge...",
      custom: "Custom Amount",
      placeholderMsg: "I would love to support the marine conservation portal and receive regular impact reports...",
      successTitle: "Impact Pledge Received!",
      successDesc: "Thank you so much for your commitment. We have sent a confirmation email to your address with the next steps to complete your donation securely.",
      sendAnother: "Send another message",
      errorTitle: "An issue occurred",
      rateLimitErr: "You have reached the hourly message limit (maximum 5). Please try again in a few minutes.",
      requiredFields: "Please fill in all required fields.",
      tier10: "Restores 1 m² of degraded seagrass meadows.",
      tier50: "Propagates and plants 5 microfragments of Elkhorn coral.",
      tier100: "Maintains telemetric oceanographic monitoring buoys for a full month.",
      tier250: "Funds 2 scientific dive trips and ecological monitoring surveys.",
      tier500: "Constructs and installs a complete steel artificial reef structure.",
      tierCustom: "Your contribution funds scientific equipment and local community initiatives."
    }
  }

  const t = translations[language]

  // Pre-fill message based on selected pledge amount
  useEffect(() => {
    let amt = ''
    let impactStr = ''
    if (selectedTier && selectedTier !== 'custom') {
      amt = `$${selectedTier}`
      impactStr = selectedTier === 10 ? t.tier10 : selectedTier === 50 ? t.tier50 : selectedTier === 100 ? t.tier100 : selectedTier === 250 ? t.tier250 : t.tier500
    } else if (selectedTier === 'custom' && customAmount) {
      amt = `$${customAmount}`
      impactStr = t.tierCustom
    }

    if (amt) {
      if (language === 'es') {
        setMessage(`Deseo realizar un compromiso de impacto por un valor estimado de ${amt} USD. ${impactStr}`)
      } else {
        setMessage(`I would like to make an impact pledge estimated at ${amt} USD. ${impactStr}`)
      }
    } else {
      setMessage('')
    }
  }, [selectedTier, customAmount, language])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!name.trim() || !email.trim() || !message.trim()) {
      setStatus('error')
      setErrorMessage(t.requiredFields)
      return
    }

    setIsSubmitting(true)
    setStatus('idle')
    setErrorMessage('')

    try {
      const res = await fetch('/api/public/contact', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          name: name.trim(),
          email: email.trim(),
          organization: organization.trim() || null,
          message: message.trim(),
          org_slug: orgSlug
        })
      })

      if (!res.ok) {
        if (res.status === 429) {
          throw new Error(t.rateLimitErr)
        }
        const errorData = await res.json().catch(() => ({}))
        throw new Error(errorData.error || 'Server error')
      }

      setStatus('success')
      // Reset form fields
      setName('')
      setEmail('')
      setOrganization('')
    } catch (err: any) {
      setStatus('error')
      setErrorMessage(err.message || 'Error occurred while sending.')
    } finally {
      setIsSubmitting(false)
    }
  }

  const getTierExplanatory = (tier: number | 'custom') => {
    switch (tier) {
      case 10: return t.tier10
      case 50: return t.tier50
      case 100: return t.tier100
      case 250: return t.tier250
      case 500: return t.tier500
      default: return t.tierCustom
    }
  }

  if (status === 'success') {
    return (
      <section className="py-20 px-4 max-w-3xl mx-auto font-sans">
        <div className="bg-white p-8 rounded-2xl border border-emerald-100 shadow-[0_10px_30px_rgba(15,110,86,0.03)] text-center flex flex-col items-center gap-6 animate-in fade-in slide-in-from-bottom-4 duration-300">
          <div className="w-16 h-16 bg-emerald-50 rounded-full flex items-center justify-center text-emerald-600 shadow-inner">
            <CheckCircle className="w-8 h-8" />
          </div>
          
          <div className="space-y-2">
            <h3 className="text-xl font-extrabold text-gray-900 leading-tight">
              {t.successTitle}
            </h3>
            <p className="text-xs text-gray-500 font-semibold leading-relaxed max-w-md mx-auto">
              {t.successDesc}
            </p>
          </div>

          <button 
            onClick={() => setStatus('idle')}
            className="px-6 py-2.5 bg-[#0F6E56] hover:bg-[#0A4D3C] text-white text-xs font-bold rounded-lg shadow-sm hover:shadow transition-all"
          >
            {t.sendAnother}
          </button>
        </div>
      </section>
    )
  }

  return (
    <section className="py-20 px-4 max-w-6xl mx-auto font-sans scroll-mt-20">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        
        {/* Intro */}
        <div className="lg:col-span-5 space-y-6">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-[#0F6E56]/5 text-[#0F6E56]">
            <Landmark className="w-3.5 h-3.5" />
            {language === 'es' ? 'Compromiso Financiero' : 'Financial Pledge'}
          </span>
          <h2 className="text-2xl md:text-3xl font-extrabold text-gray-900 leading-tight">
            {t.title}
          </h2>
          <p className="text-xs text-gray-400 font-semibold leading-relaxed">
            {t.subtitle}
          </p>

          <div className="p-4 bg-emerald-50/30 border border-emerald-100/20 rounded-xl space-y-3">
            <div className="flex gap-2.5 items-center">
              <Award className="w-5 h-5 text-[#0F6E56]" />
              <span className="text-xs font-bold text-gray-800">
                {language === 'es' ? 'Donación Directa Protegida' : 'Direct Protected Donation'}
              </span>
            </div>
            <p className="text-[10px] text-gray-400 font-semibold leading-normal">
              {language === 'es' 
                ? 'El 100% de los fondos son dirigidos a operaciones de campo supervisadas por biólogos y auditadas públicamente.' 
                : '100% of funds are directed to field operations supervised by biologists and publicly audited.'}
            </p>
          </div>
        </div>

        {/* Form Container */}
        <div className="lg:col-span-7 bg-white p-8 rounded-2xl border border-gray-100 shadow-sm space-y-8">
          {status === 'error' && (
            <div className="p-4 bg-rose-50 border border-rose-100 rounded-xl flex gap-3 items-center text-rose-700">
              <ShieldAlert className="w-5 h-5 flex-shrink-0" />
              <div className="text-xs font-bold">{errorMessage}</div>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-6">
            
            {/* Tiers */}
            <div className="space-y-3">
              <label className="text-xs font-bold text-gray-700 leading-none">
                {t.pledgeTitle}
              </label>
              <div className="grid grid-cols-3 sm:grid-cols-5 gap-2.5">
                {[10, 50, 100, 250, 500].map((tier) => (
                  <button
                    key={tier}
                    type="button"
                    onClick={() => setSelectedTier(tier)}
                    className={`py-2 px-3 rounded-lg border text-xs font-extrabold transition-all ${
                      selectedTier === tier 
                        ? 'border-[#0F6E56] bg-[#0F6E56]/5 text-[#0F6E56] shadow-sm' 
                        : 'border-gray-100 hover:border-gray-300 text-gray-600'
                    }`}
                  >
                    ${tier}
                  </button>
                ))}
              </div>
              
              {/* Custom amount */}
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setSelectedTier('custom')}
                  className={`py-2 px-4 rounded-lg border text-xs font-extrabold transition-all whitespace-nowrap ${
                    selectedTier === 'custom' 
                      ? 'border-[#0F6E56] bg-[#0F6E56]/5 text-[#0F6E56]' 
                      : 'border-gray-100 hover:border-gray-300 text-gray-600'
                  }`}
                >
                  {t.custom}
                </button>
                {selectedTier === 'custom' && (
                  <input
                    type="number"
                    value={customAmount}
                    onChange={(e) => setCustomAmount(e.target.value)}
                    placeholder="USD"
                    className="w-full bg-[#F9FAFB] border border-gray-100 rounded-lg px-3 py-1.5 text-xs text-gray-700 focus:outline-none focus:border-[#0F6E56] font-bold"
                  />
                )}
              </div>

              {/* Explanatory text */}
              {selectedTier && (
                <div className="text-[10px] font-semibold text-gray-400 bg-gray-50/50 p-2.5 rounded-lg border border-gray-100/50">
                  🌱 {getTierExplanatory(selectedTier)}
                </div>
              )}
            </div>

            {/* Fields */}
            <div className="space-y-4">
              <label className="text-xs font-bold text-gray-700 leading-none">
                {t.formTitle}
              </label>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-1">
                  <span className="text-[10px] text-gray-400 font-bold uppercase">{t.name} *</span>
                  <input 
                    type="text" 
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Jane Doe"
                    className="w-full bg-[#F9FAFB] border border-gray-100 rounded-lg px-3.5 py-2 text-xs text-gray-700 focus:outline-none focus:border-[#0F6E56] font-semibold"
                  />
                </div>
                <div className="space-y-1">
                  <span className="text-[10px] text-gray-400 font-bold uppercase">{t.email} *</span>
                  <input 
                    type="email" 
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="jane@example.com"
                    className="w-full bg-[#F9FAFB] border border-gray-100 rounded-lg px-3.5 py-2 text-xs text-gray-700 focus:outline-none focus:border-[#0F6E56] font-semibold"
                  />
                </div>
              </div>

              <div className="space-y-1">
                <span className="text-[10px] text-gray-400 font-bold uppercase">{t.org}</span>
                <input 
                  type="text" 
                  value={organization}
                  onChange={(e) => setOrganization(e.target.value)}
                  placeholder="Green Foundation"
                  className="w-full bg-[#F9FAFB] border border-gray-100 rounded-lg px-3.5 py-2 text-xs text-gray-700 focus:outline-none focus:border-[#0F6E56] font-semibold"
                />
              </div>

              <div className="space-y-1">
                <span className="text-[10px] text-gray-400 font-bold uppercase">{t.message} *</span>
                <textarea 
                  required
                  rows={4}
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  className="w-full bg-[#F9FAFB] border border-gray-100 rounded-lg px-3.5 py-2 text-xs text-gray-700 focus:outline-none focus:border-[#0F6E56] font-semibold resize-none"
                />
              </div>
            </div>

            {/* Submit */}
            <button 
              type="submit"
              disabled={isSubmitting}
              className="w-full py-3 bg-[#0F6E56] hover:bg-[#0A4D3C] disabled:bg-[#0F6E56]/50 text-white font-extrabold text-xs rounded-xl shadow-md hover:shadow-lg transition-all flex items-center justify-center gap-2"
            >
              {isSubmitting ? (
                <>
                  <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  <span>{t.submitting}</span>
                </>
              ) : (
                <>
                  <Send className="w-3.5 h-3.5" />
                  <span>{t.submit}</span>
                </>
              )}
            </button>

          </form>
        </div>

      </div>
    </section>
  )
}
