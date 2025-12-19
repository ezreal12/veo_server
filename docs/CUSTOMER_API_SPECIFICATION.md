# VEO Server 고객용 API 명세서

**버전**: 1.0.0
**작성일**: 2025-12-19
**프로젝트**: VEO Server - AI Video Generation Platform
**기본 URL**: `http://localhost:8000/api/v1`

---

## 목차

1. [개요](#개요)
2. [인증 방식](#인증-방식)
3. [사용자 관점 테스트 순서](#사용자-관점-테스트-순서)
4. [API 엔드포인트](#api-엔드포인트)
   - [4.1 인증 (Authentication)](#41-인증-authentication)
   - [4.2 비디오 (Videos)](#42-비디오-videos)
   - [4.3 크레딧 (Credits)](#43-크레딧-credits)
   - [4.4 결제 (Payments)](#44-결제-payments)
5. [공통 에러 코드](#공통-에러-코드)
6. [테스트 케이스](#테스트-케이스)

---

## 개요

VEO Server는 AI 기반 비디오 생성 플랫폼으로, Google Veo 및 OpenAI Sora 모델을 사용하여 텍스트 프롬프트로부터 고품질 비디오를 생성합니다.

### 주요 기능
- **사용자 인증**: JWT 기반 회원가입, 로그인, 토큰 갱신
- **비디오 생성**: AI 모델을 사용한 비디오 생성 및 렌더링
- **크레딧 관리**: 크레딧 잔액 조회, 사용 내역 추적
- **결제 시스템**: 결제 생성, 확인, 환불, 구독 관리

### 기술 스택
- **백엔드**: FastAPI (Python 3.11+)
- **데이터베이스**: PostgreSQL (비동기 AsyncPG)
- **인증**: JWT (Access Token 15분, Refresh Token 7일)
- **결제**: Stripe 연동

---

## 인증 방식

### JWT 토큰 기반 인증

모든 인증이 필요한 엔드포인트는 HTTP Authorization 헤더에 JWT Access Token을 포함해야 합니다.

**헤더 형식**:
```http
Authorization: Bearer <access_token>
```

**토큰 수명**:
- **Access Token**: 15분
- **Refresh Token**: 7일

**토큰 갱신 프로세스**:
1. Access Token 만료 시 (401 Unauthorized)
2. `/auth/refresh` 엔드포인트에 Refresh Token 전송
3. 새로운 Access Token 발급

---

## 사용자 관점 테스트 순서

VEO Server API를 처음 사용하는 고객은 다음 순서로 테스트하는 것을 권장합니다.

### 1단계: 계정 생성 및 인증
```
1. POST /auth/register     → 회원가입
2. POST /auth/login        → 로그인 (Access Token + Refresh Token 획득)
3. GET  /auth/me           → 현재 사용자 정보 조회 (토큰 검증)
```

**필요 정보**:
- 이메일, 비밀번호(8자 이상), 사용자명(3자 이상)

**획득 결과**:
- `access_token`: 이후 모든 API 호출에 사용
- `refresh_token`: Access Token 갱신 시 사용
- `user_id`: 사용자 고유 식별자

---

### 2단계: 크레딧 확인 및 충전
```
4. GET  /credits/balance   → 크레딧 잔액 조회 (초기 0 크레딧)
5. POST /credits/add       → 크레딧 추가 (결제 후 실행)
6. GET  /credits/history   → 크레딧 거래 내역 조회
```

**의존성**:
- `Authorization: Bearer <access_token>` 필수

**비즈니스 로직**:
- 신규 사용자는 기본 0 크레딧으로 시작
- 비디오 생성 전 충분한 크레딧 필요 (예: 720p 1분 = 10 크레딧)

---

### 3단계: 결제 처리 (선택)
```
7. POST /payments/create          → 결제 생성
8. POST /payments/{id}/confirm    → 결제 확인 (Stripe)
9. GET  /payments/history         → 결제 내역 조회
10. POST /payments/subscription   → 구독 관리 (생성/취소/업그레이드)
```

**의존성**:
- `Authorization: Bearer <access_token>` 필수
- Stripe Payment Method ID 필요

---

### 4단계: 비디오 생성 및 관리
```
11. POST /videos/create                      → 비디오 생성 (draft 상태)
12. POST /videos/{id}/generate               → AI 비디오 생성 시작
13. GET  /videos/{id}/generation/status      → 생성 상태 조회
14. GET  /videos                             → 사용자 비디오 목록 조회
15. POST /videos/{id}/render                 → 비디오 렌더링 (mp4/webm/mov)
```

**의존성**:
- `Authorization: Bearer <access_token>` 필수
- 충분한 크레딧 잔액 (비디오 생성 시 자동 차감)

**비디오 생성 워크플로우**:
1. `/videos/create` → 비디오 레코드 생성 (status: "draft")
2. `/videos/{id}/generate` → AI 생성 시작 (크레딧 차감, status: "pending" → "processing")
3. `/videos/{id}/generation/status` → 상태 모니터링 (성공 시 "success", 실패 시 "failed")
4. `/videos/{id}/render` → 최종 비디오 렌더링 (output_url 생성)

---

### 5단계: 토큰 갱신 및 로그아웃
```
16. POST /auth/refresh    → Access Token 갱신
17. POST /auth/logout     → 로그아웃
```

**토큰 갱신 시점**:
- Access Token 만료 15분 전 또는 401 응답 수신 시

---

## API 엔드포인트

### 4.1 인증 (Authentication)

#### 4.1.1 회원가입

**엔드포인트**: `POST /auth/register`
**인증 필요**: 아니오

**요청 본문**:
```json
{
  "email": "user@example.com",
  "password": "securepassword123",
  "username": "johndoe"
}
```

**요청 필드**:
| 필드 | 타입 | 필수 | 설명 | 제약 조건 |
|------|------|------|------|----------|
| email | string | 예 | 사용자 이메일 | 유효한 이메일 형식, 고유값 |
| password | string | 예 | 비밀번호 | 8-72자 |
| username | string | 예 | 사용자명 | 3-50자 |

**성공 응답** (201 Created):
```json
{
  "data": {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "email": "user@example.com",
    "username": "johndoe",
    "is_active": true,
    "created_at": "2025-12-19T10:00:00Z",
    "updated_at": "2025-12-19T10:00:00Z"
  }
}
```

**에러 응답**:
- `409 Conflict`: 이메일 이미 존재
  ```json
  {
    "detail": "User already exists",
    "status_code": 409
  }
  ```
- `422 Validation Error`: 잘못된 입력 형식
  ```json
  {
    "detail": [
      {
        "loc": ["body", "password"],
        "msg": "ensure this value has at least 8 characters",
        "type": "value_error.any_str.min_length"
      }
    ]
  }
  ```

---

#### 4.1.2 로그인

**엔드포인트**: `POST /auth/login`
**인증 필요**: 아니오

**요청 본문**:
```json
{
  "email": "user@example.com",
  "password": "securepassword123"
}
```

**성공 응답** (200 OK):
```json
{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "user": {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "email": "user@example.com",
      "username": "johndoe"
    }
  }
}
```

**에러 응답**:
- `401 Unauthorized`: 잘못된 인증 정보
  ```json
  {
    "detail": "Invalid credentials",
    "status_code": 401
  }
  ```
- `400 Bad Request`: 필수 필드 누락
  ```json
  {
    "detail": "Email and password are required",
    "status_code": 400
  }
  ```

---

#### 4.1.3 현재 사용자 조회

**엔드포인트**: `GET /auth/me`
**인증 필요**: 예 (Bearer Token)

**요청 헤더**:
```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**성공 응답** (200 OK):
```json
{
  "data": {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "email": "user@example.com",
    "username": "johndoe",
    "is_active": true,
    "created_at": "2025-12-19T10:00:00Z",
    "updated_at": "2025-12-19T10:00:00Z"
  }
}
```

**에러 응답**:
- `401 Unauthorized`: 토큰 없음 또는 만료
  ```json
  {
    "detail": "Unauthorized - invalid or missing token",
    "status_code": 401
  }
  ```

---

#### 4.1.4 토큰 갱신

**엔드포인트**: `POST /auth/refresh`
**인증 필요**: 아니오 (Refresh Token 필요)

**요청 본문**:
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**성공 응답** (200 OK):
```json
{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer"
  }
}
```

**에러 응답**:
- `401 Unauthorized`: 유효하지 않은 Refresh Token
  ```json
  {
    "detail": "Invalid refresh token",
    "status_code": 401
  }
  ```

---

#### 4.1.5 로그아웃

**엔드포인트**: `POST /auth/logout`
**인증 필요**: 예 (Bearer Token)

**요청 헤더**:
```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**성공 응답** (204 No Content):
```
(빈 응답)
```

**참고**:
- 현재 구현은 클라이언트 측 토큰 무효화
- 프로덕션 환경에서는 Redis 블랙리스트 권장

---

### 4.2 비디오 (Videos)

#### 4.2.1 비디오 생성

**엔드포인트**: `POST /videos/create`
**인증 필요**: 예 (Bearer Token)

**요청 본문**:
```json
{
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "title": "Summer Vacation Highlights",
  "prompt": "A serene beach sunset with waves crashing",
  "duration": 30,
  "resolution": "1080p",
  "model": "google_veo",
  "template_id": null
}
```

**요청 필드**:
| 필드 | 타입 | 필수 | 설명 | 제약 조건 |
|------|------|------|------|----------|
| user_id | UUID | 예 | 사용자 ID | 유효한 UUID |
| title | string | 예 | 비디오 제목 | 최대 200자 |
| prompt | string | 예 | AI 생성 프롬프트 | 최대 2000자 |
| duration | integer | 예 | 비디오 길이 (초) | 1-300 |
| resolution | string | 예 | 해상도 | "720p", "1080p", "2K", "4K" |
| model | string | 예 | AI 모델 | "google_veo", "openai_sora" |
| template_id | UUID | 아니오 | 템플릿 ID | 유효한 UUID 또는 null |

**성공 응답** (201 Created):
```json
{
  "data": {
    "id": "456e7890-e89b-12d3-a456-426614174001",
    "user_id": "123e4567-e89b-12d3-a456-426614174000",
    "template_id": null,
    "title": "Summer Vacation Highlights",
    "prompt": "A serene beach sunset with waves crashing",
    "duration": 30,
    "resolution": "1080p",
    "model": "google_veo",
    "status": "draft",
    "video_metadata": null,
    "created_at": "2025-12-19T11:00:00Z",
    "updated_at": "2025-12-19T11:00:00Z"
  }
}
```

**에러 응답**:
- `404 Not Found`: 사용자 없음
- `422 Validation Error`: 잘못된 입력 값

---

#### 4.2.2 비디오 생성 시작

**엔드포인트**: `POST /videos/{video_id}/generate`
**인증 필요**: 예 (Bearer Token)

**경로 매개변수**:
- `video_id` (UUID): 생성할 비디오의 ID

**요청 본문**: 없음

**성공 응답** (201 Created):
```json
{
  "data": {
    "id": "789e1234-e89b-12d3-a456-426614174002",
    "video_id": "456e7890-e89b-12d3-a456-426614174001",
    "status": "pending",
    "generation_metadata": {
      "model": "google_veo",
      "estimated_time": "120s"
    },
    "started_at": "2025-12-19T11:05:00Z",
    "completed_at": null,
    "created_at": "2025-12-19T11:05:00Z",
    "updated_at": "2025-12-19T11:05:00Z"
  }
}
```

**비즈니스 로직**:
- 생성 시작 시 사용자 크레딧 자동 차감
- 이미 생성 중인 경우 기존 레코드 반환

**에러 응답**:
- `404 Not Found`: 비디오 없음
- `409 Conflict`: 크레딧 부족
  ```json
  {
    "detail": "Insufficient credits",
    "status_code": 409
  }
  ```

---

#### 4.2.3 비디오 생성 상태 조회

**엔드포인트**: `GET /videos/{video_id}/generation/status`
**인증 필요**: 예 (Bearer Token)

**경로 매개변수**:
- `video_id` (UUID): 비디오 ID

**성공 응답** (200 OK):
```json
{
  "data": {
    "id": "789e1234-e89b-12d3-a456-426614174002",
    "video_id": "456e7890-e89b-12d3-a456-426614174001",
    "status": "processing",
    "generation_metadata": {
      "model": "google_veo",
      "progress": 45,
      "current_step": "rendering_frames"
    },
    "started_at": "2025-12-19T11:05:00Z",
    "completed_at": null,
    "created_at": "2025-12-19T11:05:00Z",
    "updated_at": "2025-12-19T11:07:00Z"
  }
}
```

**상태 값**:
- `pending`: 대기 중
- `processing`: 생성 중
- `success`: 생성 완료
- `failed`: 생성 실패

**에러 응답**:
- `404 Not Found`: 생성 태스크 없음

---

#### 4.2.4 사용자 비디오 목록 조회

**엔드포인트**: `GET /videos`
**인증 필요**: 예 (Bearer Token)

**쿼리 매개변수**:
- `skip` (integer, 기본값: 0): 건너뛸 레코드 수
- `limit` (integer, 기본값: 100, 최대: 100): 반환할 최대 레코드 수

**요청 예시**:
```http
GET /videos?skip=0&limit=10
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**성공 응답** (200 OK):
```json
{
  "data": [
    {
      "id": "456e7890-e89b-12d3-a456-426614174001",
      "user_id": "123e4567-e89b-12d3-a456-426614174000",
      "title": "Summer Vacation Highlights",
      "prompt": "A serene beach sunset with waves crashing",
      "status": "completed",
      "resolution": "1080p",
      "model": "google_veo",
      "created_at": "2025-12-19T11:00:00Z"
    },
    {
      "id": "456e7890-e89b-12d3-a456-426614174003",
      "user_id": "123e4567-e89b-12d3-a456-426614174000",
      "title": "City Nightlife",
      "prompt": "Bustling city streets at night with neon lights",
      "status": "processing",
      "resolution": "720p",
      "model": "openai_sora",
      "created_at": "2025-12-19T12:00:00Z"
    }
  ]
}
```

---

#### 4.2.5 비디오 삭제

**엔드포인트**: `DELETE /videos/{video_id}`
**인증 필요**: 예 (Bearer Token)

**경로 매개변수**:
- `video_id` (UUID): 삭제할 비디오 ID

**성공 응답** (204 No Content):
```
(빈 응답)
```

**주의 사항**:
- 비디오 삭제는 되돌릴 수 없음
- 관련된 생성 및 렌더링 레코드도 함께 삭제됨

**에러 응답**:
- `404 Not Found`: 비디오 없음

---

#### 4.2.6 비디오 렌더링

**엔드포인트**: `POST /videos/{video_id}/render`
**인증 필요**: 예 (Bearer Token)

**경로 매개변수**:
- `video_id` (UUID): 렌더링할 비디오 ID

**요청 본문**:
```json
{
  "format": "mp4",
  "status": "pending",
  "progress": 0.0,
  "output_url": null
}
```

**요청 필드**:
| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| format | string | 예 | 출력 형식 ("mp4", "webm", "mov") |
| status | string | 예 | 렌더링 상태 ("pending", "processing", "completed", "failed") |
| progress | float | 아니오 | 진행률 (0.0 - 100.0) |
| output_url | string | 아니오 | 렌더링된 비디오 URL |

**성공 응답** (201 Created):
```json
{
  "data": {
    "id": "abc12345-e89b-12d3-a456-426614174004",
    "video_id": "456e7890-e89b-12d3-a456-426614174001",
    "format": "mp4",
    "status": "pending",
    "progress": 0,
    "output_url": null,
    "created_at": "2025-12-19T11:30:00Z",
    "updated_at": "2025-12-19T11:30:00Z"
  }
}
```

**에러 응답**:
- `404 Not Found`: 비디오 없음
- `400 Bad Request`: 필수 필드 누락

---

### 4.3 크레딧 (Credits)

#### 4.3.1 크레딧 잔액 조회

**엔드포인트**: `GET /credits/balance`
**인증 필요**: 예 (Bearer Token)

**성공 응답** (200 OK):
```json
{
  "data": {
    "id": "def45678-e89b-12d3-a456-426614174005",
    "user_id": "123e4567-e89b-12d3-a456-426614174000",
    "total_purchased": 1000,
    "total_spent": 250,
    "total_refunded": 50,
    "current_balance": 800,
    "reserved_credits": 100,
    "created_at": "2025-12-19T10:00:00Z",
    "updated_at": "2025-12-19T11:45:00Z"
  }
}
```

**응답 필드 설명**:
- `total_purchased`: 총 구매한 크레딧
- `total_spent`: 총 사용한 크레딧
- `total_refunded`: 총 환불된 크레딧
- `current_balance`: 현재 사용 가능한 크레딧 (구매 - 사용 + 환불)
- `reserved_credits`: 생성 중인 비디오에 예약된 크레딧

**에러 응답**:
- `404 Not Found`: 크레딧 계정 없음

---

#### 4.3.2 크레딧 추가

**엔드포인트**: `POST /credits/add`
**인증 필요**: 예 (Bearer Token)

**요청 본문**:
```json
{
  "amount": 500.0,
  "reference_id": "pay_1234567890abcdef"
}
```

**요청 필드**:
| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| amount | float | 예 | 추가할 크레딧 양 (양수) |
| reference_id | string | 예 | 참조 ID (결제 ID 등) |

**성공 응답** (201 Created):
```json
{
  "data": {
    "id": "ghi78901-e89b-12d3-a456-426614174006",
    "user_id": "123e4567-e89b-12d3-a456-426614174000",
    "transaction_type": "PURCHASE",
    "amount": 500,
    "reason": null,
    "reference_id": "pay_1234567890abcdef",
    "created_at": "2025-12-19T12:00:00Z",
    "updated_at": "2025-12-19T12:00:00Z"
  }
}
```

**에러 응답**:
- `422 Validation Error`: 음수 또는 0 금액
  ```json
  {
    "detail": "Amount must be positive",
    "status_code": 422
  }
  ```
- `422 Validation Error`: reference_id 누락
  ```json
  {
    "detail": "Reference ID is required",
    "status_code": 422
  }
  ```

---

#### 4.3.3 크레딧 사용

**엔드포인트**: `POST /credits/use`
**인증 필요**: 예 (Bearer Token)

**요청 본문**:
```json
{
  "amount": 100.0,
  "reference_id": "video_456e7890-e89b-12d3-a456-426614174001"
}
```

**성공 응답** (200 OK):
```json
{
  "data": {
    "id": "jkl23456-e89b-12d3-a456-426614174007",
    "user_id": "123e4567-e89b-12d3-a456-426614174000",
    "transaction_type": "USAGE",
    "amount": 100,
    "reason": null,
    "reference_id": "video_456e7890-e89b-12d3-a456-426614174001",
    "created_at": "2025-12-19T12:05:00Z",
    "updated_at": "2025-12-19T12:05:00Z"
  }
}
```

**에러 응답**:
- `409 Conflict`: 크레딧 부족
  ```json
  {
    "detail": "Insufficient credit balance",
    "status_code": 409
  }
  ```

---

#### 4.3.4 크레딧 거래 내역 조회

**엔드포인트**: `GET /credits/history`
**인증 필요**: 예 (Bearer Token)

**쿼리 매개변수**:
- `limit` (integer, 기본값: 10, 최소: 1, 최대: 100): 반환할 최대 거래 수

**요청 예시**:
```http
GET /credits/history?limit=20
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**성공 응답** (200 OK):
```json
{
  "data": [
    {
      "id": "jkl23456-e89b-12d3-a456-426614174007",
      "user_id": "123e4567-e89b-12d3-a456-426614174000",
      "transaction_type": "USAGE",
      "amount": 100,
      "reason": null,
      "reference_id": "video_456e7890-e89b-12d3-a456-426614174001",
      "created_at": "2025-12-19T12:05:00Z"
    },
    {
      "id": "ghi78901-e89b-12d3-a456-426614174006",
      "user_id": "123e4567-e89b-12d3-a456-426614174000",
      "transaction_type": "PURCHASE",
      "amount": 500,
      "reason": null,
      "reference_id": "pay_1234567890abcdef",
      "created_at": "2025-12-19T12:00:00Z"
    }
  ]
}
```

**거래 타입**:
- `PURCHASE`: 크레딧 구매
- `USAGE`: 크레딧 사용
- `REFUND`: 크레딧 환불

---

### 4.4 결제 (Payments)

#### 4.4.1 결제 생성

**엔드포인트**: `POST /payments/create`
**인증 필요**: 예 (Bearer Token)

**요청 본문**:
```json
{
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "payment_method_id": "pm_1234567890abcdef",
  "amount": 49.99,
  "currency": "USD"
}
```

**요청 필드**:
| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| user_id | UUID | 예 | 사용자 ID |
| payment_method_id | UUID | 예 | 결제 수단 ID |
| amount | Decimal | 예 | 결제 금액 (양수, 소수점 2자리) |
| currency | string | 예 | 통화 코드 ("USD", "EUR", "KRW") |

**성공 응답** (201 Created):
```json
{
  "data": {
    "id": "mno34567-e89b-12d3-a456-426614174008",
    "user_id": "123e4567-e89b-12d3-a456-426614174000",
    "payment_method_id": "pm_1234567890abcdef",
    "amount": 49.99,
    "currency": "USD",
    "status": "PENDING",
    "stripe_payment_intent_id": null,
    "created_at": "2025-12-19T12:30:00Z",
    "updated_at": "2025-12-19T12:30:00Z"
  }
}
```

**에러 응답**:
- `404 Not Found`: 사용자 또는 결제 수단 없음

---

#### 4.4.2 결제 확인

**엔드포인트**: `POST /payments/{payment_id}/confirm`
**인증 필요**: 예 (Bearer Token)

**경로 매개변수**:
- `payment_id` (UUID): 결제 ID

**요청 본문**:
```json
{
  "stripe_payment_intent_id": "pi_1234567890abcdef"
}
```

**성공 응답** (200 OK):
```json
{
  "data": {
    "id": "mno34567-e89b-12d3-a456-426614174008",
    "user_id": "123e4567-e89b-12d3-a456-426614174000",
    "amount": 49.99,
    "currency": "USD",
    "status": "COMPLETED",
    "stripe_payment_intent_id": "pi_1234567890abcdef",
    "created_at": "2025-12-19T12:30:00Z",
    "updated_at": "2025-12-19T12:31:00Z"
  }
}
```

**비즈니스 로직**:
- 결제 확인 시 자동으로 크레딧 추가 (amount * 크레딧 환율)
- 이미 완료된 결제는 확인 불가

**에러 응답**:
- `404 Not Found`: 결제 없음
- `502 Bad Gateway`: 이미 완료되었거나 실패한 결제
  ```json
  {
    "detail": "Payment already completed or failed",
    "status_code": 502
  }
  ```

---

#### 4.4.3 결제 환불

**엔드포인트**: `POST /payments/{payment_id}/refund`
**인증 필요**: 예 (Bearer Token)

**경로 매개변수**:
- `payment_id` (UUID): 환불할 결제 ID

**요청 본문**: 없음

**성공 응답** (200 OK):
```json
{
  "data": {
    "id": "mno34567-e89b-12d3-a456-426614174008",
    "user_id": "123e4567-e89b-12d3-a456-426614174000",
    "amount": 49.99,
    "currency": "USD",
    "status": "REFUNDED",
    "stripe_payment_intent_id": "pi_1234567890abcdef",
    "created_at": "2025-12-19T12:30:00Z",
    "updated_at": "2025-12-19T13:00:00Z"
  }
}
```

**비즈니스 로직**:
- 환불 시 크레딧도 함께 차감 (REFUND 거래 생성)

**에러 응답**:
- `400 Bad Request`: 완료되지 않은 결제 환불 시도
  ```json
  {
    "detail": "Payment is not in completed status",
    "status_code": 400
  }
  ```

---

#### 4.4.4 결제 내역 조회

**엔드포인트**: `GET /payments/history`
**인증 필요**: 예 (Bearer Token)

**쿼리 매개변수**:
- `limit` (integer, 기본값: 10, 최소: 1, 최대: 100): 반환할 최대 결제 수

**요청 예시**:
```http
GET /payments/history?limit=20
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**성공 응답** (200 OK):
```json
{
  "data": [
    {
      "id": "mno34567-e89b-12d3-a456-426614174008",
      "user_id": "123e4567-e89b-12d3-a456-426614174000",
      "amount": 49.99,
      "currency": "USD",
      "status": "COMPLETED",
      "created_at": "2025-12-19T12:30:00Z"
    },
    {
      "id": "pqr45678-e89b-12d3-a456-426614174009",
      "user_id": "123e4567-e89b-12d3-a456-426614174000",
      "amount": 99.99,
      "currency": "USD",
      "status": "REFUNDED",
      "created_at": "2025-12-18T10:00:00Z"
    }
  ]
}
```

**결제 상태**:
- `PENDING`: 대기 중
- `COMPLETED`: 완료
- `FAILED`: 실패
- `REFUNDED`: 환불됨

---

#### 4.4.5 구독 관리

**엔드포인트**: `POST /payments/subscription`
**인증 필요**: 예 (Bearer Token)

**요청 본문**:
```json
{
  "action": "create",
  "plan_type": "PRO"
}
```

**요청 필드**:
| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| action | string | 예 | 동작 ("create", "cancel", "upgrade", "downgrade") |
| plan_type | string | 조건부 | 플랜 타입 ("FREE", "PRO", "ENTERPRISE") - create/upgrade/downgrade 시 필수 |

**성공 응답** (201 Created - create / 200 OK - 기타):
```json
{
  "data": {
    "id": "stu56789-e89b-12d3-a456-426614174010",
    "user_id": "123e4567-e89b-12d3-a456-426614174000",
    "plan_type": "PRO",
    "status": "ACTIVE",
    "current_period_end": "2026-01-19T12:00:00Z",
    "created_at": "2025-12-19T12:00:00Z",
    "updated_at": "2025-12-19T12:00:00Z"
  }
}
```

**구독 상태**:
- `ACTIVE`: 활성
- `CANCELLED`: 취소됨
- `EXPIRED`: 만료됨
- `TRIAL`: 체험 중

**에러 응답**:
- `400 Bad Request`: 잘못된 action 또는 필수 필드 누락
  ```json
  {
    "detail": "plan_type is required for create action",
    "status_code": 400
  }
  ```

---

## 공통 에러 코드

모든 엔드포인트에서 발생 가능한 공통 에러 코드입니다.

| HTTP 코드 | 설명 | 원인 |
|-----------|------|------|
| 400 Bad Request | 잘못된 요청 | 필수 필드 누락, 잘못된 형식 |
| 401 Unauthorized | 인증 실패 | 토큰 없음, 만료된 토큰, 잘못된 토큰 |
| 403 Forbidden | 권한 없음 | 관리자 전용 엔드포인트 접근 시도 |
| 404 Not Found | 리소스 없음 | 존재하지 않는 ID 조회 |
| 409 Conflict | 충돌 | 이메일 중복, 크레딧 부족 |
| 422 Validation Error | 검증 실패 | Pydantic 스키마 검증 실패 |
| 500 Internal Server Error | 서버 오류 | 예상치 못한 서버 에러 |
| 502 Bad Gateway | 외부 서비스 오류 | Stripe 결제 처리 오류 |

**공통 에러 응답 형식**:
```json
{
  "detail": "Error message describing what went wrong",
  "status_code": 400
}
```

**Validation Error 상세 형식** (422):
```json
{
  "detail": [
    {
      "loc": ["body", "field_name"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

---

## 테스트 케이스

### 인증 테스트

#### TC-AUTH-001: 회원가입 성공
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "securepass123",
    "username": "testuser"
  }'
```
**예상 결과**: 201 Created, 사용자 ID 반환

#### TC-AUTH-002: 중복 이메일 회원가입
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "securepass123",
    "username": "testuser2"
  }'
```
**예상 결과**: 409 Conflict, "User already exists"

#### TC-AUTH-003: 로그인 성공
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "securepass123"
  }'
```
**예상 결과**: 200 OK, access_token + refresh_token 반환

#### TC-AUTH-004: 잘못된 비밀번호 로그인
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "wrongpassword"
  }'
```
**예상 결과**: 401 Unauthorized, "Invalid credentials"

#### TC-AUTH-005: 현재 사용자 조회
```bash
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <access_token>"
```
**예상 결과**: 200 OK, 사용자 정보 반환

#### TC-AUTH-006: 토큰 갱신
```bash
curl -X POST http://localhost:8000/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "<refresh_token>"
  }'
```
**예상 결과**: 200 OK, 새로운 access_token 반환

---

### 크레딧 테스트

#### TC-CREDIT-001: 크레딧 잔액 조회
```bash
curl -X GET http://localhost:8000/api/v1/credits/balance \
  -H "Authorization: Bearer <access_token>"
```
**예상 결과**: 200 OK, 크레딧 잔액 정보 (신규 사용자: 0 크레딧)

#### TC-CREDIT-002: 크레딧 추가
```bash
curl -X POST http://localhost:8000/api/v1/credits/add \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 1000,
    "reference_id": "test_payment_001"
  }'
```
**예상 결과**: 201 Created, PURCHASE 거래 생성

#### TC-CREDIT-003: 크레딧 사용
```bash
curl -X POST http://localhost:8000/api/v1/credits/use \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 100,
    "reference_id": "video_test_001"
  }'
```
**예상 결과**: 200 OK, USAGE 거래 생성

#### TC-CREDIT-004: 크레딧 부족 시 사용 시도
```bash
curl -X POST http://localhost:8000/api/v1/credits/use \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 10000,
    "reference_id": "video_test_002"
  }'
```
**예상 결과**: 409 Conflict, "Insufficient credit balance"

#### TC-CREDIT-005: 거래 내역 조회
```bash
curl -X GET http://localhost:8000/api/v1/credits/history?limit=20 \
  -H "Authorization: Bearer <access_token>"
```
**예상 결과**: 200 OK, 최신 거래 내역 20개 반환

---

### 비디오 테스트

#### TC-VIDEO-001: 비디오 생성
```bash
curl -X POST http://localhost:8000/api/v1/videos/create \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "<user_id>",
    "title": "Test Video",
    "prompt": "A beautiful sunset over the ocean",
    "duration": 30,
    "resolution": "1080p",
    "model": "google_veo"
  }'
```
**예상 결과**: 201 Created, 비디오 ID 및 status "draft" 반환

#### TC-VIDEO-002: 비디오 생성 시작
```bash
curl -X POST http://localhost:8000/api/v1/videos/<video_id>/generate \
  -H "Authorization: Bearer <access_token>"
```
**예상 결과**: 201 Created, 생성 태스크 ID 및 status "pending" 반환

#### TC-VIDEO-003: 생성 상태 조회
```bash
curl -X GET http://localhost:8000/api/v1/videos/<video_id>/generation/status \
  -H "Authorization: Bearer <access_token>"
```
**예상 결과**: 200 OK, 현재 생성 상태 ("pending", "processing", "success", "failed")

#### TC-VIDEO-004: 비디오 목록 조회
```bash
curl -X GET http://localhost:8000/api/v1/videos?skip=0&limit=10 \
  -H "Authorization: Bearer <access_token>"
```
**예상 결과**: 200 OK, 사용자의 비디오 목록 (최대 10개)

#### TC-VIDEO-005: 비디오 렌더링
```bash
curl -X POST http://localhost:8000/api/v1/videos/<video_id>/render \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "format": "mp4",
    "status": "pending"
  }'
```
**예상 결과**: 201 Created, 렌더링 태스크 생성

#### TC-VIDEO-006: 비디오 삭제
```bash
curl -X DELETE http://localhost:8000/api/v1/videos/<video_id> \
  -H "Authorization: Bearer <access_token>"
```
**예상 결과**: 204 No Content

---

### 결제 테스트

#### TC-PAYMENT-001: 결제 생성
```bash
curl -X POST http://localhost:8000/api/v1/payments/create \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "<user_id>",
    "payment_method_id": "<payment_method_id>",
    "amount": 49.99,
    "currency": "USD"
  }'
```
**예상 결과**: 201 Created, 결제 ID 및 status "PENDING" 반환

#### TC-PAYMENT-002: 결제 확인
```bash
curl -X POST http://localhost:8000/api/v1/payments/<payment_id>/confirm \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "stripe_payment_intent_id": "pi_1234567890abcdef"
  }'
```
**예상 결과**: 200 OK, status "COMPLETED" 반환

#### TC-PAYMENT-003: 결제 환불
```bash
curl -X POST http://localhost:8000/api/v1/payments/<payment_id>/refund \
  -H "Authorization: Bearer <access_token>"
```
**예상 결과**: 200 OK, status "REFUNDED" 반환

#### TC-PAYMENT-004: 결제 내역 조회
```bash
curl -X GET http://localhost:8000/api/v1/payments/history?limit=10 \
  -H "Authorization: Bearer <access_token>"
```
**예상 결과**: 200 OK, 최신 결제 내역 10개 반환

#### TC-PAYMENT-005: 구독 생성
```bash
curl -X POST http://localhost:8000/api/v1/payments/subscription \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "create",
    "plan_type": "PRO"
  }'
```
**예상 결과**: 201 Created, 구독 정보 및 status "ACTIVE" 반환

#### TC-PAYMENT-006: 구독 취소
```bash
curl -X POST http://localhost:8000/api/v1/payments/subscription \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "cancel"
  }'
```
**예상 결과**: 200 OK, status "CANCELLED" 반환

---

## 부록

### A. 크레딧 요금표 (예시)

| 해상도 | 초당 크레딧 | 1분 비디오 비용 |
|--------|------------|----------------|
| 720p   | 0.5        | 30 크레딧       |
| 1080p  | 1.0        | 60 크레딧       |
| 2K     | 2.0        | 120 크레딧      |
| 4K     | 4.0        | 240 크레딧      |

### B. 구독 플랜 (예시)

| 플랜 | 월 요금 | 포함 크레딧 | 추가 혜택 |
|------|---------|------------|---------|
| FREE | $0      | 100        | 기본 해상도만 |
| PRO  | $29.99  | 1000       | 모든 해상도, 우선 처리 |
| ENTERPRISE | $99.99 | 5000   | 무제한 해상도, 전용 지원 |

### C. 개발 환경 설정

**로컬 개발 서버 실행**:
```bash
# 환경 변수 설정
export DATABASE_URL="postgresql+asyncpg://user:password@localhost:5432/veo_db"
export SECRET_KEY="your-secret-key-here"
export STRIPE_API_KEY="sk_test_..."

# 서버 실행
uvicorn app.main:app --reload --port 8000
```

**데이터베이스 마이그레이션**:
```bash
alembic upgrade head
```

### D. API 버전 관리

현재 API 버전: **v1**

향후 버전 업그레이드 시 기존 v1 엔드포인트는 최소 6개월간 유지됩니다.

---

**문서 버전**: 1.0.0
**최종 업데이트**: 2025-12-19
**문의**: support@veo-server.com
**개발자 포럼**: https://forum.veo-server.com
