import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

function parseJwtExpiry(token: string): number | null {
  try {
    const parts = token.split('.');
    if (parts.length !== 3) return null;
    const payload = parts[1];
    const normalized = payload.replace(/-/g, '+').replace(/_/g, '/');
    const decoded = atob(normalized);
    const claims = JSON.parse(decoded);
    return claims.exp || null;
  } catch {
    return null;
  }
}

export function middleware(request: NextRequest) {
  const token = request.cookies.get('access_token')?.value;
  const { pathname } = request.nextUrl;

  // Public routes that don't require authentication
  const isLoginPage = pathname === '/login';
  const isPublicRoute = pathname.startsWith('/public/');

  let isExpired = false;
  if (token) {
    const exp = parseJwtExpiry(token);
    if (!exp || exp * 1000 <= Date.now()) {
      isExpired = true;
    }
  }

  // If no token or expired token and not on login page → redirect to /login
  if ((!token || isExpired) && !isLoginPage && !isPublicRoute) {
    const returnUrl = pathname + request.nextUrl.search;
    const loginUrl = new URL('/login', request.url);
    if (returnUrl && returnUrl !== '/') {
      loginUrl.searchParams.set('returnUrl', returnUrl);
    }
    const response = NextResponse.redirect(loginUrl);
    if (token) {
      response.cookies.delete('access_token');
    }
    return response;
  }

  // If valid token exists and user is on /login → redirect to dashboard
  if (token && !isExpired && isLoginPage) {
    const returnUrl = request.nextUrl.searchParams.get('returnUrl');
    const isSafe = returnUrl && returnUrl.startsWith('/') && !returnUrl.startsWith('//') && !returnUrl.startsWith('/\\');
    const destination = isSafe ? returnUrl : '/';
    return NextResponse.redirect(new URL(destination, request.url));
  }

  return NextResponse.next();
}

// Match all pages except API routes, static files, and metadata files
export const config = {
  matcher: [
    '/((?!api|_next/static|_next/image|favicon.ico|sitemap.xml|robots.txt).*)',
  ],
};
