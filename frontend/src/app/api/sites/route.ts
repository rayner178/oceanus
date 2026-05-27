import { NextRequest, NextResponse } from 'next/server'
import { FASTAPI_BASE } from '@/lib/config'

export async function GET(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
    }

    const res = await fetch(`${FASTAPI_BASE}/ingestion/sites`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
    })

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: 'Backend error' }))
      return NextResponse.json(
        { error: errorData.detail || 'Failed to fetch sites' },
        { status: res.status }
      )
    }

    const data = await res.json()
    return NextResponse.json({
      items: data,
      count: data.length
    }, { status: 200 })
  } catch (error) {
    console.error('BFF /api/sites error:', error)
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    )
  }
}
