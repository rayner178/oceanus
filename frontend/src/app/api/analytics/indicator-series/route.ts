import { NextRequest, NextResponse } from 'next/server';
import { FASTAPI_BASE } from '@/lib/config';

export async function GET(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value;

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
    }

    // Forward the searchParams query string to FastAPI
    const searchParams = request.nextUrl.searchParams;
    const queryString = searchParams.toString();
    const url = `${FASTAPI_BASE}/analytics/indicator-series?${queryString}`;

    const res = await fetch(url, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
    });

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: 'Backend error' }));
      return NextResponse.json(
        { error: errorData.detail || 'Failed to fetch series' },
        { status: res.status }
      );
    }

    const data = await res.json();
    return NextResponse.json(data, { status: 200 });
  } catch (error) {
    console.error('Analytics route error:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
