# API Endpoints

## Base URL
`/api/v1`

## Authentication
- `POST /auth/signup` - 회원가입
- `POST /auth/login` - 로그인
- `POST /auth/logout` - 로그아웃
- `POST /auth/refresh` - 토큰 갱신

## Video Generation
- `POST /video/generate` - 비디오 생성 요청
  - Body: `{ "prompt": "...", "model": "veo-2" }`
- `GET /video/{id}` - 비디오 상세 조회
- `GET /video/{id}/status` - 생성 상태 조회
- `GET /video` - 비디오 목록 (페이지네이션)

## Credit Management
- `GET /credit` - 크레딧 잔액 조회
- `GET /credit/transactions` - 사용 내역 (페이지네이션)

## Payment
- `POST /payment/charge` - 충전 요청
- `POST /payment/webhook` - 결제 완료 Webhook
- `GET /payment/history` - 결제 내역

## Admin (관리자 전용)
- `GET /admin/users` - 회원 목록
- `GET /admin/users/{id}` - 회원 상세
- `PATCH /admin/users/{id}` - 회원 정보 수정
- `POST /admin/credits` - 크레딧 수동 조정
- `GET /admin/payments` - 결제 내역 (전체)

## Authentication Required
- 회원가입, 로그인 제외한 **모든 엔드포인트**는 JWT 인증 필수
- Admin 엔드포인트는 `admin` 역할 필수
