import { NextRequest, NextResponse } from 'next/server'
import { FASTAPI_BASE } from '@/lib/config'

export async function GET(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
    }

    const searchParams = request.nextUrl.searchParams
    const indicatorCode = searchParams.get('indicator_code')
    const aggregation = searchParams.get('aggregation') || 'daily'
    const startAt = searchParams.get('start_at')
    const endAt = searchParams.get('end_at')

    // In seed_data, we created the temperature indicator with code="temperatura".
    // We need to resolve the code to its ID to call `/analytics/indicator-series`.
    // Let's fetch all indicators from FastAPI catalog first!
    const catRes = await fetch(`${FASTAPI_BASE}/catalog/indicators`, {
      method: 'GET',
      headers: {
        'Authorization': `Bearer ${token}`,
      },
    })

    if (!catRes.ok) {
      return NextResponse.json({ error: 'Failed to resolve indicator code' }, { status: catRes.status })
    }

    const indicators = await catRes.json()
    const targetCode = indicatorCode || 'temperatura'
    const indicator = indicators.find((ind: any) => ind.code === targetCode)

    if (!indicator) {
      return NextResponse.json({ error: `Indicator with code ${targetCode} not found` }, { status: 404 })
    }

    // Now call analytics/indicator-series with resolved ID!
    const queryParams = new URLSearchParams()
    queryParams.set('indicator_id', indicator.id)
    queryParams.set('aggregation', aggregation)
    if (startAt) queryParams.set('start_at', startAt)
    if (endAt) queryParams.set('end_at', endAt)

    const res = await fetch(`${FASTAPI_BASE}/analytics/indicator-series?${queryParams.toString()}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
    })

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: 'Failed to fetch metrics' }))
      return NextResponse.json(
        { error: errorData.detail || 'Failed to fetch metrics' },
        { status: res.status }
      )
    }

    const data = await res.json()
    return NextResponse.json(data, { status: 200 })
  } catch (error) {
    console.error('BFF /api/analytics/metrics error:', error)
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    )
  }
}
