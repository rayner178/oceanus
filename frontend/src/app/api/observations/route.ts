import { NextRequest, NextResponse } from 'next/server'
import { FASTAPI_BASE } from '@/lib/config'

export async function GET(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
    }

    const searchParams = request.nextUrl.searchParams
    const isExport = searchParams.get('export') === 'true'

    if (isExport) {
      // Export flow
      const queryParams = new URLSearchParams()
      if (searchParams.get('site_id')) queryParams.set('site_id', searchParams.get('site_id')!)
      if (searchParams.get('sensor_id')) queryParams.set('sensor_id', searchParams.get('sensor_id')!)
      if (searchParams.get('date_from')) queryParams.set('date_from', searchParams.get('date_from')!)
      if (searchParams.get('date_to')) queryParams.set('date_to', searchParams.get('date_to')!)

      const res = await fetch(`${FASTAPI_BASE}/ingestion/observations/export?${queryParams.toString()}`, {
        method: 'GET',
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      })

      if (!res.ok) {
        return NextResponse.json({ error: 'Failed to export observations' }, { status: res.status })
      }

      const csvData = await res.text()
      return new NextResponse(csvData, {
        headers: {
          'Content-Type': 'text/csv',
          'Content-Disposition': 'attachment; filename=observations.csv'
        }
      })
    }

    // Regular list flow
    const queryParams = new URLSearchParams()
    if (searchParams.get('site_id')) queryParams.set('site_id', searchParams.get('site_id')!)
    if (searchParams.get('sensor_id')) queryParams.set('sensor_id', searchParams.get('sensor_id')!)
    if (searchParams.get('date_from')) queryParams.set('date_from', searchParams.get('date_from')!)
    if (searchParams.get('date_to')) queryParams.set('date_to', searchParams.get('date_to')!)
    if (searchParams.get('page')) queryParams.set('page', searchParams.get('page')!)
    if (searchParams.get('page_size')) queryParams.set('page_size', searchParams.get('page_size')!)

    const res = await fetch(`${FASTAPI_BASE}/ingestion/observations?${queryParams.toString()}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
    })

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: 'Backend error' }))
      return NextResponse.json(
        { error: errorData.detail || 'Failed to fetch observations' },
        { status: res.status }
      )
    }

    const data = await res.json()
    return NextResponse.json(data, { status: 200 })
  } catch (error) {
    console.error('BFF /api/observations error:', error)
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    )
  }
}
