'use client'

import { useState, useEffect } from 'react'
import { FileCode, Play, Eye, Download, Info, CheckCircle2, AlertTriangle, ChevronRight, BookOpen, Clock } from 'lucide-react'

interface Report {
  id: string
  tipo: string
  titulo: string
  ecosistemas_incluidos: string[]
  sitios_incluidos: string[]
  formato_salida: string
  status: 'pending' | 'completed' | 'failed'
  signed_url: string | null
  created_at: string
}

export default function RReportsGeneratorPage() {
  const [reports, setReports] = useState<Report[]>([])
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [selectedReportId, setSelectedReportId] = useState<string | null>(null)

  // Form states
  const [reportType, setReportType] = useState('comparativo_regional')
  const [title, setTitle] = useState('Análisis de Salud Arrecifal Compuesto - FUNDEMAR')
  const [ecosystems, setEcosystems] = useState<string[]>(['coral'])
  const [outputFormat, setOutputFormat] = useState('html_interactivo')

  const reportPapers = {
    comparativo_regional: {
      paper: "Sellares et al. (2022) - Índice de Salud Arrecifal Compuesto del Caribe",
      desc: "Compara el índice ISA (1.0 - 5.0) en base a cobertura coralina y densidad de macroalgas en Bayahíbe."
    },
    campana_sitio: {
      paper: "Croquer et al. (2023) - Monitoreo de Campañas y Degradación Coralina",
      desc: "Genera la ficha descriptiva de las campañas científicas activas por sitio y su tasa de supervivencia clonal."
    },
    serie_temporal: {
      paper: "FUNDEMAR (2024) - Recuperación Térmica e Intervalos de Confianza",
      desc: "Modelado de series de tiempo de temperatura de sensores y cobertura coralina con bandas de confianza (IC 95%)."
    },
    carbono_azul: {
      paper: "Díaz et al. (2023) - Inventarios de Carbono Orgánico en Praderas de Thalassia",
      desc: "Estima la masa total de carbono azul acumulado en sedimentos de manglares y pastos marinos."
    },
    estado_nacional: {
      paper: "ANAMAR & Ministerio de Medio Ambiente (2024) - Mapa Nacional de Salud Marina",
      desc: "Visualización geoespacial interactiva de calidad de agua y anomalías térmicas en santuarios dominicanos."
    }
  }

  useEffect(() => {
    loadReports()
    const interval = setInterval(loadReports, 10000) // Poll status every 10s
    return () => clearInterval(interval)
  }, [])

  async function loadReports() {
    try {
      const res = await fetch('/api/charts/reports')
      if (res.ok) {
        const data = await res.json()
        setReports(data)
      }
    } catch (err) {
      console.error('Error loading R reports:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleCreateReport = async (e: React.FormEvent) => {
    e.preventDefault()
    setGenerating(true)

    try {
      const res = await fetch('/api/charts/reports', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          tipo: reportType,
          titulo: title.trim() || 'Informe Científico R',
          ecosistemas_incluidos: ecosystems,
          sitios_incluidos: [], // Seeded fallbacks will trigger
          formato_salida: outputFormat
        })
      })

      if (res.ok) {
        const newReport = await res.json()
        setReports((prev) => [newReport, ...prev])
        setSelectedReportId(newReport.id)
        setTitle('')
      } else {
        alert('Error al encolar la generación del reporte R.')
      }
    } catch (err) {
      console.error('Error creating R report:', err)
    } finally {
      setGenerating(false)
    }
  }

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'completed':
        return <span className="px-2 py-0.5 rounded-full text-[9px] bg-emerald-50 text-emerald-700 font-extrabold border border-emerald-100 uppercase">Completado</span>
      case 'pending':
        return <span className="px-2 py-0.5 rounded-full text-[9px] bg-amber-50 text-amber-600 font-extrabold border border-amber-100 uppercase animate-pulse">Generando...</span>
      case 'failed':
        return <span className="px-2 py-0.5 rounded-full text-[9px] bg-rose-50 text-rose-600 font-extrabold border border-rose-100 uppercase">Fallido</span>
      default:
        return status
    }
  }

  const getPaperInfo = (type: string) => {
    return reportPapers[type as keyof typeof reportPapers] || { paper: "Paper de Monitoreo", desc: "Monitoreo integrado" }
  }

  const selectedReport = reports.find(r => r.id === selectedReportId)

  return (
    <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB] flex flex-col font-sans">
      
      {/* Title Header */}
      <div className="flex items-center justify-between mb-8 border-b border-gray-100 pb-4">
        <div>
          <h1 className="text-xl font-bold text-gray-900 leading-none flex items-center gap-2">
            <FileCode className="w-5 h-5 text-[#0F6E56]" />
            Generador de Reportes Científicos R
          </h1>
          <p className="text-xs text-gray-400 font-semibold mt-1">
            Motor de ejecución Rscript integrado para compilar gráficos de alta fidelidad basados en papers de FUNDEMAR
          </p>
        </div>
        <a 
          href="/charts"
          className="text-xs font-extrabold text-[#0F6E56] hover:underline"
        >
          Volver a Biblioteca
        </a>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        
        {/* Left Side - Config Form & Paper citations */}
        <div className="lg:col-span-4 space-y-6">
          
          <div className="bg-white p-6 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.03)] border border-gray-100 flex flex-col gap-5">
            <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider border-b border-gray-50 pb-2">
              🛠️ Configurar Compilación R
            </h3>

            <form onSubmit={handleCreateReport} className="space-y-4">
              <div className="space-y-1">
                <span className="text-[9px] text-gray-400 font-bold uppercase">Tipo de Análisis Científico</span>
                <select
                  value={reportType}
                  onChange={(e) => {
                    setReportType(e.target.value)
                    const details = getPaperInfo(e.target.value)
                    setTitle(`Análisis de ${details.paper.split(' - ')[1]}`)
                  }}
                  className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3 py-2 rounded-lg text-xs font-semibold text-gray-700 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
                >
                  <option value="comparativo_regional">Comparativa Regional (ISA)</option>
                  <option value="campana_sitio">Ficha Descriptiva de Campañas</option>
                  <option value="serie_temporal">Series Temporales e IC 95%</option>
                  <option value="carbono_azul">Carbono Azul Acumulado</option>
                  <option value="estado_nacional">Mapa Nacional de Salud Marina</option>
                </select>
              </div>

              <div className="space-y-1">
                <span className="text-[9px] text-gray-400 font-bold uppercase">Título Personalizado del Reporte</span>
                <input 
                  type="text"
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. Análisis de Salud Arrecifal"
                  className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3 py-2 rounded-lg text-xs text-gray-700 focus:outline-none focus:ring-1 focus:ring-[#0F6E56] font-semibold"
                />
              </div>

              <div className="space-y-1">
                <span className="text-[9px] text-gray-400 font-bold uppercase block">Ecosistemas a Incluir</span>
                <div className="flex gap-4 pt-1">
                  {['coral', 'pasto', 'manglar'].map((eco) => (
                    <label key={eco} className="flex items-center gap-1.5 text-xs text-gray-600 font-semibold cursor-pointer">
                      <input 
                        type="checkbox"
                        checked={ecosystems.includes(eco)}
                        onChange={(e) => {
                          if (e.target.checked) {
                            setEcosystems([...ecosystems, eco])
                          } else {
                            setEcosystems(ecosystems.filter(x => x !== eco))
                          }
                        }}
                        className="rounded text-[#0F6E56] focus:ring-[#0F6E56] border-gray-200"
                      />
                      <span className="capitalize">{eco}</span>
                    </label>
                  ))}
                </div>
              </div>

              <div className="space-y-1">
                <span className="text-[9px] text-gray-400 font-bold uppercase">Formato de Salida R</span>
                <div className="flex gap-4 pt-1">
                  {[
                    { label: 'Plotly Interactivo (HTML)', val: 'html_interactivo' },
                    { label: 'ggplot2 Estático (PNG)', val: 'png' },
                    { label: 'PDF Científico', val: 'pdf' }
                  ].map((format) => (
                    <label key={format.val} className="flex items-center gap-1.5 text-[11px] text-gray-600 font-semibold cursor-pointer">
                      <input 
                        type="radio"
                        name="output_format"
                        checked={outputFormat === format.val}
                        onChange={() => setOutputFormat(format.val)}
                        className="text-[#0F6E56] focus:ring-[#0F6E56] border-gray-200"
                      />
                      <span>{format.label}</span>
                    </label>
                  ))}
                </div>
              </div>

              <button
                type="submit"
                disabled={generating || ecosystems.length === 0}
                className="w-full py-2.5 bg-[#0F6E56] hover:bg-[#0A4D3C] disabled:bg-[#0F6E56]/50 text-white font-extrabold text-xs rounded-xl shadow-md transition-all flex items-center justify-center gap-2 cursor-pointer"
              >
                {generating ? (
                  <>
                    <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    <span>Compilando R...</span>
                  </>
                ) : (
                  <>
                    <Play className="w-3.5 h-3.5 fill-current" />
                    <span>Compilar en Rscript</span>
                  </>
                )}
              </button>
            </form>
          </div>

          {/* Paper Reference Citation Card */}
          {(() => {
            const paperInfo = getPaperInfo(reportType)
            return (
              <div className="bg-emerald-50/20 border border-emerald-100/30 p-5 rounded-2xl space-y-3 animate-in fade-in duration-300">
                <div className="flex gap-2 items-center">
                  <BookOpen className="w-4 h-4 text-[#0F6E56]" />
                  <span className="text-[11px] font-bold text-gray-800">
                    Sustento Científico & Publicaciones
                  </span>
                </div>
                <div>
                  <h4 className="text-[10px] font-extrabold text-[#0F6E56] leading-tight">
                    {paperInfo.paper}
                  </h4>
                  <p className="text-[9px] text-gray-400 font-semibold leading-normal mt-1">
                    {paperInfo.desc}
                  </p>
                </div>
              </div>
            )
          })()}
        </div>

        {/* Right Side - List of Generated Reports & View Panel */}
        <div className="lg:col-span-8 space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            
            {/* List Table */}
            <div className="bg-white p-6 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.03)] border border-gray-100 flex flex-col gap-4 min-h-[300px]">
              <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider border-b border-gray-50 pb-2 flex items-center gap-1.5">
                <Clock className="w-4 h-4 text-[#0F6E56]" />
                Historial de Compilación R
              </h3>
              
              {loading ? (
                <div className="flex-1 flex items-center justify-center">
                  <div className="w-6 h-6 border-2 border-[#0F6E56] border-t-transparent rounded-full animate-spin" />
                </div>
              ) : reports.length === 0 ? (
                <div className="flex-1 flex flex-col items-center justify-center text-center p-6 text-gray-400">
                  <FileCode className="w-8 h-8 text-gray-200 mb-2" />
                  <span className="text-xs font-semibold">No se han generado reportes R aún</span>
                </div>
              ) : (
                <div className="space-y-3 overflow-y-auto max-h-[350px] pr-1">
                  {reports.map((report) => (
                    <div 
                      key={report.id}
                      onClick={() => report.status === 'completed' && setSelectedReportId(report.id)}
                      className={`p-3 rounded-xl border transition-all cursor-pointer flex justify-between items-center ${
                        selectedReportId === report.id
                          ? 'border-[#0F6E56] bg-[#0F6E56]/5'
                          : 'border-gray-50 hover:border-gray-200 bg-[#F9FAFB]/50'
                      }`}
                    >
                      <div className="space-y-1 min-w-0 pr-2">
                        <h4 className="text-xs font-bold text-gray-800 truncate leading-tight">
                          {report.titulo}
                        </h4>
                        <div className="flex gap-2 items-center text-[9px] text-gray-400 font-semibold">
                          <span className="uppercase text-[#0F6E56]">{report.formato_salida.replace('_', ' ')}</span>
                          <span>•</span>
                          <span>{new Date(report.created_at).toLocaleDateString()}</span>
                        </div>
                      </div>
                      <div className="shrink-0 flex items-center gap-2">
                        {getStatusBadge(report.status)}
                        {report.status === 'completed' && (
                          <ChevronRight className="w-4 h-4 text-gray-400" />
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Selected Report details */}
            <div className="bg-white p-6 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.03)] border border-gray-100 flex flex-col justify-between gap-6 min-h-[300px]">
              <div>
                <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider border-b border-gray-50 pb-2">
                  ℹ️ Detalles del Reporte Seleccionado
                </h3>
                
                {selectedReport ? (
                  <div className="mt-4 space-y-4">
                    <div>
                      <span className="text-[9px] text-gray-400 font-bold uppercase block">ID Reporte</span>
                      <span className="text-[10px] text-gray-600 font-mono block mt-0.5">{selectedReport.id}</span>
                    </div>
                    <div>
                      <span className="text-[9px] text-gray-400 font-bold uppercase block">Título del Análisis</span>
                      <span className="text-xs font-extrabold text-gray-800 block mt-0.5">{selectedReport.titulo}</span>
                    </div>
                    <div>
                      <span className="text-[9px] text-gray-400 font-bold uppercase block">Sustento Científico</span>
                      <span className="text-[11px] font-bold text-[#0F6E56] block mt-0.5">{getPaperInfo(selectedReport.tipo).paper}</span>
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <span className="text-[9px] text-gray-400 font-bold uppercase block">Formato</span>
                        <span className="text-xs font-bold text-gray-700 block mt-0.5 uppercase">{selectedReport.formato_salida.replace('_', ' ')}</span>
                      </div>
                      <div>
                        <span className="text-[9px] text-gray-400 font-bold uppercase block">Ecosistemas</span>
                        <span className="text-xs font-bold text-gray-700 block mt-0.5 capitalize">{selectedReport.ecosistemas_incluidos.join(', ')}</span>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="text-center p-8 text-gray-400 flex flex-col items-center justify-center flex-1 mt-6">
                    <Info className="w-7 h-7 text-gray-200 mb-2" />
                    <span className="text-xs font-semibold">Selecciona un reporte completado para ver sus metadatos y opciones</span>
                  </div>
                )}
              </div>

              {selectedReport && selectedReport.signed_url && (
                <div className="flex gap-2 pt-4 border-t border-gray-50">
                  {selectedReport.formato_salida === 'html_interactivo' && (
                    <a
                      href={`/api/charts/reports/${selectedReport.id}/download?expires=${selectedReport.signed_url.split('expires=')[1].split('&')[0]}&signature=${selectedReport.signed_url.split('signature=')[1]}`}
                      target="_blank"
                      rel="noreferrer"
                      className="flex-1 py-2 bg-[#0F6E56] hover:bg-[#0A4D3C] text-white font-extrabold text-xs rounded-lg text-center shadow-sm flex items-center justify-center gap-1.5 transition-all"
                    >
                      <Eye className="w-3.5 h-3.5" />
                      <span>Ver Interactivo</span>
                    </a>
                  )}
                  <a
                    href={`/api/charts/reports/${selectedReport.id}/download?expires=${selectedReport.signed_url.split('expires=')[1].split('&')[0]}&signature=${selectedReport.signed_url.split('signature=')[1]}`}
                    download={`${selectedReport.titulo.replace(/\s+/g, '_')}.${selectedReport.formato_salida === 'html_interactivo' ? 'html' : selectedReport.formato_salida}`}
                    className="py-2 px-3 border border-gray-100 hover:bg-gray-50 text-gray-600 font-bold text-xs rounded-lg flex items-center justify-center gap-1 transition-all"
                    title="Descargar Archivo"
                  >
                    <Download className="w-3.5 h-3.5" />
                  </a>
                </div>
              )}
            </div>

          </div>

          {/* Interactive Report View Iframe (for completed Interactive HTML reports) */}
          {selectedReport && selectedReport.formato_salida === 'html_interactivo' && selectedReport.signed_url && (
            <div className="bg-white p-6 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.03)] border border-gray-100 flex flex-col gap-4">
              <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider border-b border-gray-50 pb-2">
                📊 Visualización del Reporte de R Compilado (Interactivo)
              </h3>
              <div className="w-full h-[380px] rounded-xl overflow-hidden border border-gray-100 relative">
                <iframe
                  src={`/api/charts/reports/${selectedReport.id}/download?expires=${selectedReport.signed_url.split('expires=')[1].split('&')[0]}&signature=${selectedReport.signed_url.split('signature=')[1]}`}
                  title="Plotly R Report"
                  className="w-full h-full border-none"
                />
              </div>
            </div>
          )}
        </div>

      </div>

    </main>
  )
}
