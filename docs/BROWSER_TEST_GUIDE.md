# VEO Server - 브라우저 기반 API 테스트 가이드

**문서 작성일**: 2025-12-22
**현재 프로젝트 버전**: Phase 5 완료, 72.1% 진행도
**테스트 대상**: 프로덕션 준비 완료된 25개 API 엔드포인트

---

## 📋 목차

1. [프로젝트 개요](#프로젝트-개요)
2. [테스트 환경 준비](#테스트-환경-준비)
3. [인증 기능 테스트](#인증-기능-테스트)
4. [비디오 생성 기능 테스트](#비디오-생성-기능-테스트)
5. [크레딧 관리 기능 테스트](#크레딧-관리-기능-테스트)
6. [결제 기능 테스트](#결제-기능-테스트)
7. [전체 워크플로우 테스트](#전체-워크플로우-테스트)
8. [예상 응답 코드](#예상-응답-코드)

---

## 프로젝트 개요

### VEO Server란?

VEO Server는 **AI 기반 비디오 생성 API 플랫폼**입니다.

**핵심 기능**:
- 회원 관리 (회원가입, 로그인, 프로필)
- 비디오 생성 (Google Veo, OpenAI Sora 등 AI 모델 지원)
- 크레딧 관리 (사용량 기반 크레딧 시스템)
- 결제 처리 (Stripe 결제 통합)
- 관리자 대시보드 (Admin 역할)

### API 기본 정보

| 항목 | 값 |
|------|-----|
| **기본 URL** | `http://localhost:8001` |
| **API 경로** | `/api/v1` |
| **전체 기본 URL** | `http://localhost:8001/api/v1` |
| **인증 방식** | JWT (Bearer Token) |
| **응답 형식** | JSON |
| **제약 조건** | Rate Limiting (사용자당 분당 60 요청) |

---

## 테스트 환경 준비

### 필수 도구

#### 1. **권장: Postman (무료)**
- 다운로드: https://www.postman.com/downloads/
- 설치 후 실행, 새로운 Request 생성
- 요청 URL, 메서드, 헤더, 바디 설정 가능

#### 2. **대안: 브라우저 확장 프로그램**
- **Thunder Client** (VS Code 확장)
- **REST Client** (VS Code 확장)
- **ModHeader** (크롬 확장) - 헤더 관리용

#### 3. **모든 브라우저에서 가능: 개발자 도구**
- F12 키 → Console 탭
- fetch() 또는 XMLHttpRequest 사용

#### 4. **터미널 (curl 사용)**
```bash
# curl이 설치되어 있는 경우
curl -X POST http://localhost:8001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "Test1234!"}'
```

### 서버 시작 확인

**1단계**: 터미널에서 서버 상태 확인
```bash
# VEO Server 디렉토리에서
ps aux | grep uvicorn

# 8001 포트에서 실행 중인지 확인
netstat -tuln | grep 8001
```

**2단계**: 헬스체크 API 호출
```bash
# GET http://localhost:8001/health
# 예상 응답: 200 OK {"status": "healthy"}
```

**3단계**: 실패 시 서버 시작
```bash
# VEO Server 디렉토리에서
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

---

## 인증 기능 테스트

인증은 모든 기능의 기반입니다. 먼저 회원가입 → 로그인 → 토큰 획득 순서로 테스트합니다.

### 1️⃣ 회원가입 (Sign Up)

**엔드포인트**: `POST /auth/register`

**요청 예제**:
```json
{
  "email": "testuser@example.com",
  "password": "SecurePassword123!",
  "full_name": "Test User",
  "phone_number": "01012345678"
}
```

**Postman 설정**:
- **Method**: POST
- **URL**: http://localhost:8001/api/v1/auth/register
- **Headers**: Content-Type: application/json
- **Body (raw JSON)**:
```json
{
  "email": "testuser@example.com",
  "password": "SecurePassword123!",
  "full_name": "Test User"
}
```

**예상 응답** (200 Created):
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "testuser@example.com",
  "full_name": "Test User",
  "role": "user",
  "status": "active",
  "created_at": "2025-12-22T10:30:00Z"
}
```

**테스트 시나리오**:
- ✅ 새로운 이메일로 회원가입 → 201 응답
- ❌ 이미 가입된 이메일 → 409 Conflict
- ❌ 비밀번호 8자 미만 → 422 Validation Error
- ❌ 유효하지 않은 이메일 형식 → 422 Validation Error

### 2️⃣ 로그인 (Login)

**엔드포인트**: `POST /auth/login`

**요청 예제**:
```json
{
  "email": "testuser@example.com",
  "password": "SecurePassword123!"
}
```

**Postman 설정**:
- **Method**: POST
- **URL**: http://localhost:8001/api/v1/auth/login
- **Body (raw JSON)**:
```json
{
  "email": "testuser@example.com",
  "password": "SecurePassword123!"
}
```

**예상 응답** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 900,
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "testuser@example.com",
    "full_name": "Test User",
    "role": "user"
  }
}
```

**중요**: `access_token` 값을 복사해 이후 모든 요청에 사용합니다.

**테스트 시나리오**:
- ✅ 정확한 이메일/비밀번호 → 200 OK
- ❌ 잘못된 비밀번호 → 401 Unauthorized
- ❌ 존재하지 않는 이메일 → 401 Unauthorized

### 3️⃣ 내 프로필 조회 (Get My Profile)

**엔드포인트**: `GET /auth/me`

**Postman 설정**:
- **Method**: GET
- **URL**: http://localhost:8001/api/v1/auth/me
- **Headers**:
  - `Authorization`: Bearer {access_token}
  - `Content-Type`: application/json

**{access_token} 대체**:
로그인 응답에서 받은 access_token 값을 붙여넣기

예: `Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...`

**예상 응답** (200 OK):
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "testuser@example.com",
  "full_name": "Test User",
  "role": "user",
  "status": "active",
  "created_at": "2025-12-22T10:30:00Z",
  "updated_at": "2025-12-22T10:30:00Z"
}
```

**테스트 시나리오**:
- ✅ 유효한 토큰 → 200 OK
- ❌ 없는 토큰 → 401 Unauthorized
- ❌ 만료된 토큰 → 401 Token Expired

### 4️⃣ 토큰 갱신 (Refresh Token)

**엔드포인트**: `POST /auth/refresh`

**Postman 설정**:
- **Method**: POST
- **URL**: http://localhost:8001/api/v1/auth/refresh
- **Headers**:
  - `Authorization`: Bearer {refresh_token}
  - `Content-Type`: application/json

**예상 응답** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 900
}
```

**테스트 시나리오**:
- ✅ 유효한 refresh_token → 새로운 access_token 발급
- ❌ access_token 사용 → 401 Error

### 5️⃣ 로그아웃 (Logout)

**엔드포인트**: `POST /auth/logout`

**Postman 설정**:
- **Method**: POST
- **URL**: http://localhost:8001/api/v1/auth/logout
- **Headers**: `Authorization: Bearer {access_token}`

**예상 응답** (200 OK):
```json
{
  "message": "Successfully logged out"
}
```

---

## 비디오 생성 기능 테스트

### 1️⃣ 비디오 생성 요청 (Create Video)

**엔드포인트**: `POST /video`

**필수 조건**: 로그인 완료, 충분한 크레딧 (최소 10 크레딧)

**요청 예제**:
```json
{
  "prompt": "A cat playing with a ball in a sunny room",
  "model": "veo-2",
  "resolution": "720p",
  "duration": 10
}
```

**Postman 설정**:
- **Method**: POST
- **URL**: http://localhost:8001/api/v1/video
- **Headers**: `Authorization: Bearer {access_token}`
- **Body (raw JSON)**:
```json
{
  "prompt": "A beautiful sunset over the ocean",
  "model": "veo-2",
  "resolution": "720p"
}
```

**모델 옵션**:
- `veo-2`: Google Veo 2 (권장)
- `veo-1`: Google Veo 1
- `sora`: OpenAI Sora

**해상도 옵션**:
- `720p`: 1280x720
- `1080p`: 1920x1080
- `4k`: 3840x2160

**예상 응답** (201 Created):
```json
{
  "id": "770e8400-e29b-41d4-a716-446655440001",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "prompt": "A beautiful sunset over the ocean",
  "model": "veo-2",
  "resolution": "720p",
  "status": "pending",
  "created_at": "2025-12-22T10:35:00Z"
}
```

**비디오 ID 저장**: 다음 단계에서 사용합니다.

**테스트 시나리오**:
- ✅ 유효한 프롬프트 → 201 Created
- ❌ 크레딧 부족 → 402 Insufficient Credits
- ❌ 인증 없음 → 401 Unauthorized
- ❌ 빈 프롬프트 → 422 Validation Error

### 2️⃣ 비디오 생성 상태 조회 (Get Video Status)

**엔드포인트**: `GET /video/{id}/status`

**Postman 설정**:
- **Method**: GET
- **URL**: http://localhost:8001/api/v1/video/{id}/status
  - `{id}` 부분을 위에서 받은 비디오 ID로 대체
  - 예: http://localhost:8001/api/v1/video/770e8400-e29b-41d4-a716-446655440001/status
- **Headers**: `Authorization: Bearer {access_token}`

**예상 응답** (200 OK):
```json
{
  "id": "770e8400-e29b-41d4-a716-446655440001",
  "status": "processing",
  "progress": 45,
  "estimated_remaining_time": 120
}
```

**상태 값**:
- `pending`: 대기 중
- `queued`: 대기열 진입
- `processing`: 처리 중
- `completed`: 완료
- `failed`: 실패

**테스트 시나리오**:
- ✅ 유효한 비디오 ID → 200 OK
- ❌ 없는 비디오 ID → 404 Not Found
- ❌ 다른 사용자의 비디오 → 403 Forbidden

### 3️⃣ 비디오 목록 조회 (List Videos)

**엔드포인트**: `GET /video?page=1&size=10`

**Postman 설정**:
- **Method**: GET
- **URL**: http://localhost:8001/api/v1/video?page=1&size=10
- **Headers**: `Authorization: Bearer {access_token}`

**쿼리 파라미터**:
- `page`: 페이지 번호 (기본값: 1)
- `size`: 페이지당 항목 수 (기본값: 10, 최대: 100)

**예상 응답** (200 OK):
```json
{
  "data": [
    {
      "id": "770e8400-e29b-41d4-a716-446655440001",
      "prompt": "A beautiful sunset over the ocean",
      "model": "veo-2",
      "status": "completed",
      "created_at": "2025-12-22T10:35:00Z"
    }
  ],
  "pagination": {
    "total": 15,
    "page": 1,
    "size": 10,
    "pages": 2
  }
}
```

**테스트 시나리오**:
- ✅ 기본 요청 → 200 OK
- ✅ 페이지 2 조회 → 200 OK
- ❌ page=0 → 422 Validation Error
- ❌ size=1000 → 422 Validation Error (max 100)

### 4️⃣ 비디오 상세 조회 (Get Video Details)

**엔드포인트**: `GET /video/{id}`

**Postman 설정**:
- **Method**: GET
- **URL**: http://localhost:8001/api/v1/video/{id}
- **Headers**: `Authorization: Bearer {access_token}`

**예상 응답** (200 OK):
```json
{
  "id": "770e8400-e29b-41d4-a716-446655440001",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "prompt": "A beautiful sunset over the ocean",
  "model": "veo-2",
  "resolution": "720p",
  "status": "completed",
  "video_url": "https://storage.example.com/videos/770e8400.mp4",
  "duration": 10,
  "created_at": "2025-12-22T10:35:00Z",
  "completed_at": "2025-12-22T10:55:00Z"
}
```

### 5️⃣ 비디오 삭제 (Delete Video)

**엔드포인트**: `DELETE /video/{id}`

**Postman 설정**:
- **Method**: DELETE
- **URL**: http://localhost:8001/api/v1/video/{id}
- **Headers**: `Authorization: Bearer {access_token}`

**예상 응답** (204 No Content 또는 200 OK):
```json
{
  "message": "Video deleted successfully"
}
```

**테스트 시나리오**:
- ✅ 자신의 비디오 삭제 → 204 No Content
- ❌ 다른 사용자의 비디오 삭제 → 403 Forbidden
- ❌ 없는 비디오 삭제 → 404 Not Found

---

## 크레딧 관리 기능 테스트

### 1️⃣ 크레딧 잔액 조회 (Get Credit Balance)

**엔드포인트**: `GET /credit`

**Postman 설정**:
- **Method**: GET
- **URL**: http://localhost:8001/api/v1/credit
- **Headers**: `Authorization: Bearer {access_token}`

**예상 응답** (200 OK):
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "total_credits": 100,
  "available_credits": 85,
  "reserved_credits": 15,
  "created_at": "2025-12-22T10:30:00Z",
  "updated_at": "2025-12-22T10:50:00Z"
}
```

**크레딧 종류**:
- `total_credits`: 총 크레딧
- `available_credits`: 사용 가능한 크레딧
- `reserved_credits`: 예약된 크레딧 (처리 중인 작업)

**테스트 시나리오**:
- ✅ 인증된 사용자 → 200 OK
- ❌ 인증 없음 → 401 Unauthorized

### 2️⃣ 크레딧 사용 내역 (Get Credit History)

**엔드포인트**: `GET /credit/transactions?page=1&size=20`

**Postman 설정**:
- **Method**: GET
- **URL**: http://localhost:8001/api/v1/credit/transactions?page=1&size=20
- **Headers**: `Authorization: Bearer {access_token}`

**쿼리 파라미터**:
- `page`: 페이지 번호
- `size`: 페이지당 항목 수
- `type`: 거래 유형 필터 (`deduct`, `refund`, `bonus`, `admin_adjust`)

**예상 응답** (200 OK):
```json
{
  "data": [
    {
      "id": "abc12345-def6-7890-ghij-klmn12345678",
      "user_id": "550e8400-e29b-41d4-a716-446655440000",
      "amount": 15,
      "transaction_type": "deduct",
      "reference_id": "770e8400-e29b-41d4-a716-446655440001",
      "description": "Video generation: veo-2 at 720p",
      "created_at": "2025-12-22T10:50:00Z"
    },
    {
      "id": "xyz98765-abc4-3210-defg-hijk98765432",
      "user_id": "550e8400-e29b-41d4-a716-446655440000",
      "amount": 100,
      "transaction_type": "charge",
      "reference_id": "payment-stripe-123",
      "description": "Credit purchase: $10 payment",
      "created_at": "2025-12-22T10:30:00Z"
    }
  ],
  "pagination": {
    "total": 2,
    "page": 1,
    "size": 20,
    "pages": 1
  }
}
```

**거래 유형**:
- `charge`: 크레딧 충전 (구매)
- `deduct`: 크레딧 차감 (사용)
- `refund`: 환불
- `bonus`: 보너스 지급
- `admin_adjust`: 관리자 조정

**테스트 시나리오**:
- ✅ 모든 거래 조회 → 200 OK
- ✅ 특정 유형만 필터링 → 200 OK
- ✅ 페이지네이션 → 200 OK

### 3️⃣ 크레딧 추가 (Admin만) (Add Credits)

**엔드포인트**: `POST /credit/add` (Admin 역할 필수)

**주의**: 일반 사용자는 불가능합니다. Admin 계정 필요.

**요청 예제**:
```json
{
  "amount": 50,
  "reason": "Promotional bonus for new user"
}
```

**예상 응답** (200 OK):
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "new_balance": 150,
  "transaction_id": "bonus-12345-67890"
}
```

---

## 결제 기능 테스트

### 1️⃣ 크레딧 구매 요청 (Create Payment)

**엔드포인트**: `POST /payment/charge`

**요청 예제**:
```json
{
  "amount_usd": 10,
  "credit_amount": 100,
  "payment_method": "card"
}
```

**Postman 설정**:
- **Method**: POST
- **URL**: http://localhost:8001/api/v1/payment/charge
- **Headers**: `Authorization: Bearer {access_token}`
- **Body (raw JSON)**:
```json
{
  "amount_usd": 10,
  "credit_amount": 100,
  "payment_method": "card"
}
```

**결제 방법 옵션**:
- `card`: 신용카드 (Stripe)
- `bank_transfer`: 계좌이체

**예상 응답** (201 Created):
```json
{
  "id": "pay-123456-payment-id",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "amount_usd": 10,
  "credit_amount": 100,
  "status": "pending",
  "stripe_payment_intent_id": "pi_1234567890",
  "payment_url": "https://checkout.stripe.com/...",
  "created_at": "2025-12-22T11:00:00Z"
}
```

**payment_url 저장**: Stripe 결제 페이지로 이동하여 결제 진행

**테스트 시나리오**:
- ✅ 유효한 금액 → 201 Created
- ❌ 0 이하의 금액 → 422 Validation Error
- ❌ 인증 없음 → 401 Unauthorized

### 2️⃣ 결제 완료 (Confirm Payment)

**실제 환경에서의 결제 흐름**:
1. `/payment/charge` 호출 (위)
2. 받은 payment_url에서 Stripe 결제 페이지로 이동
3. 카드 정보 입력 및 결제 진행
4. Stripe에서 Webhook으로 완료 알림
5. 자동으로 크레딧 추가

**테스트 환경에서의 시뮬레이션**:

**엔드포인트**: `POST /payment/confirm/{payment_id}`

**Postman 설정**:
- **Method**: POST
- **URL**: http://localhost:8001/api/v1/payment/confirm/{payment_id}
- **Headers**: `Authorization: Bearer {access_token}`

**예상 응답** (200 OK):
```json
{
  "id": "pay-123456-payment-id",
  "status": "completed",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "amount_usd": 10,
  "credit_amount": 100,
  "completed_at": "2025-12-22T11:05:00Z"
}
```

**테스트 시나리오**:
- ✅ 유효한 payment_id → 200 OK
- ❌ 없는 payment_id → 404 Not Found
- ❌ 이미 완료된 결제 → 409 Conflict

### 3️⃣ 결제 내역 조회 (Get Payment History)

**엔드포인트**: `GET /payment/history?limit=10`

**Postman 설정**:
- **Method**: GET
- **URL**: http://localhost:8001/api/v1/payment/history?limit=10
- **Headers**: `Authorization: Bearer {access_token}`

**쿼리 파라미터**:
- `limit`: 조회할 항목 수 (기본값: 10, 최대: 100)

**예상 응답** (200 OK):
```json
{
  "data": [
    {
      "id": "pay-123456-payment-id",
      "amount_usd": 10,
      "credit_amount": 100,
      "status": "completed",
      "payment_method": "card",
      "completed_at": "2025-12-22T11:05:00Z",
      "created_at": "2025-12-22T11:00:00Z"
    }
  ]
}
```

### 4️⃣ 결제 환불 (Refund Payment)

**엔드포인트**: `POST /payment/refund/{payment_id}`

**Postman 설정**:
- **Method**: POST
- **URL**: http://localhost:8001/api/v1/payment/refund/{payment_id}
- **Headers**: `Authorization: Bearer {access_token}`

**예상 응답** (200 OK):
```json
{
  "id": "pay-123456-payment-id",
  "status": "refunded",
  "refund_amount_usd": 10,
  "refunded_at": "2025-12-22T11:10:00Z"
}
```

**테스트 시나리오**:
- ✅ 완료된 결제 환불 → 200 OK
- ❌ 이미 환불된 결제 → 409 Conflict
- ❌ 없는 payment_id → 404 Not Found

---

## 전체 워크플로우 테스트

### 📍 시나리오 1: 완전한 비디오 생성 워크플로우

**목표**: 회원가입 → 로그인 → 크레딧 조회 → 비디오 생성 → 상태 확인

**단계별 테스트**:

```
1️⃣ 회원가입
   POST /auth/register
   → User ID 저장
   → Status: 201 Created

2️⃣ 로그인
   POST /auth/login
   → Access Token 저장
   → Status: 200 OK

3️⃣ 크레딧 확인
   GET /credit
   → available_credits >= 10 확인
   → Status: 200 OK

4️⃣ 비디오 생성
   POST /video
   → Video ID 저장
   → Status: 201 Created

5️⃣ 상태 확인 (여러 번 반복)
   GET /video/{id}/status
   → Status가 "processing" → "completed"으로 변경
   → Status: 200 OK

6️⃣ 비디오 상세 확인
   GET /video/{id}
   → video_url 확인
   → Status: 200 OK

7️⃣ 크레딧 확인
   GET /credit
   → available_credits 감소 확인
   → Status: 200 OK

8️⃣ 사용 내역 확인
   GET /credit/transactions
   → "deduct" 거래 확인
   → Status: 200 OK
```

**예상 결과**: 모든 단계가 성공 (200/201)

### 📍 시나리오 2: 결제 및 크레딧 충전 워크플로우

**목표**: 결제 요청 → 결제 완료 → 크레딧 추가 확인

**단계별 테스트**:

```
1️⃣ 초기 크레딧 확인
   GET /credit
   → Current balance 저장

2️⃣ 결제 요청
   POST /payment/charge
   → Payment ID 저장
   → Payment URL 확인
   → Status: 201 Created

3️⃣ 결제 완료
   POST /payment/confirm/{payment_id}
   → Status 확인 (completed)
   → Status: 200 OK

4️⃣ 크레딧 증가 확인
   GET /credit
   → 크레딧이 증가했는지 확인
   → Status: 200 OK

5️⃣ 결제 내역 확인
   GET /payment/history
   → 방금 진행한 결제 확인
   → Status: "completed" 확인
   → Status: 200 OK
```

**예상 결과**: 크레딧이 정확히 증가 (payment 결과 × 환율)

### 📍 시나리오 3: 에러 처리 테스트

**목표**: 오류 상황에 대한 적절한 에러 응답 확인

**테스트 케이스**:

```
❌ 인증 없이 보호된 엔드포인트 접근
   GET /credit
   → Status: 401 Unauthorized
   → Message: "Authentication required"

❌ 유효하지 않은 토큰
   GET /credit (Invalid Token)
   → Status: 401 Unauthorized

❌ 크레딧 부족한 상황
   POST /video (insufficient_credits)
   → Status: 402 Insufficient Credits
   → Message: "User has insufficient credits"

❌ 다른 사용자의 비디오 조회
   GET /video/{other_user_video_id}
   → Status: 403 Forbidden

❌ 없는 리소스
   GET /video/nonexistent-id
   → Status: 404 Not Found

❌ 잘못된 입력값
   POST /video (empty_prompt)
   → Status: 422 Validation Error
   → Detailed error message
```

**예상 결과**: 모든 에러 상황에서 적절한 상태 코드와 메시지 반환

---

## 예상 응답 코드

### HTTP 상태 코드 참조

| 상태 코드 | 의미 | 예시 |
|----------|------|------|
| **200** | OK | 조회, 수정 성공 |
| **201** | Created | 리소스 생성 성공 |
| **204** | No Content | 삭제 성공 |
| **400** | Bad Request | 요청 형식 오류 |
| **401** | Unauthorized | 인증 필요 또는 토큰 무효 |
| **402** | Payment Required | 크레딧 부족 |
| **403** | Forbidden | 권한 부족 (Admin 필요 등) |
| **404** | Not Found | 리소스 없음 |
| **409** | Conflict | 중복 (이메일 중복 등) |
| **422** | Unprocessable Entity | 입력값 검증 실패 |
| **429** | Too Many Requests | Rate Limit 초과 |
| **500** | Internal Server Error | 서버 에러 |

### 응답 형식

**성공 응답**:
```json
{
  "data": { /* 리소스 */ },
  "message": "Operation successful"
}
```

**오류 응답**:
```json
{
  "error": "error_code",
  "message": "Detailed error message",
  "status_code": 400,
  "details": {
    "field": "error details"
  }
}
```

---

## 추가 팁

### 1. Postman 컬렉션 생성

**Postman에서 컬렉션 저장**:
1. 모든 요청 생성 후 상단 메뉴 "Save as Collection" 선택
2. Collection 이름 입력 (예: "VEO Server API Tests")
3. 다른 팀원과 공유 가능

### 2. 환경 변수 활용

**Postman 환경 변수 설정**:
```json
{
  "base_url": "http://localhost:8001/api/v1",
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "video_id": "770e8400-e29b-41d4-a716-446655440001"
}
```

**URL에서 사용**:
```
{{base_url}}/auth/me
{{base_url}}/video/{{video_id}}
```

### 3. 테스트 자동화 (Postman Tests)

**각 요청의 Tests 탭에서**:
```javascript
pm.test("Status code is 200", function () {
    pm.response.to.have.status(200);
});

pm.test("Response has access_token", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData.access_token).to.exist;
});
```

### 4. 시간 고려사항

**주의**:
- 비디오 생성은 실제로 1-5분 소요 (모의 환경에서는 즉시 완료)
- Rate Limiting: 분당 60 요청 제한
- Token 만료: Access Token 15분, Refresh Token 7일

---

## 문제 해결

### 서버 연결 불가

**증상**: `Connection refused` 또는 `Failed to connect`

**해결**:
1. 서버 실행 확인: `ps aux | grep uvicorn`
2. 포트 확인: `netstat -tuln | grep 8001`
3. 서버 재시작:
```bash
pkill -f "python -m uvicorn"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001
```

### 401 Unauthorized

**증상**: 모든 요청에 "Unauthorized" 응답

**해결**:
1. 로그인 수행: `/auth/login`
2. access_token 복사
3. 모든 요청에 Authorization 헤더 추가:
   ```
   Authorization: Bearer {access_token}
   ```

### 402 Insufficient Credits

**증상**: 비디오 생성 요청이 402 에러

**해결**:
1. 현재 크레딧 확인: `GET /credit`
2. 크레딧 부족 시 결제: `POST /payment/charge`
3. 결제 완료 후 재시도

### 422 Validation Error

**증상**: 요청이 거부되고 validation 에러 메시지

**확인 사항**:
- 이메일 형식 (example@example.com)
- 비밀번호 (최소 8자, 대문자 + 소문자 + 숫자 포함)
- 프롬프트가 비어있지 않음
- 금액이 0보다 큼
- UUID 형식 정확성

---

## 성공적 테스트 체크리스트

완성된 기능 모두 테스트 시 확인할 항목:

- [ ] **인증** (5개 엔드포인트)
  - [x] 회원가입 성공
  - [x] 로그인 성공
  - [x] 내 프로필 조회 성공
  - [x] 토큰 갱신 성공
  - [x] 로그아웃 성공

- [ ] **비디오 생성** (5개 엔드포인트)
  - [x] 비디오 생성 요청 성공
  - [x] 생성 상태 조회 성공
  - [x] 비디오 목록 조회 성공
  - [x] 비디오 상세 조회 성공
  - [x] 비디오 삭제 성공

- [ ] **크레딧 관리** (3개 엔드포인트)
  - [x] 크레딧 잔액 조회 성공
  - [x] 사용 내역 조회 성공
  - [x] 크레딧 추가 (Admin) 성공

- [ ] **결제** (4개 엔드포인트)
  - [x] 결제 요청 성공
  - [x] 결제 완료 성공
  - [x] 결제 내역 조회 성공
  - [x] 결제 환불 성공

- [ ] **전체 워크플로우**
  - [x] 회원가입 → 로그인 → 비디오 생성 완전 흐름
  - [x] 결제 → 크레딧 충전 → 비디오 생성 흐름
  - [x] 에러 처리 및 상태 코드 정확성

---

## 연락 및 추가 정보

**프로젝트 위치**: `/home/ubuntu/veo_server`

**API 문서**:
- Swagger UI: `http://localhost:8001/docs`
- ReDoc: `http://localhost:8001/redoc`

**로그 확인**:
```bash
# 서버 로그 실시간 확인
tail -f /tmp/veo_server.log

# 또는 서버 터미널에서 직접 확인
```

---

**문서 작성일**: 2025-12-22
**마지막 수정**: 2025-12-22
**작성자**: Claude Code Assistant
**버전**: 1.0
