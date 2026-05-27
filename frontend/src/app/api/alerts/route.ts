import { NextRequest, NextResponse } from 'next/server'
import { FASTAPI_BASE } from '@/lib/config'

export async function GET(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
    }

    const searchParams = request.nextUrl.searchParams
    const page = Number(searchParams.get('page') || '1')
    const pageSize = Number(searchParams.get('page_size') || '10')

    const res = await fetch(`${FASTAPI_BASE}/analytics/alerts/events`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
    })

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: 'Failed to fetch alerts' }))
      return NextResponse.json(
        { error: errorData.detail || 'Failed to fetch alerts' },
        { status: res.status }
      )
    }

    const data = await res.json()
    
    // Perform BFF-level pagination on the flat list
    const list = Array.isArray(data) ? data : []
    const total = list.length
    const totalPages = Math.ceil(total / pageSize)
    const startIndex = (page - 1) * pageSize
    const paginatedItems = list.slice(startIndex, startIndex + pageSize)

    return NextResponse.json({
      items: paginatedItems,
      total,
      total_pages: totalPages || 1,
      page,
      page_size: pageSize
    }, { status: 200 })
  } catch (error) {
    console.error('BFF /api/alerts GET error:', error)
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    )
  }
}

export async function PATCH(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
    }

    const body = await request.json()
    const { id } = body

    if (!id) {
      return NextResponse.json({ error: 'Alert ID is required' }, { status: 400 })
    }

    const res = await fetch(`${FASTAPI_BASE}/analytics/alerts/events/${id}/resolve`, {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
    })

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: 'Failed to resolve alert' }))
      return NextResponse.json(
        { error: errorData.detail || 'Failed to resolve alert' },
        { status: res.status }
      )
    }

    const data = await res.json()
    return NextResponse.json(data, { status: 200 })
  } catch (error) {
    console.error('BFF /api/alerts PATCH error:', error)
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    )
  }
}
