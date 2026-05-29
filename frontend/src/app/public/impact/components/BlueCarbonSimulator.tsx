'use client'

import React, { useState } from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { Compass, Leaf, Calendar, Car, Plane, Info } from 'lucide-react'

interface BlueCarbonSimulatorProps {
  initialMangroves: number
  initialSeagrasses: number
}

export default function BlueCarbonSimulator({ initialMangroves, initialSeagrasses }: BlueCarbonSimulatorProps) {
  const { language } = useLanguage()

  // Slider States
  const [mangroves, setMangroves] = useState<number>(Math.max(10, Math.floor(initialMangroves || 45)))
  const [seagrass, setSeagrass] = useState<number>(Math.max(20, Math.floor(initialSeagrasses || 120)))
  const [years, setYears] = useState<number>(10)

  const translations = {
    es: {
      title: "Simulador Interactivo de Carbono Azul",
      subtitle: "Calcula el impacto de la restauración marina estimando el dióxido de carbono evitado",
      panelTitle: "Área de Restauración Costera",
      mangrovesLabel: "Hectáreas de Manglares",
      seagrassLabel: "Hectáreas de Pastos Marinos",
      periodLabel: "Periodo de Secuestro",
      years: "años",
      resultsTitle: "Equivalente Ecológico Acumulado",
      co2Label: "CO₂ Retenido",
      carsLabel: "Autos Fuera de Circulación",
      carsDesc: "Emisiones anuales promedio evitadas de vehículos de pasajeros.",
      flightsLabel: "Vuelos Transatlánticos Evitados",
      flightsDesc: "Vuelos de ida y vuelta Nueva York - Londres evitados por pasajero.",
      infoBox: "El Carbono Azul costero captura CO₂ hasta 10 veces más rápido que los bosques terrestres. Cada hectárea de manglar absorbe 10.2 t de CO₂ al año, mientras que los pastos marinos absorben 1.44 t.",
      yearsUnit: "Años"
    },
    en: {
      title: "Interactive Blue Carbon Simulator",
      subtitle: "Estimate the ecological impact of coastal restoration in carbon sequestration equivalents",
      panelTitle: "Coastal Restoration Parameters",
      mangrovesLabel: "Mangrove Hectares",
      seagrassLabel: "Seagrass Meadow Hectares",
      periodLabel: "Sequestration Period",
      years: "years",
      resultsTitle: "Estimated Ecological Equivalents",
      co2Label: "CO₂ Captured",
      carsLabel: "Passenger Cars Off the Road",
      carsDesc: "Average annual emissions avoided from standard passenger vehicles.",
      flightsLabel: "Transatlantic Flights Offset",
      flightsDesc: "New York to London round-trip flights offset per single passenger.",
      infoBox: "Coastal Blue Carbon captures CO₂ up to 10 times faster than terrestrial tropical forests. Mangroves store 10.2 t of CO₂ per ha annually, while seagrass meadows store 1.44 t.",
      yearsUnit: "Years"
    }
  }

  const t = translations[language]

  // Scientific CO2 factors (tonnes CO2 per hectare per year)
  const MANGROVE_FACTOR = 10.2
  const SEAGRASS_FACTOR = 1.44

  const mangroveCarbon = mangroves * MANGROVE_FACTOR * years
  const seagrassCarbon = seagrass * SEAGRASS_FACTOR * years
  const totalCarbon = mangroveCarbon + seagrassCarbon

  // 1 passenger car emits ~4.6 tonnes of CO2 per year
  const carEquivalents = totalCarbon / 4.6

  // 1 NY - London round-trip flight per passenger emits ~1.6 tonnes of CO2
  const flightEquivalents = totalCarbon / 1.6

  return (
    <section className="py-20 px-4 bg-slate-900 text-white font-sans">
      <div className="max-w-7xl mx-auto">
        {/* Section Header */}
        <div className="text-center mb-16">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#0F6E56]/30 border border-[#0F6E56]/40 text-[#54d2b2] text-[10px] font-bold uppercase tracking-wider mb-4">
            <Leaf className="w-3.5 h-3.5 animate-bounce" />
            Carbono Azul
          </span>
          <h2 className="text-2xl sm:text-3xl font-extrabold leading-tight">
            {t.title}
          </h2>
          <p className="text-xs text-slate-300 font-semibold mt-2.5 max-w-lg mx-auto">
            {t.subtitle}
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-stretch">
          {/* Sliders Panel */}
          <div className="lg:col-span-5 bg-slate-800/40 p-6 sm:p-8 rounded-2xl border border-white/10 flex flex-col justify-between">
            <div>
              <h3 className="text-sm font-bold uppercase tracking-wider mb-6 flex items-center gap-2 text-slate-200 border-b border-white/10 pb-3">
                <Compass className="w-4 h-4 text-[#0F6E56]" />
                {t.panelTitle}
              </h3>

              <div className="space-y-6">
                {/* Mangroves */}
                <div>
                  <div className="flex justify-between items-center text-xs font-bold mb-2">
                    <span className="text-slate-300">{t.mangrovesLabel}</span>
                    <span className="text-[#54d2b2] font-black">{mangroves} ha</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={200}
                    step={1}
                    value={mangroves}
                    onChange={(e) => setMangroves(parseInt(e.target.value))}
                    className="w-full h-1.5 bg-slate-750 rounded-lg appearance-none cursor-pointer accent-[#0F6E56]"
                  />
                </div>

                {/* Seagrass */}
                <div>
                  <div className="flex justify-between items-center text-xs font-bold mb-2">
                    <span className="text-slate-300">{t.seagrassLabel}</span>
                    <span className="text-[#54d2b2] font-black">{seagrass} ha</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={500}
                    step={5}
                    value={seagrass}
                    onChange={(e) => setSeagrass(parseInt(e.target.value))}
                    className="w-full h-1.5 bg-slate-750 rounded-lg appearance-none cursor-pointer accent-[#0F6E56]"
                  />
                </div>

                {/* Period Years */}
                <div>
                  <div className="flex justify-between items-center text-xs font-bold mb-2">
                    <span className="text-slate-300">{t.periodLabel}</span>
                    <span className="text-[#54d2b2] font-black">{years} {t.years}</span>
                  </div>
                  <input
                    type="range"
                    min={1}
                    max={50}
                    step={1}
                    value={years}
                    onChange={(e) => setYears(parseInt(e.target.value))}
                    className="w-full h-1.5 bg-slate-750 rounded-lg appearance-none cursor-pointer accent-[#0F6E56]"
                  />
                </div>
              </div>
            </div>

            {/* Info Badge */}
            <div className="mt-8 p-4 bg-[#0F6E56]/15 border border-[#0F6E56]/30 rounded-xl flex gap-3 items-start">
              <Info className="w-4 h-4 text-[#54d2b2] shrink-0 mt-0.5" />
              <p className="text-[10px] leading-relaxed text-slate-300 font-semibold">{t.infoBox}</p>
            </div>
          </div>

          {/* Results Panel */}
          <div className="lg:col-span-7 flex flex-col gap-6 justify-between">
            {/* CO2 Output Card */}
            <div className="bg-gradient-to-r from-[#0F6E56]/20 to-slate-800/30 p-6 sm:p-8 rounded-2xl border border-white/10 flex flex-col justify-center items-center text-center shadow-lg">
              <span className="text-xs font-bold uppercase tracking-widest text-[#54d2b2] mb-2">{t.co2Label}</span>
              <span className="text-4xl sm:text-5xl font-black tracking-tight text-white leading-none">
                {Number(totalCarbon).toLocaleString(language === 'es' ? 'es-ES' : 'en-US', { maximumFractionDigits: 0 })}
              </span>
              <span className="text-xs font-bold text-slate-400 uppercase tracking-widest mt-2">t CO₂ equivalente</span>
            </div>

            {/* Equivalents Cards Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 flex-1">
              {/* Cars */}
              <div className="bg-slate-800/30 border border-white/10 p-6 rounded-2xl flex flex-col gap-3 justify-center">
                <div className="flex justify-between items-start">
                  <div className="p-3 bg-[#0F6E56]/20 text-[#54d2b2] rounded-xl border border-[#0F6E56]/30">
                    <Car className="w-6 h-6" />
                  </div>
                </div>
                <div>
                  <span className="text-2xl font-black text-white leading-none">
                    {Number(carEquivalents).toLocaleString(language === 'es' ? 'es-ES' : 'en-US', { maximumFractionDigits: 0 })}
                  </span>
                  <h4 className="text-xs font-bold text-slate-200 uppercase tracking-wider mt-2.5">{t.carsLabel}</h4>
                  <p className="text-[10px] text-slate-400 font-semibold leading-relaxed mt-2">{t.carsDesc}</p>
                </div>
              </div>

              {/* Flights */}
              <div className="bg-slate-800/30 border border-white/10 p-6 rounded-2xl flex flex-col gap-3 justify-center">
                <div className="flex justify-between items-start">
                  <div className="p-3 bg-[#0F6E56]/20 text-[#54d2b2] rounded-xl border border-[#0F6E56]/30">
                    <Plane className="w-6 h-6" />
                  </div>
                </div>
                <div>
                  <span className="text-2xl font-black text-white leading-none">
                    {Number(flightEquivalents).toLocaleString(language === 'es' ? 'es-ES' : 'en-US', { maximumFractionDigits: 0 })}
                  </span>
                  <h4 className="text-xs font-bold text-slate-200 uppercase tracking-wider mt-2.5">{t.flightsLabel}</h4>
                  <p className="text-[10px] text-slate-400 font-semibold leading-relaxed mt-2">{t.flightsDesc}</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
