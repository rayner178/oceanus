'use client'

import { useState, useEffect } from 'react'
import { 
  Brain, 
  Droplet, 
  Activity, 
  TrendingUp, 
  ShieldAlert, 
  Compass, 
  HelpCircle,
  Percent,
  CheckCircle,
  AlertTriangle,
  FileSpreadsheet
} from 'lucide-react'
import MetricCard from '@/components/ui/MetricCard'
import StatusBadge from '@/components/ui/StatusBadge'
import EmptyState from '@/components/ui/EmptyState'
import ErrorState from '@/components/ui/ErrorState'

interface Sensor {
  id: string
  sensor_type: string
  serial_number: string | null
  status: string
}

interface BleachingPrediction {
  id: string
  sensor_id: string
  prediction_date: string
  degree_heating_weeks: number
  sst_anomaly: number
  risk_level: string
  confidence_score: number
  generated_at: string
}

interface WaterQualityAnalysis {
  id: string
  sensor_id: string
  analysis_date: string
  wqi_score: number
  wqi_class: string
  is_pollution_event: boolean
  generated_at: string
}

export default function AnalyticsPage() {
  const [activeTab, setActiveTab] = useState<'bleaching' | 'wqi' | 'carbon'>('bleaching')
  const [sensors, setSensors] = useState<Sensor[]>([])
  
  // Loading & Error states
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)

  // Prediction states
  const [bleachingPredictions, setBleachingPredictions] = useState<BleachingPrediction[]>([])
  const [selectedSensorBleaching, setSelectedSensorBleaching] = useState<string>('')
  const [mmmThreshold, setMmmThreshold] = useState<number>(28.2)
  const [predictingBleaching, setPredictingBleaching] = useState<boolean>(false)

  // WQI states
  const [wqiAnalyses, setWqiAnalyses] = useState<WaterQualityAnalysis[]>([])
  const [selectedSensorWqi, setSelectedSensorWqi] = useState<string>('')
  const [analyzingWqi, setAnalyzingWqi] = useState<boolean>(false)
  
  // Simulated parameters for WQI trigger inputs
  const [dissolvedOxygen, setDissolvedOxygen] = useState<number>(8.2)
  const [ph, setPh] = useState<number>(7.4)
  const [turbidity, setTurbidity] = useState<number>(3.5)
  const [temperature, setTemperature] = useState<number>(26.8)

  // Carbon estimator states
  const [mangroveHectares, setMangroveHectares] = useState<number>(45)
  const [seagrassHectares, setSeagrassHectares] = useState<number>(120)
  const [restorationYears, setRestorationYears] = useState<number>(10)

  // Load baseline data
  const loadBaselineData = async () => {
    setLoading(true)
    setError(null)
    try {
      // 1. Load Sensors
      const sensorsRes = await fetch('/api/sensors')
      if (!sensorsRes.ok) throw new Error('No se pudieron cargar los sensores.')
      const sensorsData: Sensor[] = await sensorsRes.json()
      setSensors(sensorsData)
      
      if (sensorsData.length > 0) {
        setSelectedSensorBleaching(sensorsData[0].id)
        setSelectedSensorWqi(sensorsData[0].id)
      }

      // 2. Load Bleaching Predictions list
      const bleachRes = await fetch('/api/predict/bleaching')
      if (bleachRes.ok) {
        const bleachData = await bleachRes.json()
        setBleachingPredictions(bleachData || [])
      }

      // 3. Load WQI Analyses list
      const wqiRes = await fetch('/api/predict/water-quality')
      if (wqiRes.ok) {
        const wqiData = await wqiRes.json()
        setWqiAnalyses(wqiData || [])
      }
    } catch (err: any) {
      setError(err.message || 'Error de conexión con el backend.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadBaselineData()
  }, [])

  // Trigger Bleaching prediction handler
  const handleTriggerBleaching = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedSensorBleaching) return

    setPredictingBleaching(true)
    try {
      const res = await fetch('/api/predict/bleaching', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sensor_id: selectedSensorBleaching,
          mmm_threshold: mmmThreshold
        })
      })

      if (!res.ok) throw new Error('Fallo al despachar la predicción en segundo plano.')
      
      // Auto-reload after a short buffer for the worker
      alert('Predicción de blanqueamiento de coral encolada correctamente en Redis. El job de ARQ la procesará de inmediato.')
      setTimeout(async () => {
        const freshRes = await fetch('/api/predict/bleaching')
        if (freshRes.ok) {
          const freshData = await freshRes.json()
          setBleachingPredictions(freshData || [])
        }
        setPredictingBleaching(false)
      }, 3000)

    } catch (err: any) {
      alert(err.message || 'Error al lanzar predicción.')
      setPredictingBleaching(false)
    }
  }

  // Trigger WQI analysis handler
  const handleTriggerWqi = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedSensorWqi) return

    setAnalyzingWqi(true)
    try {
      const res = await fetch('/api/predict/water-quality', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sensor_id: selectedSensorWqi
        })
      })

      if (!res.ok) throw new Error('Fallo al procesar el análisis de calidad.')

      alert('Cálculo WQI y evaluación de contaminación encolado con éxito.')
      setTimeout(async () => {
        const freshRes = await fetch('/api/predict/water-quality')
        if (freshRes.ok) {
          const freshData = await freshRes.json()
          setWqiAnalyses(freshData || [])
        }
        setAnalyzingWqi(false)
      }, 3000)

    } catch (err: any) {
      alert(err.message || 'Error al iniciar análisis.')
      setAnalyzingWqi(false)
    }
  }

  const getRiskBadgeColor = (level: string) => {
    switch (level.toLowerCase()) {
      case 'alert_level_2': return 'bg-red-50 border-red-200 text-red-700'
      case 'alert_level_1': return 'bg-orange-50 border-orange-200 text-orange-700'
      case 'warning': return 'bg-amber-50 border-amber-200 text-amber-700'
      case 'no_stress': return 'bg-emerald-50 border-emerald-200 text-emerald-700'
      default: return 'bg-gray-50 border-gray-200 text-gray-500'
    }
  }

  const getRiskLabel = (level: string) => {
    switch (level.toLowerCase()) {
      case 'alert_level_2': return 'ALERTA NIVEL 2'
      case 'alert_level_1': return 'ALERTA NIVEL 1'
      case 'warning': return 'ADVERTENCIA'
      case 'no_stress': return 'SIN ESTRÉS TÉRMICO'
      default: return 'DESCONOCIDO'
    }
  }

  const getWqiClassColor = (wqiClass: string) => {
    switch (wqiClass.toLowerCase()) {
      case 'excellent': return 'text-emerald-600 bg-emerald-50 border-emerald-100'
      case 'good': return 'text-sky-600 bg-sky-50 border-sky-100'
      case 'poor': return 'text-amber-600 bg-amber-50 border-amber-100'
      case 'very_poor': return 'text-rose-600 bg-rose-50 border-rose-100'
      default: return 'text-gray-500 bg-gray-50 border-gray-100'
    }
  }

  // Carbon estimates constants
  const MANGROVE_FACTOR = 10.2 // Tonnes CO2 sequestered per hectare per year
  const SEAGRASS_FACTOR = 1.44 // Tonnes CO2 sequestered per hectare per year
  
  const mangroveSequestration = mangroveHectares * MANGROVE_FACTOR * restorationYears
  const seagrassSequestration = seagrassHectares * SEAGRASS_FACTOR * restorationYears
  const totalCarbonSequestered = mangroveSequestration + seagrassSequestration

  if (loading) {
    return (
      <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB] animate-pulse">
        <div className="h-4 bg-gray-200 rounded w-32 mb-6"></div>
        <div className="h-8 bg-gray-200 rounded w-64 mb-8"></div>
        <div className="h-48 bg-gray-100 rounded-xl mb-8"></div>
        <div className="h-80 bg-gray-100 rounded-xl"></div>
      </main>
    )
  }

  if (error) {
    return (
      <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB]">
        <ErrorState message={error} onRetry={loadBaselineData} />
      </main>
    )
  }

  return (
    <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB] flex flex-col">
      {/* Title Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-bold text-gray-900 leading-none">Inteligencia Oceánica</h1>
          <p className="text-xs text-gray-400 font-semibold mt-1">Simulación predictiva de IA y estimaciones de carbono azul para restauración marina</p>
        </div>
        
        <div className="inline-flex items-center gap-2 bg-[#0F6E56]/10 px-3.5 py-1.5 rounded-lg border border-[#0F6E56]/20 text-[#0F6E56] font-bold text-xs">
          <Brain className="w-4 h-4 animate-pulse" />
          Modelo IA Activo
        </div>
      </div>

      {/* Tabs selectors */}
      <div className="flex border-b border-gray-200 mb-8 font-bold text-xs uppercase tracking-wider">
        <button
          onClick={() => setActiveTab('bleaching')}
          className={`pb-4 px-6 border-b-2 cursor-pointer transition-all ${
            activeTab === 'bleaching' 
              ? 'border-[#0F6E56] text-[#0F6E56]' 
              : 'border-transparent text-gray-400 hover:text-gray-600'
          }`}
        >
          Blanqueamiento Coral
        </button>
        <button
          onClick={() => setActiveTab('wqi')}
          className={`pb-4 px-6 border-b-2 cursor-pointer transition-all ${
            activeTab === 'wqi' 
              ? 'border-[#0F6E56] text-[#0F6E56]' 
              : 'border-transparent text-gray-400 hover:text-gray-600'
          }`}
        >
          Calidad de Agua (WQI)
        </button>
        <button
          onClick={() => setActiveTab('carbon')}
          className={`pb-4 px-6 border-b-2 cursor-pointer transition-all ${
            activeTab === 'carbon' 
              ? 'border-[#0F6E56] text-[#0F6E56]' 
              : 'border-transparent text-gray-400 hover:text-gray-600'
          }`}
        >
          Carbono Azul
        </button>
      </div>

      {/* Main Tab Area */}
      <div className="flex-1">
        {/* Tab 1: Coral Bleaching Predictor */}
        {activeTab === 'bleaching' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 items-start animate-in fade-in duration-200">
            {/* Simulation controls form */}
            <div className="bg-white p-6 rounded-xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)]">
              <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider mb-4 flex items-center gap-2">
                <Activity className="w-4 h-4 text-[#0F6E56]" />
                Simular Estrés Térmico
              </h3>
              
              <form onSubmit={handleTriggerBleaching} className="space-y-4">
                <div>
                  <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                    Sensor de Temperatura
                  </label>
                  <select
                    value={selectedSensorBleaching}
                    onChange={(e) => setSelectedSensorBleaching(e.target.value)}
                    required
                    className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
                  >
                    {sensors.filter(s => s.sensor_type.toLowerCase().includes('temp') || s.sensor_type.toLowerCase().includes('tele')).map(sensor => (
                      <option key={sensor.id} value={sensor.id}>
                        {sensor.sensor_type.toUpperCase()} ({sensor.serial_number || sensor.id.substring(0,8)})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5 flex justify-between">
                    <span>Umbral MMM (°C)</span>
                    <span className="text-[#0F6E56] font-bold">{mmmThreshold} °C</span>
                  </label>
                  <input
                    type="range"
                    min={26.0}
                    max={30.0}
                    step={0.1}
                    value={mmmThreshold}
                    onChange={(e) => setMmmThreshold(parseFloat(e.target.value))}
                    className="w-full h-1.5 bg-gray-100 rounded-lg appearance-none cursor-pointer accent-[#0F6E56]"
                  />
                  <span className="text-[9px] text-gray-400 block mt-1">Máxima media mensual climatológica del Caribe dominicano.</span>
                </div>

                <button
                  type="submit"
                  disabled={predictingBleaching || !selectedSensorBleaching}
                  className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 text-xs font-bold text-white bg-[#0F6E56] hover:bg-[#0c5744] rounded-lg transition-colors shadow-sm disabled:opacity-50 cursor-pointer"
                >
                  {predictingBleaching ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      Calculando DHW...
                    </>
                  ) : (
                    'Ejecutar Predicción IA'
                  )}
                </button>
              </form>
            </div>

            {/* Results Grid List */}
            <div className="lg:col-span-2 space-y-6">
              <div className="bg-white p-6 rounded-xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)]">
                <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider mb-4">
                  Histórico de Predicciones Realizadas
                </h3>

                {bleachingPredictions.length === 0 ? (
                  <EmptyState 
                    title="Sin Predicciones" 
                    description="No se han ejecutado predicciones de blanqueamiento. Selecciona un sensor de temperatura y haz clic en Ejecutar Predicción IA." 
                  />
                ) : (
                  <div className="space-y-4">
                    {bleachingPredictions.map((pred) => (
                      <div 
                        key={pred.id} 
                        className="p-4 bg-gray-50 border border-gray-200/60 rounded-xl flex flex-col md:flex-row md:items-center justify-between gap-4"
                      >
                        <div className="flex gap-4 items-start">
                          <div className={`p-2 rounded-lg border uppercase font-bold text-[9px] text-center w-24 shrink-0 flex flex-col justify-center min-h-[50px] ${getRiskBadgeColor(pred.risk_level)}`}>
                            {getRiskLabel(pred.risk_level)}
                          </div>
                          <div>
                            <h4 className="text-xs font-bold text-gray-800 leading-none">
                              DHW Acumulado: {Number(pred.degree_heating_weeks).toFixed(2)} °C-semana
                            </h4>
                            <p className="text-[10px] text-gray-400 font-semibold mt-1.5 uppercase tracking-wide">
                              Anomalía SST: +{Number(pred.sst_anomaly).toFixed(2)} °C • Sensor: {pred.sensor_id.substring(0,8)}...
                            </p>
                          </div>
                        </div>

                        <div className="flex items-center gap-6 text-right">
                          <div>
                            <span className="text-[9px] text-gray-400 font-bold block uppercase tracking-wider">Confianza IA</span>
                            <span className="text-xs font-bold text-gray-700 inline-flex items-center gap-0.5">
                              {Number(pred.confidence_score).toFixed(1)}
                              <Percent className="w-3 h-3 text-gray-500" />
                            </span>
                          </div>
                          <div className="text-[10px] text-gray-400 font-semibold">
                            {new Date(pred.generated_at).toLocaleDateString('es-ES')}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Water Quality & WQI index */}
        {activeTab === 'wqi' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 items-start animate-in fade-in duration-200">
            {/* Simulation controls form */}
            <div className="bg-white p-6 rounded-xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)]">
              <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider mb-4 flex items-center gap-2">
                <Droplet className="w-4 h-4 text-[#0F6E56]" />
                Cálculo Calidad WQI
              </h3>
              
              <form onSubmit={handleTriggerWqi} className="space-y-4">
                <div>
                  <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                    Sensor Fisicoquímico
                  </label>
                  <select
                    value={selectedSensorWqi}
                    onChange={(e) => setSelectedSensorWqi(e.target.value)}
                    required
                    className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
                  >
                    {sensors.filter(s => !s.sensor_type.toLowerCase().includes('temp')).map(sensor => (
                      <option key={sensor.id} value={sensor.id}>
                        {sensor.sensor_type.toUpperCase()} ({sensor.serial_number || sensor.id.substring(0,8)})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                      Oxígeno Disp. (mg/L)
                    </label>
                    <input
                      type="number"
                      step={0.1}
                      min={0}
                      max={15}
                      value={dissolvedOxygen}
                      onChange={(e) => setDissolvedOxygen(parseFloat(e.target.value))}
                      className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3 py-1.5 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                      Acidez (pH)
                    </label>
                    <input
                      type="number"
                      step={0.1}
                      min={0}
                      max={14}
                      value={ph}
                      onChange={(e) => setPh(parseFloat(e.target.value))}
                      className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3 py-1.5 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                      Turbidez (NTU)
                    </label>
                    <input
                      type="number"
                      step={0.1}
                      min={0}
                      max={200}
                      value={turbidity}
                      onChange={(e) => setTurbidity(parseFloat(e.target.value))}
                      className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3 py-1.5 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                      Temperatura (°C)
                    </label>
                    <input
                      type="number"
                      step={0.1}
                      min={0}
                      max={40}
                      value={temperature}
                      onChange={(e) => setTemperature(parseFloat(e.target.value))}
                      className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3 py-1.5 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none"
                    />
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={analyzingWqi || !selectedSensorWqi}
                  className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 text-xs font-bold text-white bg-[#0F6E56] hover:bg-[#0c5744] rounded-lg transition-colors shadow-sm disabled:opacity-50 cursor-pointer"
                >
                  {analyzingWqi ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      Calculando WQI...
                    </>
                  ) : (
                    'Calcular Índice WQI'
                  )}
                </button>
              </form>
            </div>

            {/* Results Grid List */}
            <div className="lg:col-span-2 space-y-6">
              <div className="bg-white p-6 rounded-xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)]">
                <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider mb-4">
                  Histórico de Análisis de Calidad WQI
                </h3>

                {wqiAnalyses.length === 0 ? (
                  <EmptyState 
                    title="Sin Análisis WQI" 
                    description="No se han registrado análisis de calidad. Rellena los datos de calidad y haz clic en Calcular Índice WQI." 
                  />
                ) : (
                  <div className="space-y-4">
                    {wqiAnalyses.map((analysis) => (
                      <div 
                        key={analysis.id} 
                        className={`p-4 border rounded-xl flex flex-col md:flex-row md:items-center justify-between gap-4 transition-all duration-200 ${
                          analysis.is_pollution_event 
                            ? 'bg-rose-50/50 border-rose-200/80 hover:bg-rose-50' 
                            : 'bg-gray-50 border-gray-200/60 hover:bg-gray-50'
                        }`}
                      >
                        <div className="flex gap-4 items-start">
                          <div className="shrink-0 flex items-center justify-center">
                            {analysis.is_pollution_event ? (
                              <div className="p-2.5 bg-rose-600/10 text-rose-600 rounded-xl border border-rose-600/20 animate-pulse" title="Alerta de Contaminación Activada">
                                <ShieldAlert className="w-5 h-5" />
                              </div>
                            ) : (
                              <div className="p-2.5 bg-[#0F6E56]/10 text-[#0F6E56] rounded-xl border border-[#0F6E56]/20">
                                <CheckCircle className="w-5 h-5" />
                              </div>
                            )}
                          </div>
                          <div>
                            <div className="flex items-center gap-2">
                              <h4 className="text-xs font-bold text-gray-800 leading-none">
                                Índice WQI: {Number(analysis.wqi_score).toFixed(1)} / 100
                              </h4>
                              <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded border uppercase ${getWqiClassColor(analysis.wqi_class)}`}>
                                {analysis.wqi_class}
                              </span>
                            </div>
                            <p className="text-[10px] text-gray-400 font-semibold mt-2 uppercase tracking-wide">
                              ID Sensor: {analysis.sensor_id.substring(0,8)}... • Evento Contaminante: {analysis.is_pollution_event ? 'Sí' : 'No'}
                            </p>
                          </div>
                        </div>

                        <div className="text-right text-[10px] text-gray-400 font-semibold">
                          Generado: {new Date(analysis.generated_at).toLocaleDateString('es-ES')}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Tab 3: Blue Carbon Estimator */}
        {activeTab === 'carbon' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 items-start animate-in fade-in duration-200">
            {/* Parameter sliders */}
            <div className="bg-white p-6 rounded-xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)] space-y-5">
              <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider mb-4 flex items-center gap-2">
                <Compass className="w-4 h-4 text-[#0F6E56]" />
                Área de Restauración
              </h3>

              {/* Mangrove slider */}
              <div>
                <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5 flex justify-between">
                  <span>Manglares Dominicanos</span>
                  <span className="text-[#0F6E56] font-bold">{mangroveHectares} ha</span>
                </label>
                <input
                  type="range"
                  min={0}
                  max={200}
                  step={1}
                  value={mangroveHectares}
                  onChange={(e) => setMangroveHectares(parseInt(e.target.value))}
                  className="w-full h-1.5 bg-gray-100 rounded-lg appearance-none cursor-pointer accent-[#0F6E56]"
                />
              </div>

              {/* Seagrasses slider */}
              <div>
                <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5 flex justify-between">
                  <span>Praderas de Pastos Marinos</span>
                  <span className="text-[#0F6E56] font-bold">{seagrassHectares} ha</span>
                </label>
                <input
                  type="range"
                  min={0}
                  max={500}
                  step={5}
                  value={seagrassHectares}
                  onChange={(e) => setSeagrassHectares(parseInt(e.target.value))}
                  className="w-full h-1.5 bg-gray-100 rounded-lg appearance-none cursor-pointer accent-[#0F6E56]"
                />
              </div>

              {/* Years slider */}
              <div>
                <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5 flex justify-between">
                  <span>Periodo de Restauración</span>
                  <span className="text-[#0F6E56] font-bold">{restorationYears} años</span>
                </label>
                <input
                  type="range"
                  min={1}
                  max={50}
                  step={1}
                  value={restorationYears}
                  onChange={(e) => setRestorationYears(parseInt(e.target.value))}
                  className="w-full h-1.5 bg-gray-100 rounded-lg appearance-none cursor-pointer accent-[#0F6E56]"
                />
              </div>
            </div>

            {/* Calculations and visual display */}
            <div className="lg:col-span-2 space-y-6">
              {/* Calculations results */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <MetricCard
                  title="Secuestro Manglares"
                  value={`${Number(mangroveSequestration).toLocaleString('es-ES', { maximumFractionDigits: 0 })} t CO₂`}
                  icon={<FileSpreadsheet className="w-5 h-5" />}
                  color="green"
                  loading={false}
                />
                <MetricCard
                  title="Secuestro Pastos"
                  value={`${Number(seagrassSequestration).toLocaleString('es-ES', { maximumFractionDigits: 0 })} t CO₂`}
                  icon={<FileSpreadsheet className="w-5 h-5" />}
                  color="blue"
                  loading={false}
                />
                <MetricCard
                  title="Equivalente CO₂ Total"
                  value={`${Number(totalCarbonSequestered).toLocaleString('es-ES', { maximumFractionDigits: 0 })} t CO₂`}
                  icon={<TrendingUp className="w-5 h-5" />}
                  color="teal"
                  loading={false}
                />
              </div>

              {/* Dynamic Carbon graphic explanation Card */}
              <div className="bg-white p-6 rounded-xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)]">
                <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider mb-4 flex items-center gap-2">
                  <Brain className="w-4 h-4 text-[#0F6E56]" />
                  Impacto Ecológico Estimado
                </h3>

                <div className="p-4 bg-emerald-50/50 border border-emerald-100/50 rounded-xl leading-relaxed text-xs text-slate-700 space-y-3">
                  <p>
                    El **Carbono Azul** representa el dióxido de carbono fijado por los ecosistemas marinos y costeros. Los manglares dominicanos capturan hasta **10.2 toneladas métricas de CO₂ por hectárea al año**, mientras que los pastos marinos almacenan **1.44 toneladas**.
                  </p>
                  <p className="font-semibold text-[#0F6E56]">
                    Con un área total de {mangroveHectares + seagrassHectares} hectáreas restauradas, su proyecto evitará la emisión de {Number(totalCarbonSequestered).toLocaleString('es-ES', { maximumFractionDigits: 0 })} toneladas de CO₂ en {restorationYears} años.
                  </p>
                </div>

                {/* Obsolete Data warning banner */}
                <div className="mt-5 p-4 bg-amber-50/50 border border-amber-100/60 rounded-xl flex gap-3 items-start">
                  <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
                  <div>
                    <h4 className="text-xs font-bold text-amber-800 leading-none">Advertencia de Actualización</h4>
                    <p className="text-[10px] text-amber-700/80 font-medium leading-normal mt-1.5">
                      Los datos científicos de base (línea base ecológica) para Samaná y Bayahibe tienen más de 6 meses de antigüedad. Para garantizar la máxima precisión en el cálculo del Stock de Carbono Azul, se recomienda realizar una campaña de monitoreo e ingesta masiva en la próxima ventana disponible.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </main>
  )
}
interface Loader2Props {
  className?: string
}
function Loader2({ className }: Loader2Props) {
  return (
    <svg 
      className={`animate-spin ${className || ''}`}
      xmlns="http://www.w3.org/2000/svg" 
      fill="none" 
      viewBox="0 0 24 24"
    >
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
    </svg>
  )
}
