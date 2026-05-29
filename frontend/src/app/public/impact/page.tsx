import React from 'react'
import { FASTAPI_BASE } from '@/lib/config'
import ClientImpactPage from './components/ClientImpactPage'

async function getInitialImpactData(org: string) {
  try {
    const res = await fetch(`${FASTAPI_BASE}/public/impact-report?org=${org}`, {
      cache: 'no-store',
    })
    if (!res.ok) {
      console.warn(`Server side pre-fetch failed for org ${org}. Falling back to client-side fetching.`)
      return null
    }
    return await res.json()
  } catch (err) {
    console.error(`BFF public impact report pre-fetch error:`, err)
    return null
  }
}

export default async function PublicImpactPage({
  searchParams,
}: {
  searchParams: Promise<{ org?: string }>
}) {
  const resolvedParams = await searchParams
  const orgSlug = resolvedParams.org || 'fundemar'
  const initialData = await getInitialImpactData(orgSlug)

  return (
    <ClientImpactPage 
      orgSlug={orgSlug} 
      initialData={initialData} 
    />
  )
}
