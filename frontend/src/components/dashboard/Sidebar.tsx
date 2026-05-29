'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { 
  LayoutDashboard, 
  Eye, 
  Upload, 
  MapPin, 
  Cpu, 
  LineChart, 
  Bell, 
  Users, 
  Settings, 
  LogOut,
  ChevronDown,
  Building,
  Shield,
  Brain,
  Globe
} from 'lucide-react'

export default function Sidebar() {
  const pathname = usePathname()
  const [showOrgDropdown, setShowOrgDropdown] = useState(false)
  const [user, setUser] = useState<{ full_name: string; email: string; roles: string[]; organization_name?: string } | null>(null)
  const [alertCount, setAlertCount] = useState<number>(0)

  // Fetch current user and alert count
  useEffect(() => {
    async function loadData() {
      try {
        const userRes = await fetch('/api/auth/me')
        if (userRes.ok) {
          const userData = await userRes.json()
          // In seed, the organization is "Blue Ocean Conservation"
          setUser({
            ...userData,
            organization_name: userData.organization_name || userData.organization_slug || 'Mi Organización'
          })
        } else if (userRes.status === 401) {
          // Redirect immediately if not authorized (e.g. database was reset)
          window.location.href = '/login'
          return
        }

        const alertRes = await fetch('/api/alerts/count')
        if (alertRes.ok) {
          const alertData = await alertRes.json()
          setAlertCount(alertData.count || 0)
        }
      } catch (err) {
        console.error('Error loading sidebar data:', err)
      }
    }
    loadData()

    // Poll alert count every 30s
    const interval = setInterval(loadData, 30000)
    return () => clearInterval(interval)
  }, [])

  const handleLogout = async () => {
    try {
      await fetch('/api/auth/logout', { method: 'POST' })
      window.location.href = '/login'
    } catch (err) {
      console.error('Logout error:', err)
      window.location.href = '/login'
    }
  }

  const isAdmin = user?.roles?.includes('admin') || user?.roles?.includes('superadmin')

  const navItems = [
    {
      name: "Dashboard",
      href: "/",
      icon: <LayoutDashboard className="w-4 h-4" />
    },
    {
      name: "Observations",
      href: "/observations",
      icon: <Eye className="w-4 h-4" />
    },
    {
      name: "Ingestion",
      href: "/ingestion",
      icon: <Upload className="w-4 h-4" />
    },
    {
      name: "Sites",
      href: "/sites",
      icon: <MapPin className="w-4 h-4" />
    },
    {
      name: "Sensors",
      href: "/sensors",
      icon: <Cpu className="w-4 h-4" />
    },
    {
      name: "Scientific Charts",
      href: "/charts",
      icon: <LineChart className="w-4 h-4" />
    },
    {
      name: "IA & Analítica",
      href: "/analytics",
      icon: <Brain className="w-4 h-4" />
    },
    {
      name: "Alerts",
      href: "/alerts",
      icon: <Bell className="w-4 h-4" />,
      badge: alertCount > 0 ? alertCount : undefined
    },
    ...(isAdmin ? [{
      name: "Users",
      href: "/users",
      icon: <Users className="w-4 h-4" />
    }] : []),
    ...(user?.roles?.includes('superadmin') ? [{
      name: "SuperAdmin",
      href: "/superadmin",
      icon: <Shield className="w-4 h-4" />
    }] : []),
    {
      name: "Settings",
      href: "/settings",
      icon: <Settings className="w-4 h-4" />
    },
    {
      name: "Informe Donantes",
      href: "/donor-report",
      icon: <Globe className="w-4 h-4" />
    }
  ]

  return (
    <aside className="w-64 bg-white text-gray-700 flex flex-col h-screen fixed left-0 top-0 border-r border-gray-200/80 font-sans z-50 shadow-[4px_0_24px_rgba(0,0,0,0.015)]">
      {/* Platform Title */}
      <div className="p-5 flex items-center gap-3 border-b border-gray-100">
        <div className="w-9 h-9 rounded-xl bg-[#0F6E56] flex items-center justify-center text-white shadow-md shadow-[#0F6E56]/15">
          <span className="font-bold text-sm tracking-wide">M</span>
        </div>
        <div>
          <h1 className="font-bold text-gray-900 text-sm leading-tight">Marine Monitor</h1>
          <p className="text-[10px] text-gray-400 font-semibold uppercase tracking-wider">Conservation</p>
        </div>
      </div>

      {/* Organization Switcher */}
      <div className="px-4 py-4 relative">
        <button
          onClick={() => setShowOrgDropdown(!showOrgDropdown)}
          className="w-full flex items-center justify-between p-2.5 bg-gray-50/50 hover:bg-gray-50 rounded-xl border border-gray-200/60 transition-all text-left"
        >
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 rounded-lg bg-[#0F6E56]/10 border border-[#0F6E56]/20 flex items-center justify-center text-[#0F6E56] shrink-0">
              <Building className="w-4 h-4" />
            </div>
            <div className="truncate min-w-0">
              <p className="text-[9px] text-gray-400 leading-none font-bold uppercase tracking-wider">Organización</p>
              <span className="text-xs font-semibold text-gray-800 truncate inline-block w-full mt-1">
                {user?.organization_name || 'Cargando...'}
              </span>
            </div>
          </div>
          <ChevronDown className="w-3.5 h-3.5 text-gray-400 shrink-0" />
        </button>

        {showOrgDropdown && (
          <div className="absolute top-16 left-4 right-4 bg-white border border-gray-100 rounded-xl shadow-lg p-1 z-50">
            <button className="w-full text-left px-3 py-2.5 hover:bg-gray-50 rounded-lg text-xs text-gray-800 font-medium transition-colors">
              Blue Ocean Conservation
            </button>
          </div>
        )}
      </div>

      {/* Navigation List */}
      <nav className="flex-1 overflow-y-auto px-3 space-y-1">
        {navItems.map((item) => {
          const isActive = pathname === item.href
          return (
            <Link
              key={item.name}
              href={item.href}
              className={`flex items-center justify-between px-3 py-2.5 rounded-lg text-xs font-semibold tracking-wide transition-all group ${
                isActive
                  ? "bg-[#0F6E56]/10 text-[#0F6E56]"
                  : "hover:bg-gray-50 hover:text-gray-900 text-gray-500"
              }`}
            >
              <div className="flex items-center gap-3">
                <span className={`${isActive ? "text-[#0F6E56]" : "text-gray-400 group-hover:text-gray-600"}`}>
                  {item.icon}
                </span>
                <span>{item.name}</span>
              </div>
              {item.badge !== undefined && (
                <span className="px-1.5 py-0.5 rounded-full bg-rose-50 text-rose-600 text-[10px] font-bold border border-rose-100">
                  {item.badge}
                </span>
              )}
            </Link>
          )
        })}
      </nav>

      {/* User Profile */}
      <div className="p-4 border-t border-gray-100 bg-gray-50/30">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-9 h-9 rounded-xl bg-gray-200 border border-gray-300/40 flex items-center justify-center text-gray-600 font-bold shrink-0">
              <span className="text-xs">
                {user?.full_name ? user.full_name.split(' ').map(n => n[0]).join('').slice(0, 2).toUpperCase() : 'U'}
              </span>
            </div>
            <div className="truncate min-w-0">
              <h4 className="text-xs font-bold text-gray-800 leading-tight truncate">
                {user?.full_name || 'Cargando...'}
              </h4>
              <p className="text-[10px] text-gray-400 font-medium mt-0.5 capitalize truncate">
                {user?.roles?.[0] || 'Cargando...'}
              </p>
            </div>
          </div>
          <button 
            onClick={handleLogout}
            className="p-1.5 hover:bg-gray-100 rounded-lg text-gray-400 hover:text-gray-600 transition-colors cursor-pointer"
            title="Cerrar Sesión"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </aside>
  )
}
