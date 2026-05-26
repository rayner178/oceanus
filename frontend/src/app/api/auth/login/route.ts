import { NextResponse } from 'next/server';
import { FASTAPI_BASE } from '@/lib/config';
export async function POST(request: Request) {
  try {
    const body = await request.json();
    const { email, password, organization_slug, returnUrl } = body;

    // Call the actual FastAPI backend
    const res = await fetch(`${FASTAPI_BASE}/auth/login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        email,
        password,
        organization_slug,
      }),
    });

    if (!res.ok) {
      const errorData = await res.json();
      return NextResponse.json(
        { error: errorData.detail || 'Invalid credentials' },
        { status: res.status }
      );
    }

    const data = await res.json();

    // Validate returnUrl to avoid open redirects (must be internal)
    let validatedReturnUrl = '/analytics';
    if (returnUrl && typeof returnUrl === 'string') {
      const isSafe = returnUrl.startsWith('/') && !returnUrl.startsWith('//') && !returnUrl.startsWith('/\\');
      if (isSafe) {
        validatedReturnUrl = returnUrl;
      }
    }

    // Create the response
    const response = NextResponse.json(
      { success: true, organization_id: data.organization_id, returnUrl: validatedReturnUrl },
      { status: 200 }
    );

    // Set the JWT as an HttpOnly cookie
    response.cookies.set({
      name: 'access_token',
      value: data.access_token,
      httpOnly: true,
      secure: process.env.NODE_ENV === 'production',
      sameSite: 'lax',
      path: '/',
      maxAge: 60 * 60 * 24 * 7, // 1 week
    });

    // Optionally set the refresh token if needed
    if (data.refresh_token) {
      response.cookies.set({
        name: 'refresh_token',
        value: data.refresh_token,
        httpOnly: true,
        secure: process.env.NODE_ENV === 'production',
        sameSite: 'lax',
        path: '/api/auth/refresh', // Restrict path for refresh token
        maxAge: 60 * 60 * 24 * 30, // 30 days
      });
    }

    return response;
  } catch (error) {
    console.error('Login route error:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
