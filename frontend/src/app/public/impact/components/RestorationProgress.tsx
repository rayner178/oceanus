'use client'

import React from 'react'
import { useLanguage } from '@/context/LanguageContext'
import { RestorationGoal } from '@/types/impact'
import { Target, CheckCircle2 } from 'lucide-react'

interface RestorationProgressProps {
  goals: RestorationGoal[]
}

export default function RestorationProgress({ goals }: RestorationProgressProps) {
  const { language } = useLanguage()

  const translations = {
    es: {
      title: "Metas de Restauración",
      subtitle: "Avance actual frente a objetivos establecidos para el año 2030",
      completed: "completado",
      of: "de"
    },
    en: {
      title: "Restoration Goals",
      subtitle: "Current progress compared to targets set for the year 2030",
      completed: "completed",
      of: "of"
    }
  }

  const t = translations[language]

  return (
    <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-[0_1px_3px_rgba(0,0,0,0.02)] flex flex-col font-sans h-full">
      {/* Header */}
      <div className="mb-6">
        <h3 className="text-base font-extrabold text-gray-800 leading-tight flex items-center gap-2">
          <Target className="w-5 h-5 text-[#0F6E56]" />
          {t.title}
        </h3>
        <p className="text-[11px] text-gray-400 font-semibold leading-normal mt-1">
          {t.subtitle}
        </p>
      </div>

      {/* Progress Cards */}
      <div className="space-y-6 flex-1">
        {goals.map((goal, idx) => {
          const name = language === 'es' ? goal.name_es : goal.name_en
          const pct = Math.min(100, Math.max(0, (goal.current / goal.target) * 100))
          const isDone = pct >= 100

          return (
            <div key={idx} className="space-y-2">
              <div className="flex justify-between items-start">
                <div>
                  <h4 className="text-xs font-bold text-gray-700 leading-tight">
                    {name}
                  </h4>
                  <span className="text-[10px] text-gray-400 font-semibold">
                    {goal.current.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",")} {goal.unit} {t.of} {goal.target.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",")} {goal.unit}
                  </span>
                </div>
                <div className="flex items-center gap-1.5 bg-[#0F6E56]/5 px-2 py-0.5 rounded-full">
                  {isDone ? (
                    <CheckCircle2 className="w-3.5 h-3.5 text-[#0F6E56]" />
                  ) : null}
                  <span className="text-[10px] text-[#0F6E56] font-extrabold">
                    {pct.toFixed(0)}%
                  </span>
                </div>
              </div>

              {/* Progress Bar Container */}
              <div className="w-full h-2 bg-gray-50 rounded-full overflow-hidden border border-gray-100/50">
                <div 
                  className="h-full bg-gradient-to-r from-[#0F6E56] to-[#10B981] rounded-full transition-all duration-1000 ease-out" 
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
