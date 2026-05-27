import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

export function middleware(request: NextRequest) {
  const token = request.cookies.get('access_token')?.value;
  const { pathname } = request.nextUrl;

  // Public routes that don't require authentication
  const isLoginPage = pathname === '/login';

  // If no token and not on login page → redirect to /login
  if (!token && !isLoginPage) {
    const returnUrl = pathname + request.nextUrl.search;
    const loginUrl = new URL('/login', request.url);
    if (returnUrl && returnUrl !== '/') {
      loginUrl.searchParams.set('returnUrl', returnUrl);
    }
    return NextResponse.redirect(loginUrl);
  }

  // If token exists and user is on /login → redirect to dashboard
  if (token && isLoginPage) {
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
