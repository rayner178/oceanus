'use client'

import { useState, useEffect, Suspense } from 'react'
import { useSearchParams } from 'next/navigation'
import { useMutation } from '@tanstack/react-query'
import { Shield } from 'lucide-react'

function LoginForm() {
  const [organizationSlug, setOrganizationSlug] = useState('blue-ocean-cons') // Default to our seeded organization slug
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [notification, setNotification] = useState<string | null>(null)

  const searchParams = useSearchParams()
  const reason = searchParams?.get('reason')
  const returnUrl = searchParams?.get('returnUrl') || ''

  useEffect(() => {
    if (reason === 'inactive') {
      setNotification('Tu sesión cerró por inactividad. Por favor inicia sesión de nuevo.')
    } else if (reason === 'expired') {
      setNotification('Tu sesión ha expirado. Por favor inicia sesión de nuevo.')
    }

    if (reason) {
      const url = new URL(window.location.href)
      url.searchParams.delete('reason')
      window.history.replaceState({}, '', url.pathname + url.search)
    }
  }, [reason])

  const loginMutation = useMutation({
    mutationFn: async () => {
      const response = await fetch('/api/auth/login', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          organization_slug: organizationSlug,
          email: email,
          password: password,
          returnUrl: returnUrl || '/', // Redirect to dashboard / by default
        }),
      })
      
      const data = await response.json()
      
      if (!response.ok) {
        throw new Error(data.error || 'Credenciales inválidas')
      }
      
      return data
    },
    onSuccess: (data) => {
      window.location.href = data.returnUrl || '/'
    },
    onError: (err: Error) => {
      setError(err.message)
    }
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    loginMutation.mutate()
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F9FAFB] py-12 px-4 sm:px-6 lg:px-8 font-sans">
      <div className="max-w-md w-full space-y-8 bg-white p-8 rounded-[12px] shadow-[0_4px_20px_rgba(0,0,0,0.03)] border border-gray-100">
        <div className="flex flex-col items-center">
          <div className="w-12 h-12 rounded-xl bg-[#0F6E56] flex items-center justify-center text-white shadow-md shadow-[#0F6E56]/10 mb-4">
            <Shield className="w-6 h-6" />
          </div>
          <h2 className="text-center text-2xl font-bold text-gray-900 tracking-tight">
            Marine Monitor
          </h2>
          <p className="mt-1 text-center text-xs text-gray-500">
            Plataforma de Conservación y Monitoreo Marino
          </p>
        </div>

        <form className="mt-8 space-y-5" onSubmit={handleSubmit}>
          {notification && (
            <div className="rounded-lg bg-blue-50/50 p-4 border border-blue-100 flex items-start gap-2.5">
              <p className="text-xs text-blue-700 font-medium">{notification}</p>
            </div>
          )}
          
          {error && (
            <div className="rounded-lg bg-rose-50/50 p-4 border border-rose-100 flex items-start gap-2.5">
              <p className="text-xs text-rose-700 font-medium">{error}</p>
            </div>
          )}

          <div className="space-y-4">
            <div>
              <label htmlFor="organization-slug" className="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5">
                Organización (Slug)
              </label>
              <input
                id="organization-slug"
                name="organization_slug"
                type="text"
                required
                className="appearance-none relative block w-full px-3.5 py-2.5 border border-gray-200 placeholder-gray-400 text-gray-900 rounded-lg focus:outline-none focus:ring-1 focus:ring-[#0F6E56] focus:border-[#0F6E56] text-sm bg-gray-50/30 transition-all"
                placeholder="ej: blue-ocean-cons"
                value={organizationSlug}
                onChange={(e) => setOrganizationSlug(e.target.value)}
              />
            </div>
            
            <div>
              <label htmlFor="email-address" className="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5">
                Correo Electrónico
              </label>
              <input
                id="email-address"
                name="email"
                type="email"
                required
                className="appearance-none relative block w-full px-3.5 py-2.5 border border-gray-200 placeholder-gray-400 text-gray-900 rounded-lg focus:outline-none focus:ring-1 focus:ring-[#0F6E56] focus:border-[#0F6E56] text-sm bg-gray-50/30 transition-all"
                placeholder="cientifico@blueocean.org"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div>
              <label htmlFor="password" className="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5">
                Contraseña
              </label>
              <input
                id="password"
                name="password"
                type="password"
                required
                className="appearance-none relative block w-full px-3.5 py-2.5 border border-gray-200 placeholder-gray-400 text-gray-900 rounded-lg focus:outline-none focus:ring-1 focus:ring-[#0F6E56] focus:border-[#0F6E56] text-sm bg-gray-50/30 transition-all"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loginMutation.isPending}
            className="w-full flex justify-center py-2.5 px-4 border border-transparent text-sm font-semibold rounded-lg text-white bg-[#0F6E56] hover:bg-[#0c5744] active:bg-[#094132] focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-[#0F6E56] transition-colors disabled:opacity-50 shadow-sm cursor-pointer"
          >
            {loginMutation.isPending ? 'Iniciando sesión...' : 'Iniciar Sesión'}
          </button>
        </form>
      </div>
    </div>
  )
}

export default function LoginPage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen flex items-center justify-center bg-[#F9FAFB]">
        <div className="w-8 h-8 border-2 border-[#0F6E56] border-t-transparent rounded-full animate-spin" />
      </div>
    }>
      <LoginForm />
    </Suspense>
  )
}
