import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

export function middleware(request: NextRequest) {
  // Check for the JWT token in cookies
  const token = request.cookies.get('access_token')?.value;
  
  // If no token and trying to access a protected route (anything except /login or /api/auth)
  if (!token && !request.nextUrl.pathname.startsWith('/login') && !request.nextUrl.pathname.startsWith('/api') && !request.nextUrl.pathname.startsWith('/_next')) {
    const returnUrl = request.nextUrl.pathname + request.nextUrl.search;
    const loginUrl = new URL('/login', request.url);
    loginUrl.searchParams.set('returnUrl', returnUrl);
    return NextResponse.redirect(loginUrl);
  }
  
  // If token exists and user is on /login, redirect to their destination or /analytics
  if (token && request.nextUrl.pathname.startsWith('/login')) {
    const returnUrl = request.nextUrl.searchParams.get('returnUrl');
    // Basic verification of internal path in middleware (server-side will also validate it)
    const isSafe = returnUrl && returnUrl.startsWith('/') && !returnUrl.startsWith('//') && !returnUrl.startsWith('/\\');
    const destination = isSafe ? returnUrl : '/analytics';
    return NextResponse.redirect(new URL(destination, request.url));
  }
  
  return NextResponse.next();
}

// See "Matching Paths" below to learn more
export const config = {
  matcher: [
    /*
     * Match all request paths except for the ones starting with:
     * - api (API routes)
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico, sitemap.xml, robots.txt (metadata files)
     */
    '/((?!api|_next/static|_next/image|favicon.ico|sitemap.xml|robots.txt).*)',
  ],
};
