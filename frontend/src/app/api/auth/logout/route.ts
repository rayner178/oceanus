import { NextResponse } from 'next/server';
import { FASTAPI_BASE } from '@/lib/config';

export async function POST(request: Request) {
  try {
    const refreshToken = request.headers.get('cookie')
      ?.split(';')
      .find((c) => c.trim().startsWith('refresh_token='))
      ?.split('=')[1];

    // Call FastAPI logout endpoint
    if (refreshToken) {
      await fetch(`${FASTAPI_BASE}/auth/logout`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
    }

    // Clear cookies regardless of backend response
    const response = NextResponse.json({ success: true }, { status: 200 });

    response.cookies.set({
      name: 'access_token',
      value: '',
      httpOnly: true,
      secure: process.env.NODE_ENV === 'production',
      sameSite: 'lax',
      path: '/',
      maxAge: 0,
    });

    response.cookies.set({
      name: 'refresh_token',
      value: '',
      httpOnly: true,
      secure: process.env.NODE_ENV === 'production',
      sameSite: 'lax',
      path: '/api/auth/refresh',
      maxAge: 0,
    });

    return response;
  } catch (error) {
    console.error('Logout route error:', error);
    // Even on error, clear cookies to force re-auth
    const response = NextResponse.json({ success: true }, { status: 200 });
    response.cookies.set({ name: 'access_token', value: '', path: '/', maxAge: 0 });
    response.cookies.set({ name: 'refresh_token', value: '', path: '/api/auth/refresh', maxAge: 0 });
    return response;
  }
}
