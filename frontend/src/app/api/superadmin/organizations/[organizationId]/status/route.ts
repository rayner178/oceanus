import { NextRequest, NextResponse } from 'next/server'

import { FASTAPI_BASE } from '@/lib/config'
import { requireSuperadmin } from '@/lib/server/auth'

export async function PATCH(
  request: NextRequest,
  { params }: { params: Promise<{ organizationId: string }> }
) {
  const auth = requireSuperadmin(request)
  if ('response' in auth) {
    return auth.response
  }

  const { organizationId } = await params
  const body = await request.json().catch(() => null)
  const status = body?.status

  if (status !== 'active' && status !== 'inactive') {
    return NextResponse.json({ error: 'Status must be active or inactive' }, { status: 400 })
  }

  const response = await fetch(`${FASTAPI_BASE}/organizations/${organizationId}`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${auth.token}`,
    },
    body: JSON.stringify({ status }),
  })

  const data = await response.json().catch(() => ({ detail: 'Backend error' }))
  if (!response.ok) {
    return NextResponse.json(
      { error: data.detail || data.error || 'Failed to update organization' },
      { status: response.status }
    )
  }

  return NextResponse.json(data)
}
