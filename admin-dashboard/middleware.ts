// middleware.ts
import { NextRequest, NextResponse } from 'next/server';

export function middleware(request: NextRequest) {
  const token = request.cookies.get('accessToken')?.value;

  // 로그인 페이지는 보호 안함
  if (request.nextUrl.pathname === '/login') {
    return NextResponse.next();
  }

  // /dashboard로 시작하는 경로는 인증 필요
  if (request.nextUrl.pathname.startsWith('/dashboard')) {
    if (!token) {
      return NextResponse.redirect(new URL('/login', request.url));
    }
  }

  return NextResponse.next();
}

export const config = {
  matcher: ['/dashboard/:path*', '/users/:path*', '/credits/:path*', '/payments/:path*', '/logs/:path*'],
};
