import { NextRequest, NextResponse } from 'next/server'
import { FASTAPI_BASE } from '@/lib/config'

export async function POST(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
    }

    const body = await request.json()
    const { email, full_name, role_id } = body

    const res = await fetch(`${FASTAPI_BASE}/users/invite`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
      body: JSON.stringify({
        email,
        full_name,
        role_id,
      }),
    })

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: 'Failed to invite user' }))
      return NextResponse.json(
        { error: errorData.detail || 'Failed to invite user' },
        { status: res.status }
      )
    }

    const data = await res.json()
    return NextResponse.json(data, { status: 201 })
  } catch (error) {
    console.error('BFF /api/users/invite POST error:', error)
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    )
  }
}
