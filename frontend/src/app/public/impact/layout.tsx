import React from 'react'
import { LanguageProvider } from '@/context/LanguageContext'

export const metadata = {
  title: 'Portal de Impacto de Conservación y Monitoreo Marino - Oceanus',
  description: 'Descubre los logros ecológicos, restauración de carbono azul e indicadores biológicos de conservación en el Caribe.',
}

export default function PublicImpactLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <LanguageProvider>
      <div className="min-h-screen bg-[#F9FAFB] text-gray-800 font-sans selection:bg-[#0F6E56]/10 selection:text-[#0F6E56]">
        {children}
      </div>
    </LanguageProvider>
  )
}
