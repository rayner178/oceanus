'use client'

import { useState, useEffect } from 'react'
import { Settings, Shield, User, Building, Database } from 'lucide-react'

export default function SettingsPage() {
  const [user, setUser] = useState<{ full_name: string; email: string; roles: string[] } | null>(null)

  useEffect(() => {
    async function loadUser() {
      try {
        const res = await fetch('/api/auth/me')
        if (res.ok) {
          const data = await res.json()
          setUser(data)
        }
      } catch (err) {
        console.error('Error loading user in settings:', err)
      }
    }
    loadUser()
  }, [])

  return (
    <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB]">
      {/* Title Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-bold text-gray-900 leading-none">Configuración</h1>
          <p className="text-xs text-gray-400 font-semibold mt-1">Ajustes del perfil del usuario y la organización</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 max-w-4xl">
        {/* User profile settings card */}
        <div className="bg-white p-6 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.03)] border border-gray-100 flex flex-col gap-4">
          <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider flex items-center gap-2 border-b border-gray-100 pb-3">
            <User className="w-4 h-4 text-[#0F6E56]" />
            Perfil de Usuario
          </h3>
          <div className="space-y-3">
            <div>
              <span className="text-[10px] text-gray-400 font-bold uppercase block">Nombre Completo</span>
              <span className="text-xs font-semibold text-gray-800 block mt-1">
                {user?.full_name || 'Cargando...'}
              </span>
            </div>
            <div>
              <span className="text-[10px] text-gray-400 font-bold uppercase block">Correo Electrónico</span>
              <span className="text-xs font-semibold text-gray-800 block mt-1">
                {user?.email || 'Cargando...'}
              </span>
            </div>
            <div>
              <span className="text-[10px] text-gray-400 font-bold uppercase block">Roles de Acceso</span>
              <div className="flex flex-wrap gap-1 mt-1.5">
                {(user?.roles || []).map(role => (
                  <span key={role} className="text-[9px] bg-[#0F6E56]/5 text-[#0F6E56] font-bold px-2 py-0.5 rounded border border-[#0F6E56]/15 uppercase">
                    {role}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Organization settings card */}
        {(() => {
          const getOrgInfo = (email?: string) => {
            if (!email) return { name: 'Cargando...', slug: '...' }
            if (email.includes('@fundemar.org')) {
              return { name: 'FUNDEMAR', slug: 'fundemar' }
            } else if (email.includes('@cooperacion.org')) {
              return { name: 'TNC - The Nature Conservancy', slug: 'tnc' }
            }
            return { name: 'Organización Colaboradora', slug: 'colaboradora' }
          }
          const org = getOrgInfo(user?.email)
          
          return (
            <div className="bg-white p-6 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.03)] border border-gray-100 flex flex-col gap-4">
              <h3 className="text-xs font-bold text-gray-800 uppercase tracking-wider flex items-center gap-2 border-b border-gray-100 pb-3">
                <Building className="w-4 h-4 text-[#0F6E56]" />
                Organización (Tenant)
              </h3>
              <div className="space-y-3">
                <div>
                  <span className="text-[10px] text-gray-400 font-bold uppercase block">Nombre de Organización</span>
                  <span className="text-xs font-semibold text-gray-800 block mt-1">
                    {org.name}
                  </span>
                </div>
                <div>
                  <span className="text-[10px] text-gray-400 font-bold uppercase block">Slug Workspace</span>
                  <span className="text-xs font-semibold text-gray-800 block mt-1">{org.slug}</span>
                </div>
                <div>
                  <span className="text-[10px] text-gray-400 font-bold uppercase block">Seguridad & Encriptación</span>
                  <div className="flex items-center gap-2 mt-2">
                    <span className="w-2.5 h-2.5 rounded-full bg-[#1D9E75]"></span>
                    <span className="text-xs text-gray-600 font-semibold">Encriptación de Datos Personales Activa (Fernet RSA)</span>
                  </div>
                </div>
              </div>
            </div>
          )
        })()}
      </div>
    </main>
  )
}
