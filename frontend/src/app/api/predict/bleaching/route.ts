import { NextRequest, NextResponse } from 'next/server'
import { FASTAPI_BASE } from '@/lib/config'

export async function GET(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
    }

    const searchParams = request.nextUrl.searchParams
    const sensorId = searchParams.get('sensor_id')
    const queryParams = new URLSearchParams()
    if (sensorId) queryParams.set('sensor_id', sensorId)

    const res = await fetch(`${FASTAPI_BASE}/analytics/predict/bleaching?${queryParams.toString()}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
    })

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: 'Backend error' }))
      return NextResponse.json(
        { error: errorData.detail || 'Failed to fetch predictions' },
        { status: res.status }
      )
    }

    const data = await res.json()
    return NextResponse.json(data, { status: 200 })
  } catch (error) {
    console.error('BFF /api/predict/bleaching GET error:', error)
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 })
  }
}

export async function POST(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
    }

    const body = await request.json()

    const res = await fetch(`${FASTAPI_BASE}/analytics/predict/bleaching`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
      body: JSON.stringify(body),
    })

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: 'Backend error' }))
      return NextResponse.json(
        { error: errorData.detail || 'Failed to trigger bleaching prediction' },
        { status: res.status }
      )
    }

    const data = await res.json()
    return NextResponse.json(data, { status: 202 })
  } catch (error) {
    console.error('BFF /api/predict/bleaching POST error:', error)
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 })
  }
}
