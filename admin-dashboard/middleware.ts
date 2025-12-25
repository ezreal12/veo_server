// middleware.ts
import { NextRequest, NextResponse } from 'next/server';

export function middleware(request: NextRequest) {
  // 클라이언트 사이드 인증을 사용하므로 미들웨어에서 토큰 확인 불필요
  // 인증은 API 클라이언트의 인터셉터와 API 서버에서 처리됨
  // 로그인 페이지는 항상 접근 가능
  if (request.nextUrl.pathname === '/login') {
    return NextResponse.next();
  }

  // 다른 모든 페이지 허용 (클라이언트에서 인증 확인)
  return NextResponse.next();
}

export const config = {
  matcher: ['/dashboard/:path*', '/users/:path*', '/credits/:path*', '/payments/:path*', '/logs/:path*', '/login'],
};
