import { NextRequest, NextResponse } from 'next/server';
import { FASTAPI_BASE } from '@/lib/config';

export async function GET(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value;

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
    }

    const res = await fetch(`${FASTAPI_BASE}/charts/tags`, {
      method: 'GET',
      headers: {
        'Authorization': `Bearer ${token}`,
      },
    });

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: 'Failed to fetch tags' }));
      return NextResponse.json(
        { error: errorData.detail || 'Failed to fetch tags' },
        { status: res.status }
      );
    }

    const data = await res.json();
    return NextResponse.json(data, { status: 200 });
  } catch (error) {
    console.error('Fetch unique tags BFF route error:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
