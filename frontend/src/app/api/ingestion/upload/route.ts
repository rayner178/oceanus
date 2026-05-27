import { NextRequest, NextResponse } from 'next/server'
import { FASTAPI_BASE } from '@/lib/config'

export async function POST(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
    }

    const formData = await request.formData()

    const res = await fetch(`${FASTAPI_BASE}/ingestion/datasets/upload`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`,
      },
      body: formData,
    })

    if (!res.ok) {
      const errorText = await res.text()
      console.error('FastAPI upload error response:', errorText)
      let parsedError = 'Failed to upload dataset'
      try {
        const errorData = JSON.parse(errorText)
        parsedError = errorData.detail?.message || errorData.detail || parsedError
      } catch (e) {}
      return NextResponse.json(
        { error: parsedError },
        { status: res.status }
      )
    }

    const data = await res.json()
    return NextResponse.json(data, { status: 200 })
  } catch (error) {
    console.error('BFF /api/ingestion/upload error:', error)
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    )
  }
}
