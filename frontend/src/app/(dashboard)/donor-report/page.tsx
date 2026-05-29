'use client'

import { useState, useEffect, useRef } from 'react'
import { Globe, RefreshCw, Sliders, X, Leaf, CheckCircle2, AlertTriangle } from 'lucide-react'

export default function DonorReportDashboard() {
  const [user, setUser] = useState<{ email: string } | null>(null)
  const [loading, setLoading] = useState(true)
  const [showManageModal, setShowManageModal] = useState(false)
  
  // Form states for carbon estimates
  const [mangroves, setMangroves] = useState('45.0')
  const [seagrass, setSeagrass] = useState('120.0')
  const [years, setYears] = useState('10')
  
  const [modalLoading, setModalLoading] = useState(false)
  const [modalStatus, setModalStatus] = useState<'idle' | 'success' | 'error'>('idle')
  const [modalError, setModalError] = useState('')

  const iframeRef = useRef<HTMLIFrameElement>(null)

  useEffect(() => {
    async function loadUser() {
      try {
        const res = await fetch('/api/auth/me')
        if (res.ok) {
          const data = await res.json()
          setUser(data)
        }
      } catch (err) {
        console.error('Error loading user for donor report:', err)
      } finally {
        setLoading(false)
      }
    }
    loadUser()
  }, [])

  // Load existing estimates when opening modal
  const handleOpenModal = async () => {
    setShowManageModal(true)
    setModalLoading(true)
    setModalStatus('idle')
    setModalError('')
    
    try {
      const res = await fetch('/api/public/admin/carbon-estimate')
      if (res.ok) {
        const data = await res.json()
        setMangroves(data.mangrove_hectares.toString())
        setSeagrass(data.seagrass_hectares.toString())
        setYears(data.restoration_years.toString())
      }
    } catch (err) {
      console.error('Error fetching carbon estimates:', err)
    } finally {
      setModalLoading(false)
    }
  }

  const handleSaveEstimates = async (e: React.FormEvent) => {
    e.preventDefault()
    setModalLoading(true)
    setModalStatus('idle')
    setModalError('')

    const mangVal = parseFloat(mangroves)
    const seagVal = parseFloat(seagrass)
    const yearVal = parseInt(years)

    if (isNaN(mangVal) || mangVal < 0 || isNaN(seagVal) || seagVal < 0 || isNaN(yearVal) || yearVal < 1) {
      setModalError('Por favor ingrese valores numéricos válidos y positivos.')
      setModalLoading(false)
      return
    }

    try {
      const res = await fetch('/api/public/admin/carbon-estimate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          mangrove_hectares: mangVal,
          seagrass_hectares: seagVal,
          restoration_years: yearVal
        })
      })

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}))
        throw new Error(errorData.error || 'Failed to update estimates')
      }

      setModalStatus('success')
      
      // Auto-reload the iframe to reflect changes immediately
      if (iframeRef.current) {
        iframeRef.current.src = iframeRef.current.src
      }
      
      // Close modal after a short delay
      setTimeout(() => {
        setShowManageModal(false)
        setModalStatus('idle')
      }, 2000)
    } catch (err: any) {
      setModalStatus('error')
      setModalError(err.message || 'Error al guardar los datos.')
    } finally {
      setModalLoading(false)
    }
  }

  const getOrgSlug = (email?: string) => {
    if (!email) return 'fundemar'
    if (email.includes('@fundemar.org')) return 'fundemar'
    if (email.includes('@cooperacion.org')) return 'tnc'
    return 'fundemar'
  }

  const orgSlug = getOrgSlug(user?.email)
  const iframeSrc = `/public/impact?org=${orgSlug}`

  if (loading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center bg-[#F9FAFB] min-h-[60vh]">
        <div className="flex flex-col items-center gap-4">
          <div className="w-10 h-10 border-4 border-[#0F6E56] border-t-transparent rounded-full animate-spin" />
          <span className="text-xs text-gray-500 font-semibold uppercase tracking-wider">Cargando reporte de impacto...</span>
        </div>
      </div>
    )
  }

  return (
    <div className="flex-1 flex flex-col min-h-screen bg-[#F9FAFB] font-sans">
      {/* Mini Title Header */}
      <div className="px-6 py-4 border-b border-gray-100 bg-white flex items-center justify-between shadow-[0_1px_3px_rgba(0,0,0,0.01)] shrink-0">
        <div>
          <h1 className="text-sm font-bold text-gray-900 leading-none flex items-center gap-2">
            <Globe className="w-4 h-4 text-[#0F6E56]" />
            Informe de Impacto a Donantes
          </h1>
          <p className="text-[10px] text-gray-400 font-semibold mt-1">
            Visualización integrada del portal público de impacto ecológico y social para la organización {orgSlug.toUpperCase()}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {/* Management Trigger Button */}
          <button
            onClick={handleOpenModal}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-[#0F6E56]/5 text-[#0F6E56] hover:bg-[#0F6E56]/10 text-xs font-bold rounded-lg border border-[#0F6E56]/20 transition-all cursor-pointer"
            title="Administrar Metas e Impacto"
          >
            <Sliders className="w-3.5 h-3.5" />
            <span>Gestionar Impacto</span>
          </button>
          
          <button 
            onClick={() => {
              if (iframeRef.current) {
                iframeRef.current.src = iframeRef.current.src
              }
            }}
            className="p-1.5 hover:bg-gray-50 rounded-lg border border-gray-100 text-gray-400 hover:text-gray-600 transition-colors"
            title="Recargar Reporte"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Embedded Iframe Container */}
      <div className="flex-1 w-full bg-white relative">
        <iframe
          ref={iframeRef}
          src={iframeSrc}
          title="Donor Impact Report"
          className="absolute inset-0 w-full h-full border-none"
          loading="lazy"
          sandbox="allow-scripts allow-same-origin allow-forms"
        />
      </div>

      {/* Management Modal */}
      {showManageModal && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white w-full max-w-md rounded-2xl shadow-2xl border border-gray-100 overflow-hidden relative animate-in fade-in zoom-in-95 duration-200">
            {/* Close button */}
            <button 
              onClick={() => setShowManageModal(false)}
              className="absolute top-4 right-4 p-2 text-gray-400 hover:text-gray-600 rounded-full hover:bg-gray-100 transition-all"
            >
              <X className="w-4 h-4" />
            </button>

            {/* Content */}
            <div className="p-6 space-y-6">
              <div>
                <span className="text-[10px] text-[#0F6E56] font-bold uppercase tracking-wider flex items-center gap-1">
                  <Leaf className="w-3.5 h-3.5" />
                  Métricas de Conservación
                </span>
                <h3 className="text-base font-extrabold text-gray-900 leading-tight mt-1">
                  Gestionar Datos de Carbono Azul
                </h3>
                <p className="text-[10px] text-gray-400 mt-1 leading-normal font-medium">
                  Modifica los valores base de ecosistemas restaurados para actualizar los reportes públicos de forma instantánea.
                </p>
              </div>

              {modalStatus === 'success' && (
                <div className="p-4 bg-emerald-50 border border-emerald-100 rounded-xl flex gap-3 items-center text-emerald-700 animate-in fade-in zoom-in duration-300">
                  <CheckCircle2 className="w-5 h-5 flex-shrink-0" />
                  <div className="text-xs font-bold">¡Estimaciones de carbono guardadas e invalidadas con éxito!</div>
                </div>
              )}

              {modalStatus === 'error' && (
                <div className="p-4 bg-rose-50 border border-rose-100 rounded-xl flex gap-3 items-center text-rose-700 animate-in fade-in zoom-in duration-300">
                  <AlertTriangle className="w-5 h-5 flex-shrink-0" />
                  <div className="text-xs font-bold">{modalError}</div>
                </div>
              )}

              {modalStatus !== 'success' && (
                <form onSubmit={handleSaveEstimates} className="space-y-4">
                  <div className="space-y-1">
                    <span className="text-[10px] text-gray-400 font-bold uppercase">Hectáreas de Manglar Restauradas</span>
                    <input 
                      type="number" 
                      step="0.01"
                      required
                      disabled={modalLoading}
                      value={mangroves}
                      onChange={(e) => setMangroves(e.target.value)}
                      placeholder="e.g. 45.0"
                      className="w-full bg-[#F9FAFB] border border-gray-100 rounded-lg px-3.5 py-2 text-xs text-gray-700 focus:outline-none focus:border-[#0F6E56] font-bold"
                    />
                  </div>

                  <div className="space-y-1">
                    <span className="text-[10px] text-gray-400 font-bold uppercase">Hectáreas de Pastos Marinos Restaurados</span>
                    <input 
                      type="number" 
                      step="0.01"
                      required
                      disabled={modalLoading}
                      value={seagrass}
                      onChange={(e) => setSeagrass(e.target.value)}
                      placeholder="e.g. 120.0"
                      className="w-full bg-[#F9FAFB] border border-gray-100 rounded-lg px-3.5 py-2 text-xs text-gray-700 focus:outline-none focus:border-[#0F6E56] font-bold"
                    />
                  </div>

                  <div className="space-y-1">
                    <span className="text-[10px] text-gray-400 font-bold uppercase">Horizonte de Tiempo de Secuestro (Años)</span>
                    <input 
                      type="number" 
                      required
                      disabled={modalLoading}
                      value={years}
                      onChange={(e) => setYears(e.target.value)}
                      placeholder="e.g. 10"
                      className="w-full bg-[#F9FAFB] border border-gray-100 rounded-lg px-3.5 py-2 text-xs text-gray-700 focus:outline-none focus:border-[#0F6E56] font-bold"
                    />
                  </div>

                  <div className="flex gap-2 justify-end pt-4">
                    <button 
                      type="button"
                      disabled={modalLoading}
                      onClick={() => setShowManageModal(false)}
                      className="px-4 py-2 border border-gray-100 text-gray-500 text-xs font-bold rounded-lg hover:bg-gray-50 transition-colors"
                    >
                      Cancelar
                    </button>
                    <button 
                      type="submit"
                      disabled={modalLoading}
                      className="px-4 py-2 bg-[#0F6E56] hover:bg-[#0A4D3C] disabled:bg-[#0F6E56]/50 text-white text-xs font-bold rounded-lg shadow-sm hover:shadow transition-all flex items-center gap-1.5"
                    >
                      {modalLoading && <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />}
                      <span>Guardar Cambios</span>
                    </button>
                  </div>
                </form>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
