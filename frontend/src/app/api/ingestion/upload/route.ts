import { NextRequest, NextResponse } from 'next/server';
import { FASTAPI_BASE } from '@/lib/config';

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
      const allowedTypes = ['text/csv', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'];
      const allowedExtensions = ['.csv', '.xlsx'];
      const fileName = file.name.toLowerCase();
      const hasAllowedExtension = allowedExtensions.some(ext => fileName.endsWith(ext));
      const hasAllowedMime = allowedTypes.includes(file.type);
      
      if (!hasAllowedExtension && !hasAllowedMime) {
        return NextResponse.json({ error: 'Unsupported file format. Only CSV and XLSX are allowed.' }, { status: 400 });
      }
    }

    const res = await fetch(`${FASTAPI_BASE}/ingestion/datasets/upload`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`,
      },
      body: formData,
    });

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({ detail: 'Backend error' }));
      return NextResponse.json(
        { error: errorData.detail || 'Failed to upload dataset' },
        { status: res.status }
      );
    }

    const data = await res.json();
    return NextResponse.json(data, { status: 201 });
  } catch (error) {
    console.error('Upload route error:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
