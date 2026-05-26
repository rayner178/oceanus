import { NextRequest, NextResponse } from 'next/server'

import { FASTAPI_BASE } from '@/lib/config'
import { requireSuperadmin } from '@/lib/server/auth'

function clampPageSize(value: number) {
  return Math.min(Math.max(value, 1), 100)
}

export async function GET(request: NextRequest) {
  const auth = requireSuperadmin(request)
  if ('response' in auth) {
    return auth.response
  }

  const page = Math.max(Number(request.nextUrl.searchParams.get('page') ?? '1'), 1)
  const pageSize = clampPageSize(Number(request.nextUrl.searchParams.get('page_size') ?? '10'))
  const skip = (page - 1) * pageSize

  const url = new URL(`${FASTAPI_BASE}/organizations`)
  url.searchParams.set('skip', String(skip))
  url.searchParams.set('limit', String(pageSize))

  const response = await fetch(url, {
    headers: {
      Authorization: `Bearer ${auth.token}`,
    },
    cache: 'no-store',
  })

  const data = await response.json().catch(() => ({ detail: 'Backend error' }))
  if (!response.ok) {
    return NextResponse.json(
      { error: data.detail || data.error || 'Failed to fetch organizations' },
      { status: response.status }
    )
  }

  const total = Number(data.total ?? 0)
  const totalPages = Math.max(1, Math.ceil(total / pageSize))

  return NextResponse.json({
    items: data.items ?? [],
    total,
    page,
    page_size: pageSize,
    total_pages: totalPages,
  })
}
