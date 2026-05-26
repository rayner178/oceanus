'use client'

import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

type Organization = {
  id: string
  slug: string
  name: string
  country_code: string | null
  timezone: string
  status: 'active' | 'inactive' | string
  created_at: string
  updated_at: string
}

type User = {
  id: string
  organization_id: string
  email: string
  full_name: string
  is_active: boolean
  created_at: string
}

type PaginatedResponse<T> = {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

function PaginationControls({
  page,
  totalPages,
  onPrevious,
  onNext,
}: {
  page: number
  totalPages: number
  onPrevious: () => void
  onNext: () => void
}) {
  return (
    <div className="flex items-center justify-between border-t border-gray-200 pt-4 dark:border-gray-700">
      <p className="text-sm text-gray-500 dark:text-gray-400">
        Page {page} of {Math.max(totalPages, 1)}
      </p>
      <div className="flex gap-2">
        <button
          type="button"
          onClick={onPrevious}
          disabled={page <= 1}
          className="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-700 disabled:cursor-not-allowed disabled:opacity-50 dark:border-gray-600 dark:text-gray-200"
        >
          Previous
        </button>
        <button
          type="button"
          onClick={onNext}
          disabled={page >= totalPages}
          className="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-700 disabled:cursor-not-allowed disabled:opacity-50 dark:border-gray-600 dark:text-gray-200"
        >
          Next
        </button>
      </div>
    </div>
  )
}

export function SuperAdminDashboard() {
  const queryClient = useQueryClient()
  const [organizationPage, setOrganizationPage] = useState(1)
  const [usersPage, setUsersPage] = useState(1)
  const [selectedOrganizationId, setSelectedOrganizationId] = useState<string | null>(null)

  const organizationsQuery = useQuery<PaginatedResponse<Organization>>({
    queryKey: ['superadmin-organizations', organizationPage],
    queryFn: async () => {
      const params = new URLSearchParams({
        page: String(organizationPage),
        page_size: '8',
      })
      const response = await fetch(`/api/superadmin/organizations?${params.toString()}`)
      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.error || 'Failed to load organizations')
      }
      return data
    },
  })
  const organizationItems = useMemo(
    () => organizationsQuery.data?.items ?? [],
    [organizationsQuery.data?.items]
  )
  const effectiveSelectedOrganizationId = useMemo(() => {
    if (
      selectedOrganizationId &&
      organizationItems.some((organization) => organization.id === selectedOrganizationId)
    ) {
      return selectedOrganizationId
    }
    return organizationItems[0]?.id ?? null
  }, [organizationItems, selectedOrganizationId])

  const selectedOrganization = useMemo(
    () =>
      organizationItems.find(
        (organization) => organization.id === effectiveSelectedOrganizationId
      ) ?? null,
    [effectiveSelectedOrganizationId, organizationItems]
  )

  const usersQuery = useQuery<PaginatedResponse<User>>({
    queryKey: ['superadmin-users', effectiveSelectedOrganizationId, usersPage],
    enabled: !!effectiveSelectedOrganizationId,
    queryFn: async () => {
      const params = new URLSearchParams({
        organization_id: effectiveSelectedOrganizationId ?? '',
        page: String(usersPage),
        page_size: '10',
      })
      const response = await fetch(`/api/superadmin/users?${params.toString()}`)
      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.error || 'Failed to load organization users')
      }
      return data
    },
  })

  const statusMutation = useMutation({
    mutationFn: async ({
      organizationId,
      status,
    }: {
      organizationId: string
      status: 'active' | 'inactive'
    }) => {
      const response = await fetch(`/api/superadmin/organizations/${organizationId}/status`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ status }),
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.error || 'Failed to update organization status')
      }
      return data
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['superadmin-organizations'] })
    },
  })

  return (
    <div className="min-h-screen bg-gray-50 p-8 dark:bg-gray-900">
      <div className="mx-auto max-w-7xl space-y-6">
        <div className="flex items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">SuperAdmin</h1>
            <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              Global NGO administration with tenant-safe BFF routes and JWT role checks.
            </p>
          </div>
        </div>

        <div className="grid gap-6 xl:grid-cols-[1.2fr_1fr]">
          <section className="rounded-xl border border-gray-200 bg-white shadow-sm dark:border-gray-700 dark:bg-gray-800">
            <div className="border-b border-gray-200 px-6 py-4 dark:border-gray-700">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Organizations</h2>
              <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
                Review NGO status, page through the tenant list, and activate or suspend access.
              </p>
            </div>

            {organizationsQuery.isLoading ? (
              <div className="p-6 text-sm text-gray-500 dark:text-gray-400">Loading organizations...</div>
            ) : organizationsQuery.isError ? (
              <div className="p-6 text-sm text-red-600 dark:text-red-400">
                {organizationsQuery.error.message}
              </div>
            ) : (
              <div className="space-y-4 p-6">
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
                    <thead>
                      <tr className="text-left text-xs font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
                        <th className="pb-3 pr-4">Organization</th>
                        <th className="pb-3 pr-4">Status</th>
                        <th className="pb-3 pr-4">Timezone</th>
                        <th className="pb-3 text-right">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100 dark:divide-gray-800">
                      {organizationItems.map((organization) => {
                        const isSelected = effectiveSelectedOrganizationId === organization.id
                        const nextStatus =
                          organization.status === 'active' ? 'inactive' : 'active'

                        return (
                          <tr
                            key={organization.id}
                            className={`cursor-pointer transition-colors ${
                              isSelected
                                ? 'bg-blue-50 dark:bg-blue-900/20'
                                : 'hover:bg-gray-50 dark:hover:bg-gray-700/40'
                            }`}
                            onClick={() => {
                              setSelectedOrganizationId(organization.id)
                              setUsersPage(1)
                            }}
                          >
                            <td className="py-4 pr-4 align-top">
                              <div className="font-medium text-gray-900 dark:text-white">
                                {organization.name}
                              </div>
                              <div className="text-sm text-gray-500 dark:text-gray-400">
                                {organization.slug}
                              </div>
                            </td>
                            <td className="py-4 pr-4 align-top">
                              <span
                                className={`inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${
                                  organization.status === 'active'
                                    ? 'bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-300'
                                    : 'bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300'
                                }`}
                              >
                                {organization.status}
                              </span>
                            </td>
                            <td className="py-4 pr-4 align-top text-sm text-gray-600 dark:text-gray-300">
                              {organization.timezone}
                            </td>
                            <td className="py-4 text-right align-top">
                              <button
                                type="button"
                                onClick={(event) => {
                                  event.stopPropagation()
                                  statusMutation.mutate({
                                    organizationId: organization.id,
                                    status: nextStatus,
                                  })
                                }}
                                disabled={statusMutation.isPending}
                                className="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 disabled:cursor-not-allowed disabled:opacity-50 dark:border-gray-600 dark:text-gray-200 dark:hover:bg-gray-700"
                              >
                                {organization.status === 'active' ? 'Deactivate' : 'Activate'}
                              </button>
                            </td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>

                <PaginationControls
                  page={organizationsQuery.data?.page ?? 1}
                  totalPages={organizationsQuery.data?.total_pages ?? 1}
                  onPrevious={() => setOrganizationPage((page) => Math.max(1, page - 1))}
                  onNext={() =>
                    setOrganizationPage((page) =>
                      Math.min(organizationsQuery.data?.total_pages ?? page, page + 1)
                    )
                  }
                />
              </div>
            )}
          </section>

          <section className="rounded-xl border border-gray-200 bg-white shadow-sm dark:border-gray-700 dark:bg-gray-800">
            <div className="border-b border-gray-200 px-6 py-4 dark:border-gray-700">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Users</h2>
              <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
                {selectedOrganization
                  ? `Paginated users for ${selectedOrganization.name}.`
                  : 'Select an organization to inspect its users.'}
              </p>
            </div>

            {!effectiveSelectedOrganizationId ? (
              <div className="p-6 text-sm text-gray-500 dark:text-gray-400">
                No organization available on the current page.
              </div>
            ) : usersQuery.isLoading ? (
              <div className="p-6 text-sm text-gray-500 dark:text-gray-400">Loading users...</div>
            ) : usersQuery.isError ? (
              <div className="p-6 text-sm text-red-600 dark:text-red-400">
                {usersQuery.error.message}
              </div>
            ) : (
              <div className="space-y-4 p-6">
                <div className="rounded-lg border border-gray-200 p-4 dark:border-gray-700">
                  <div className="text-sm font-medium text-gray-900 dark:text-white">
                    {selectedOrganization?.name}
                  </div>
                  <div className="mt-1 text-sm text-gray-500 dark:text-gray-400">
                    {selectedOrganization?.slug} | {selectedOrganization?.timezone}
                  </div>
                </div>

                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
                    <thead>
                      <tr className="text-left text-xs font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
                        <th className="pb-3 pr-4">User</th>
                        <th className="pb-3 pr-4">Status</th>
                        <th className="pb-3">Created</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100 dark:divide-gray-800">
                      {usersQuery.data?.items.map((user) => (
                        <tr key={user.id}>
                          <td className="py-4 pr-4">
                            <div className="font-medium text-gray-900 dark:text-white">
                              {user.full_name}
                            </div>
                            <div className="text-sm text-gray-500 dark:text-gray-400">
                              {user.email}
                            </div>
                          </td>
                          <td className="py-4 pr-4">
                            <span
                              className={`inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${
                                user.is_active
                                  ? 'bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-300'
                                  : 'bg-gray-200 text-gray-700 dark:bg-gray-700 dark:text-gray-300'
                              }`}
                            >
                              {user.is_active ? 'active' : 'inactive'}
                            </span>
                          </td>
                          <td className="py-4 text-sm text-gray-600 dark:text-gray-300">
                            {new Date(user.created_at).toLocaleDateString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <PaginationControls
                  page={usersQuery.data?.page ?? 1}
                  totalPages={usersQuery.data?.total_pages ?? 1}
                  onPrevious={() => setUsersPage((page) => Math.max(1, page - 1))}
                  onNext={() =>
                    setUsersPage((page) =>
                      Math.min(usersQuery.data?.total_pages ?? page, page + 1)
                    )
                  }
                />
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  )
}
