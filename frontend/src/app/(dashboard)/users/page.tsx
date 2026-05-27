'use client'

import { useState, useEffect } from 'react'
import DataTable from '@/components/ui/DataTable'
import EmptyState from '@/components/ui/EmptyState'
import ErrorState from '@/components/ui/ErrorState'
import { Plus, X, Loader2, UserCheck, ShieldAlert, Mail } from 'lucide-react'

interface User {
  id: string
  email: string
  full_name: string
  is_active: boolean
  created_at: string
  role?: string
}

interface Role {
  id: string
  name: string
  description: string | null
}

export default function UsersPage() {
  const [users, setUsers] = useState<User[]>([])
  const [roles, setRoles] = useState<Role[]>([])
  
  // Auth state
  const [currentUser, setCurrentUser] = useState<{ id: string; roles: string[] } | null>(null)
  
  // Loading & error
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)

  // Pagination states
  const [page, setPage] = useState<number>(1)
  const [totalPages, setTotalPages] = useState<number>(1)
  const [totalRows, setTotalRows] = useState<number>(0)

  // Modal states
  const [showInviteModal, setShowInviteModal] = useState<boolean>(false)
  const [inviteEmail, setInviteEmail] = useState<string>('')
  const [inviteName, setInviteName] = useState<string>('')
  const [inviteRoleId, setInviteRoleId] = useState<string>('')
  const [inviting, setInviting] = useState<boolean>(false)
  const [inviteError, setInviteError] = useState<string | null>(null)

  // Load current user profile & roles
  useEffect(() => {
    async function loadAuth() {
      try {
        const meRes = await fetch('/api/auth/me')
        if (meRes.ok) {
          const meData = await meRes.json()
          setCurrentUser(meData)
        }

        const rolesRes = await fetch('/api/users/roles')
        if (rolesRes.ok) {
          const rolesData = await rolesRes.json()
          setRoles(rolesData || [])
          if (rolesData.length > 0) {
            setInviteRoleId(rolesData[0].id) // Select first role by default
          }
        }
      } catch (err) {
        console.error('Error loading auth or roles:', err)
      }
    }
    loadAuth()
  }, [])

  // Load users list
  const loadUsersList = async () => {
    setLoading(true)
    setError(null)
    try {
      const skip = (page - 1) * 10
      const res = await fetch(`/api/users?skip=${skip}&limit=10`)
      if (!res.ok) throw new Error('Error al obtener la lista de usuarios.')
      const data = await res.json()
      
      // Parse list of users
      const items: User[] = data.items || []
      setUsers(items)

      const total = data.total || items.length
      setTotalRows(total)
      setTotalPages(data.total_pages || Math.ceil(total / 10) || 1)
    } catch (err: any) {
      setError(err.message || 'Error de conexión.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (currentUser) {
      loadUsersList()
    }
  }, [currentUser, page])

  // Change user role
  const handleRoleChange = async (userId: string, newRoleId: string) => {
    try {
      const res = await fetch(`/api/users/${userId}/role`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ role_id: newRoleId })
      })

      if (!res.ok) throw new Error('Fallo al reasignar rol.')
      
      // Update locally
      const selectedRole = roles.find(r => r.id === newRoleId)
      setUsers(prev => prev.map(u => {
        if (u.id === userId) {
          return { ...u, role: selectedRole ? selectedRole.name : u.role }
        }
        return u
      }))
    } catch (err: any) {
      alert(err.message || 'Ocurrió un error.')
    }
  }

  // Toggle user status
  const handleToggleStatus = async (userId: string, currentStatus: boolean) => {
    try {
      const res = await fetch(`/api/users/${userId}/status`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ is_active: !currentStatus })
      })

      if (!res.ok) throw new Error('Fallo al actualizar estado del usuario.')

      // Update locally
      setUsers(prev => prev.map(u => {
        if (u.id === userId) {
          return { ...u, is_active: !currentStatus }
        }
        return u
      }))
    } catch (err: any) {
      alert(err.message || 'Ocurrió un error.')
    }
  }

  // Invite user form submit
  const handleInviteSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setInviting(true)
    setInviteError(null)
    try {
      const res = await fetch('/api/users/invite', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          email: inviteEmail,
          full_name: inviteName,
          role_id: inviteRoleId || null
        })
      })

      if (!res.ok) {
        const errData = await res.json().catch(() => ({ error: 'Error al invitar al usuario.' }))
        throw new Error(errData.error || 'Fallo al invitar.')
      }

      // Success
      setShowInviteModal(false)
      setInviteEmail('')
      setInviteName('')
      
      // Reload list
      await loadUsersList()
    } catch (err: any) {
      setInviteError(err.message || 'Error de conexión.')
    } finally {
      setInviting(false)
    }
  }

  // Check if current user is admin
  const isUserAdmin = currentUser?.roles?.includes('admin') || currentUser?.roles?.includes('superadmin')

  if (currentUser && !isUserAdmin) {
    return (
      <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB] flex flex-col items-center justify-center min-h-[70vh]">
        <div className="bg-white border border-gray-100 rounded-2xl p-10 text-center max-w-md shadow-[0_1px_3px_rgba(0,0,0,0.02)]">
          <div className="w-16 h-16 rounded-full bg-rose-50 flex items-center justify-center text-rose-500 mb-5 mx-auto border border-rose-100/50">
            <ShieldAlert className="w-8 h-8" />
          </div>
          <h2 className="text-lg font-bold text-gray-900 mb-2">Acceso Restringido</h2>
          <p className="text-sm text-gray-500 leading-relaxed">
            Solo los administradores o superadministradores de la organización tienen autorización para gestionar usuarios.
          </p>
        </div>
      </main>
    )
  }

  const columns = [
    {
      key: 'avatar',
      header: 'Usuario',
      render: (row: User) => (
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gray-100 border border-gray-200 flex items-center justify-center text-gray-600 font-bold">
            <span className="text-xs">
              {row.full_name.split(' ').map(n => n[0]).join('').slice(0, 2).toUpperCase()}
            </span>
          </div>
          <div className="flex flex-col">
            <span className="font-bold text-gray-800 leading-tight">{row.full_name}</span>
            <span className="text-[10px] text-gray-400 font-medium mt-0.5">{row.email}</span>
          </div>
        </div>
      )
    },
    {
      key: 'email',
      header: 'Contacto',
      render: (row: User) => (
        <div className="flex items-center gap-1.5 text-xs text-gray-500 font-semibold">
          <Mail className="w-3.5 h-3.5" />
          {row.email}
        </div>
      )
    },
    {
      key: 'role',
      header: 'Rol de Plataforma',
      render: (row: User) => {
        // Prevent admin from editing their own role to avoid lockout
        const isSelf = !!(currentUser && row.id === currentUser.id)
        
        return (
          <select
            disabled={isSelf}
            value={roles.find(r => r.name.toLowerCase() === row.role?.toLowerCase())?.id || ''}
            onChange={(e) => handleRoleChange(row.id, e.target.value)}
            className="bg-gray-50 border border-gray-200 px-2.5 py-1.5 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56] disabled:opacity-60"
          >
            {roles.map(role => (
              <option key={role.id} value={role.id}>{role.name}</option>
            ))}
            {!roles.find(r => r.name.toLowerCase() === row.role?.toLowerCase()) && (
              <option value="">{row.role}</option>
            )}
          </select>
        )
      }
    },
    {
      key: 'created_at',
      header: 'Fecha Registro',
      render: (row: User) => (
        <span className="text-xs text-gray-500 font-semibold">
          {new Date(row.created_at).toLocaleDateString('es-ES')}
        </span>
      )
    },
    {
      key: 'is_active',
      header: 'Estado Cuenta',
      render: (row: User) => {
        const isSelf = !!(currentUser && row.id === currentUser.id)
        return (
          <button
            disabled={isSelf}
            onClick={() => handleToggleStatus(row.id, row.is_active)}
            className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold border transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed ${
              row.is_active 
                ? 'bg-emerald-50 text-emerald-600 border-emerald-100 hover:bg-emerald-100/50' 
                : 'bg-rose-50 text-rose-600 border-rose-100 hover:bg-rose-100/50'
            }`}
          >
            <UserCheck className="w-3.5 h-3.5" />
            {row.is_active ? 'Activo' : 'Suspendido'}
          </button>
        )
      }
    }
  ]

  return (
    <main className="p-6 md:p-8 flex-1 bg-[#F9FAFB] flex flex-col">
      {/* Title Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-bold text-gray-900 leading-none">Miembros de Organización</h1>
          <p className="text-xs text-gray-400 font-semibold mt-1">Administra el personal, accesos y roles de tu workspace</p>
        </div>
        
        <button
          onClick={() => setShowInviteModal(true)}
          className="inline-flex items-center gap-2 px-4 py-2.5 text-xs font-bold text-white bg-[#0F6E56] hover:bg-[#0c5744] active:bg-[#094132] rounded-lg transition-colors shadow-sm cursor-pointer"
        >
          <Plus className="w-4 h-4" />
          Invitar Colaborador
        </button>
      </div>

      {/* Main Table Display */}
      {error ? (
        <ErrorState message={error} onRetry={loadUsersList} />
      ) : loading && users.length === 0 ? (
        <div className="bg-white rounded-xl border border-gray-100 p-12 text-center animate-pulse flex flex-col items-center">
          <div className="w-12 h-12 rounded-full bg-gray-50 mb-3 animate-pulse"></div>
          <div className="h-4 bg-gray-100 rounded w-24 mb-2 animate-pulse"></div>
          <div className="h-3 bg-gray-50 rounded w-44 animate-pulse"></div>
        </div>
      ) : users.length === 0 ? (
        <EmptyState 
          title="Sin Colaboradores" 
          description="Aún no hay usuarios adicionales registrados en tu organización." 
        />
      ) : (
        <DataTable
          columns={columns}
          data={users}
          loading={loading}
          pagination={{
            page: page,
            totalPages: totalPages,
            totalRows: totalRows,
            pageSize: 10
          }}
          onPageChange={setPage}
        />
      )}

      {/* Invite User Modal */}
      {showInviteModal && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-50 animate-in fade-in duration-200">
          <div className="bg-white rounded-[12px] shadow-2xl w-full max-w-md p-6 flex flex-col gap-5 animate-in zoom-in-95 duration-200">
            <div className="flex justify-between items-center border-b border-gray-100 pb-3">
              <h3 className="text-sm font-bold text-gray-800 uppercase tracking-wider flex items-center gap-2">
                <Plus className="w-4 h-4 text-[#0F6E56]" />
                Invitar Colaborador
              </h3>
              <button 
                onClick={() => setShowInviteModal(false)}
                className="p-1 hover:bg-gray-100 rounded-lg text-gray-400 hover:text-gray-600 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleInviteSubmit} className="space-y-4">
              {inviteError && (
                <div className="bg-rose-50 border border-rose-100 rounded-lg p-3 text-xs text-rose-600 font-medium">
                  {inviteError}
                </div>
              )}

              {/* Full name input */}
              <div>
                <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                  Nombre Completo
                </label>
                <input
                  type="text"
                  required
                  value={inviteName}
                  onChange={(e) => setInviteName(e.target.value)}
                  placeholder="ej: Andrés Segovia"
                  className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
                />
              </div>

              {/* Email input */}
              <div>
                <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                  Correo Electrónico
                </label>
                <input
                  type="email"
                  required
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  placeholder="ej: andres@blueocean.org"
                  className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
                />
              </div>

              {/* Role selection */}
              <div>
                <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">
                  Rol Asignado
                </label>
                <select
                  value={inviteRoleId}
                  onChange={(e) => setInviteRoleId(e.target.value)}
                  className="w-full bg-[#F9FAFB] border border-gray-200/80 px-3.5 py-2 rounded-lg text-xs font-semibold text-gray-600 focus:outline-none focus:ring-1 focus:ring-[#0F6E56]"
                >
                  {roles.map(role => (
                    <option key={role.id} value={role.id}>{role.name}</option>
                  ))}
                </select>
              </div>

              <div className="flex gap-3 justify-end pt-3 border-t border-gray-100">
                <button
                  type="button"
                  onClick={() => setShowInviteModal(false)}
                  className="px-4 py-2 text-xs font-bold text-gray-500 hover:bg-gray-50 active:bg-gray-100 rounded-lg border border-gray-200 cursor-pointer"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={inviting}
                  className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-bold text-white bg-[#0F6E56] hover:bg-[#0c5744] rounded-lg shadow-sm disabled:opacity-50 cursor-pointer"
                >
                  {inviting && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                  Enviar Invitación
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </main>
  )
}
