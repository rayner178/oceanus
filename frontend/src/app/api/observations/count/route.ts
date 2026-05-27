import { NextRequest, NextResponse } from 'next/server'
import { FASTAPI_BASE } from '@/lib/config'

export async function GET(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
    }

    const res = await fetch(`${FASTAPI_BASE}/ingestion/observations?page=1&page_size=1`, {
      method: 'GET',
      headers: {
        'Authorization': `Bearer ${token}`,
      },
    })

    if (!res.ok) {
      return NextResponse.json({ count: 0 })
    }

    const data = await res.json()
    return NextResponse.json({ count: data.total || 0 }, { status: 200 })
  } catch (error) {
    return NextResponse.json({ count: 0 })
  }
}
