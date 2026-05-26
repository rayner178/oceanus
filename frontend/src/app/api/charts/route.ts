import { NextRequest, NextResponse } from 'next/server';
import { FASTAPI_BASE } from '@/lib/config';

export async function GET(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value;

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
    }

    const searchParams = request.nextUrl.searchParams.toString();
    const res = await fetch(`${FASTAPI_BASE}/charts?${searchParams}`, {
      method: 'GET',
      headers: {
        'Authorization': `Bearer ${token}`,
      },
    });

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: 'Failed to fetch charts' }));
      return NextResponse.json(
        { error: errorData.detail || 'Failed to fetch charts' },
        { status: res.status }
      );
    }

    const data = await res.json();
    return NextResponse.json(data, { status: 200 });
  } catch (error) {
    console.error('Fetch charts route error:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}

export async function POST(request: NextRequest) {
  try {
    const token = request.cookies.get('access_token')?.value;

    if (!token) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
    }

    const formData = await request.formData();
    const fileEntry = formData.get('file');

    if (fileEntry && typeof fileEntry !== 'string') {
      const file = fileEntry as File;
      const allowedTypes = [
        'image/png',
        'image/svg+xml',
        'text/html',
        'application/pdf'
      ];
      const allowedExtensions = ['.png', '.svg', '.html', '.pdf'];
      const fileName = file.name.toLowerCase();
      const hasAllowedExtension = allowedExtensions.some(ext => fileName.endsWith(ext));
      const hasAllowedMime = allowedTypes.includes(file.type);

      if (!hasAllowedExtension && !hasAllowedMime) {
        return NextResponse.json(
          { error: 'Unsupported file format. Only PNG, SVG, HTML, and PDF are allowed.' },
          { status: 415 }
        );
      }

      // Check max size (10MB)
      if (file.size > 10 * 1024 * 1024) {
        return NextResponse.json(
          { error: 'File size exceeds the maximum limit of 10MB.' },
          { status: 413 }
        );
      }
    }

    const res = await fetch(`${FASTAPI_BASE}/charts/upload`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`,
      },
      body: formData,
    });

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: 'Failed to upload chart' }));
      return NextResponse.json(
        { error: errorData.detail || 'Failed to upload chart' },
        { status: res.status }
      );
    }

    const data = await res.json();
    const headers: Record<string, string> = {};
    const xDuplicate = res.headers.get('X-Duplicate');
    if (xDuplicate) {
      headers['X-Duplicate'] = xDuplicate;
    }

    return NextResponse.json(data, {
      status: res.status,
      headers
    });
  } catch (error) {
    console.error('Upload chart BFF route error:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
