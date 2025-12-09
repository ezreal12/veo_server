# Video Generation API Server - Complete API Specification

## 문서 정보
- **작성일**: 2025-11-26
- **버전**: 1.0
- **설계 철학**: 단순하고 명확한 RESTful API 구조
- **보안**: 모든 인증 엔드포인트 외 JWT 기반 인증 필수
- **기술 스택**: FastAPI, PostgreSQL, JWT

---

## 목차
1. [API 개요](#api-개요)
2. [인증 메커니즘](#인증-메커니즘)
3. [공통 응답 형식](#공통-응답-형식)
4. [에러 코드 체계](#에러-코드-체계)
5. [Rate Limiting](#rate-limiting)
6. [보안 정책](#보안-정책)
7. [API 엔드포인트 명세](#api-엔드포인트-명세)
   - [인증 API](#1-인증-api)
   - [비디오 생성 API](#2-비디오-생성-api)
   - [크레딧 API](#3-크레딧-api)
   - [결제 API](#4-결제-api)
   - [관리자 API](#5-관리자-api)
8. [OpenAPI 3.0 스키마](#openapi-30-스키마)

---

## API 개요

### 기본 URL
```
Production: https://api.veoserver.com/v1
Development: http://localhost:8000/v1
```

### API 버전 관리 전략
- **URL Path 버전**: `/v1/`, `/v2/` 형식
- **현재 버전**: v1 (초기 설계)
- **버전 업그레이드 정책**:
  - 선택적 필드 추가는 버전 유지
  - 필수 필드 추가/삭제, 응답 구조 변경 시 v2 생성
  - 구버전은 최소 6개월 유지 후 Deprecated

### 지원 Content-Type
```
application/json (기본)
multipart/form-data (파일 업로드 시)
```

---

## 인증 메커니즘

### JWT 토큰 기반 인증
- **알고리즘**: HS256 (HMAC with SHA-256)
- **Access Token**: 1시간 유효
- **Refresh Token**: 7일 유효

### 인증 헤더 형식
```http
Authorization: Bearer <access_token>
```

### 토큰 페이로드 구조
```json
{
  "user_id": "uuid-string",
  "email": "user@example.com",
  "role": "user|admin",
  "exp": 1700000000,
  "iat": 1699996400
}
```

### 권한 레벨
- **user**: 일반 사용자 (비디오 생성, 크레딧 조회, 결제)
- **admin**: 관리자 (모든 관리 기능 + 사용자 기능)

---

## 공통 응답 형식

### 성공 응답 (2xx)
```json
{
  "status": "success",
  "data": {
    // 엔드포인트별 응답 데이터
  },
  "meta": {
    "timestamp": "2025-11-26T12:00:00Z",
    "request_id": "req_xyz123"
  }
}
```

### 에러 응답 (4xx, 5xx)
```json
{
  "status": "error",
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error message",
    "details": {
      // 추가 에러 상세 정보 (선택적)
    }
  },
  "meta": {
    "timestamp": "2025-11-26T12:00:00Z",
    "request_id": "req_xyz123"
  }
}
```

### 페이지네이션 응답
```json
{
  "status": "success",
  "data": {
    "items": [...],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total_items": 150,
      "total_pages": 8
    }
  }
}
```

---

## 에러 코드 체계

### 인증/인가 에러 (4xx)
| 코드 | HTTP 상태 | 설명 |
|------|----------|------|
| `INVALID_CREDENTIALS` | 401 | 잘못된 이메일/비밀번호 |
| `TOKEN_EXPIRED` | 401 | 토큰 만료 |
| `TOKEN_INVALID` | 401 | 유효하지 않은 토큰 |
| `UNAUTHORIZED` | 401 | 인증 필요 |
| `FORBIDDEN` | 403 | 권한 없음 (admin 전용 등) |
| `USER_ALREADY_EXISTS` | 409 | 이미 존재하는 이메일 |

### 리소스 에러 (4xx)
| 코드 | HTTP 상태 | 설명 |
|------|----------|------|
| `NOT_FOUND` | 404 | 리소스 없음 |
| `VALIDATION_ERROR` | 422 | 요청 데이터 검증 실패 |
| `INSUFFICIENT_CREDITS` | 402 | 크레딧 부족 |
| `INVALID_MODEL` | 400 | 지원하지 않는 모델 |
| `PAYMENT_FAILED` | 402 | 결제 실패 |

### Rate Limiting 에러
| 코드 | HTTP 상태 | 설명 |
|------|----------|------|
| `RATE_LIMIT_EXCEEDED` | 429 | 요청 한도 초과 |

### 서버 에러 (5xx)
| 코드 | HTTP 상태 | 설명 |
|------|----------|------|
| `INTERNAL_ERROR` | 500 | 서버 내부 오류 |
| `SERVICE_UNAVAILABLE` | 503 | 외부 API 일시 불가 |
| `VIDEO_GENERATION_FAILED` | 500 | 비디오 생성 실패 |

---

## Rate Limiting

### 정책
| 엔드포인트 그룹 | 제한 | 기간 |
|---------------|------|------|
| 인증 API | 10 요청 | 1분 |
| 비디오 생성 | 5 요청 | 1분 |
| 조회 API | 100 요청 | 1분 |
| Admin API | 50 요청 | 1분 |

### Rate Limit 헤더
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1700000060
```

### Rate Limit 초과 응답
```json
{
  "status": "error",
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Rate limit exceeded. Try again in 30 seconds.",
    "details": {
      "retry_after": 30
    }
  }
}
```

---

## 보안 정책

### CORS 설정
```
Allowed Origins: 
  - https://app.veoserver.com (프로덕션)
  - http://localhost:3000 (개발)
Allowed Methods: GET, POST, PATCH, DELETE, OPTIONS
Allowed Headers: Authorization, Content-Type
```

### CSRF 보호
- **전략**: JWT 토큰 기반 인증 (stateless) → CSRF 공격 면역
- **추가 보호**: `SameSite=Strict` 쿠키 속성 (Refresh Token 저장 시)

### 보안 헤더
```http
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Strict-Transport-Security: max-age=31536000; includeSubDomains
```

### 비밀번호 정책
- 최소 8자, 대소문자/숫자/특수문자 포함
- bcrypt 해싱 (cost factor 12)

---

## API 엔드포인트 명세

## 1. 인증 API

### 1.1 회원가입
```http
POST /v1/auth/signup
```

**요청 바디**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!",
  "name": "홍길동"
}
```

**응답 (201 Created)**
```json
{
  "status": "success",
  "data": {
    "user": {
      "id": "user_abc123",
      "email": "user@example.com",
      "name": "홍길동",
      "role": "user",
      "created_at": "2025-11-26T12:00:00Z"
    },
    "tokens": {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "Bearer",
      "expires_in": 3600
    }
  }
}
```

**에러 케이스**
```json
// 409 Conflict
{
  "status": "error",
  "error": {
    "code": "USER_ALREADY_EXISTS",
    "message": "User with this email already exists"
  }
}

// 422 Validation Error
{
  "status": "error",
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Password must be at least 8 characters",
    "details": {
      "field": "password",
      "constraint": "min_length"
    }
  }
}
```

---

### 1.2 로그인
```http
POST /v1/auth/login
```

**요청 바디**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!"
}
```

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "user": {
      "id": "user_abc123",
      "email": "user@example.com",
      "name": "홍길동",
      "role": "user"
    },
    "tokens": {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "Bearer",
      "expires_in": 3600
    }
  }
}
```

**에러 케이스**
```json
// 401 Unauthorized
{
  "status": "error",
  "error": {
    "code": "INVALID_CREDENTIALS",
    "message": "Invalid email or password"
  }
}
```

---

### 1.3 로그아웃
```http
POST /v1/auth/logout
Authorization: Bearer <access_token>
```

**요청 바디**
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "message": "Logged out successfully"
  }
}
```

---

### 1.4 토큰 갱신
```http
POST /v1/auth/refresh
```

**요청 바디**
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "tokens": {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "Bearer",
      "expires_in": 3600
    }
  }
}
```

**에러 케이스**
```json
// 401 Unauthorized
{
  "status": "error",
  "error": {
    "code": "TOKEN_INVALID",
    "message": "Invalid or expired refresh token"
  }
}
```

---

## 2. 비디오 생성 API

### 2.1 비디오 생성 요청
```http
POST /v1/videos/generate
Authorization: Bearer <access_token>
Content-Type: application/json
```

**요청 바디**
```json
{
  "prompt": "A serene sunset over the ocean with gentle waves",
  "model": "google-veo-2",
  "duration": 5,
  "resolution": "1080p",
  "aspect_ratio": "16:9",
  "options": {
    "fps": 30,
    "quality": "high"
  }
}
```

**필드 설명**
| 필드 | 타입 | 필수 | 기본값 | 설명 |
|------|------|------|-------|------|
| prompt | string | O | - | 비디오 생성 프롬프트 (최대 500자) |
| model | string | O | - | `google-veo-2`, `openai-sora-1` 등 |
| duration | integer | X | 5 | 비디오 길이 (초, 3-10) |
| resolution | string | X | 1080p | `720p`, `1080p`, `4k` |
| aspect_ratio | string | X | 16:9 | `16:9`, `9:16`, `1:1` |
| options.fps | integer | X | 30 | 프레임률 (24, 30, 60) |
| options.quality | string | X | high | `low`, `medium`, `high` |

**응답 (202 Accepted)**
```json
{
  "status": "success",
  "data": {
    "job_id": "job_xyz789",
    "status": "pending",
    "estimated_time": 120,
    "cost": {
      "credits": 100,
      "model": "google-veo-2"
    },
    "created_at": "2025-11-26T12:00:00Z"
  }
}
```

**에러 케이스**
```json
// 402 Payment Required
{
  "status": "error",
  "error": {
    "code": "INSUFFICIENT_CREDITS",
    "message": "Not enough credits. Required: 100, Available: 50",
    "details": {
      "required": 100,
      "available": 50,
      "shortfall": 50
    }
  }
}

// 400 Bad Request
{
  "status": "error",
  "error": {
    "code": "INVALID_MODEL",
    "message": "Model 'invalid-model' is not supported",
    "details": {
      "supported_models": ["google-veo-2", "openai-sora-1"]
    }
  }
}

// 422 Validation Error
{
  "status": "error",
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Prompt exceeds maximum length of 500 characters",
    "details": {
      "field": "prompt",
      "constraint": "max_length",
      "value": 500
    }
  }
}
```

---

### 2.2 작업 상태 조회
```http
GET /v1/videos/{job_id}
Authorization: Bearer <access_token>
```

**응답 (200 OK) - 진행 중**
```json
{
  "status": "success",
  "data": {
    "job_id": "job_xyz789",
    "status": "processing",
    "progress": 45,
    "estimated_remaining_time": 60,
    "created_at": "2025-11-26T12:00:00Z",
    "updated_at": "2025-11-26T12:01:30Z"
  }
}
```

**응답 (200 OK) - 완료**
```json
{
  "status": "success",
  "data": {
    "job_id": "job_xyz789",
    "status": "completed",
    "progress": 100,
    "video_url": "https://cdn.veoserver.com/videos/job_xyz789.mp4",
    "thumbnail_url": "https://cdn.veoserver.com/thumbnails/job_xyz789.jpg",
    "metadata": {
      "duration": 5,
      "resolution": "1080p",
      "file_size": 15728640,
      "format": "mp4"
    },
    "created_at": "2025-11-26T12:00:00Z",
    "completed_at": "2025-11-26T12:02:00Z"
  }
}
```

**응답 (200 OK) - 실패**
```json
{
  "status": "success",
  "data": {
    "job_id": "job_xyz789",
    "status": "failed",
    "error": {
      "code": "VIDEO_GENERATION_FAILED",
      "message": "External API error: timeout"
    },
    "created_at": "2025-11-26T12:00:00Z",
    "failed_at": "2025-11-26T12:05:00Z"
  }
}
```

**작업 상태 값**
- `pending`: 대기 중
- `processing`: 생성 중
- `completed`: 완료
- `failed`: 실패

**에러 케이스**
```json
// 404 Not Found
{
  "status": "error",
  "error": {
    "code": "NOT_FOUND",
    "message": "Job with ID 'job_xyz789' not found"
  }
}

// 403 Forbidden
{
  "status": "error",
  "error": {
    "code": "FORBIDDEN",
    "message": "You do not have access to this job"
  }
}
```

---

### 2.3 완성 비디오 다운로드/URL
```http
GET /v1/videos/{job_id}/result
Authorization: Bearer <access_token>
```

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "job_id": "job_xyz789",
    "video_url": "https://cdn.veoserver.com/videos/job_xyz789.mp4",
    "thumbnail_url": "https://cdn.veoserver.com/thumbnails/job_xyz789.jpg",
    "download_url": "https://cdn.veoserver.com/downloads/job_xyz789.mp4?token=...",
    "expires_at": "2025-11-27T12:00:00Z",
    "metadata": {
      "duration": 5,
      "resolution": "1080p",
      "file_size": 15728640,
      "format": "mp4",
      "model": "google-veo-2"
    }
  }
}
```

**에러 케이스**
```json
// 404 Not Found
{
  "status": "error",
  "error": {
    "code": "NOT_FOUND",
    "message": "Video result not found or not ready yet"
  }
}

// 410 Gone
{
  "status": "error",
  "error": {
    "code": "RESOURCE_EXPIRED",
    "message": "Video has expired and is no longer available"
  }
}
```

---

## 3. 크레딧 API

### 3.1 크레딧 잔액 조회
```http
GET /v1/credits/balance
Authorization: Bearer <access_token>
```

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "balance": 1500,
    "reserved": 200,
    "available": 1300,
    "currency": "credits",
    "last_updated": "2025-11-26T12:00:00Z"
  }
}
```

**필드 설명**
- `balance`: 총 크레딧
- `reserved`: 진행 중인 작업에 예약된 크레딧
- `available`: 사용 가능한 크레딧

---

### 3.2 크레딧 거래 내역
```http
GET /v1/credits/transactions?page=1&page_size=20&type=all
Authorization: Bearer <access_token>
```

**쿼리 파라미터**
| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|-------|------|
| page | integer | X | 1 | 페이지 번호 |
| page_size | integer | X | 20 | 페이지당 항목 수 (최대 100) |
| type | string | X | all | `all`, `charge`, `usage`, `refund` |
| start_date | string | X | - | 시작 날짜 (ISO 8601) |
| end_date | string | X | - | 종료 날짜 (ISO 8601) |

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "items": [
      {
        "id": "txn_abc123",
        "type": "charge",
        "amount": 1000,
        "balance_after": 1500,
        "description": "Credit purchase - $10.00",
        "reference_id": "payment_xyz456",
        "created_at": "2025-11-26T10:00:00Z"
      },
      {
        "id": "txn_def456",
        "type": "usage",
        "amount": -100,
        "balance_after": 1400,
        "description": "Video generation - google-veo-2",
        "reference_id": "job_xyz789",
        "created_at": "2025-11-26T12:00:00Z"
      }
    ],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total_items": 45,
      "total_pages": 3
    }
  }
}
```

**거래 타입**
- `charge`: 크레딧 충전
- `usage`: 크레딧 사용 (비디오 생성)
- `refund`: 환불

---

## 4. 결제 API

### 4.1 결제 요청
```http
POST /v1/payments/charge
Authorization: Bearer <access_token>
```

**요청 바디**
```json
{
  "amount": 10.00,
  "currency": "USD",
  "payment_method": "card",
  "payment_details": {
    "card_token": "tok_visa_1234"
  }
}
```

**필드 설명**
| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| amount | number | O | 결제 금액 (USD) |
| currency | string | O | 통화 코드 (`USD`) |
| payment_method | string | O | `card`, `paypal` 등 |
| payment_details | object | O | 결제 수단별 상세 정보 |

**응답 (201 Created)**
```json
{
  "status": "success",
  "data": {
    "payment_id": "pay_abc123",
    "status": "succeeded",
    "amount": 10.00,
    "currency": "USD",
    "credits_added": 1000,
    "transaction_id": "txn_xyz789",
    "receipt_url": "https://api.veoserver.com/receipts/pay_abc123.pdf",
    "created_at": "2025-11-26T12:00:00Z"
  }
}
```

**결제 상태**
- `pending`: 처리 중
- `succeeded`: 성공
- `failed`: 실패
- `canceled`: 취소됨

**에러 케이스**
```json
// 402 Payment Required
{
  "status": "error",
  "error": {
    "code": "PAYMENT_FAILED",
    "message": "Payment declined by issuer",
    "details": {
      "decline_code": "insufficient_funds"
    }
  }
}

// 422 Validation Error
{
  "status": "error",
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Amount must be at least $5.00",
    "details": {
      "field": "amount",
      "constraint": "min_value",
      "value": 5.00
    }
  }
}
```

---

### 4.2 결제 내역 조회
```http
GET /v1/payments/history?page=1&page_size=20
Authorization: Bearer <access_token>
```

**쿼리 파라미터**
| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|-------|------|
| page | integer | X | 1 | 페이지 번호 |
| page_size | integer | X | 20 | 페이지당 항목 수 |
| status | string | X | all | `all`, `succeeded`, `failed`, `canceled` |

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "items": [
      {
        "payment_id": "pay_abc123",
        "status": "succeeded",
        "amount": 10.00,
        "currency": "USD",
        "credits_added": 1000,
        "payment_method": "card",
        "card_last4": "4242",
        "receipt_url": "https://api.veoserver.com/receipts/pay_abc123.pdf",
        "created_at": "2025-11-26T12:00:00Z"
      }
    ],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total_items": 15,
      "total_pages": 1
    }
  }
}
```

---

### 4.3 결제 취소
```http
POST /v1/payments/cancel
Authorization: Bearer <access_token>
```

**요청 바디**
```json
{
  "payment_id": "pay_abc123",
  "reason": "Customer request"
}
```

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "payment_id": "pay_abc123",
    "status": "canceled",
    "refund_amount": 10.00,
    "credits_deducted": 1000,
    "canceled_at": "2025-11-26T13:00:00Z"
  }
}
```

**에러 케이스**
```json
// 400 Bad Request
{
  "status": "error",
  "error": {
    "code": "CANCELLATION_NOT_ALLOWED",
    "message": "Payment cannot be canceled after 24 hours",
    "details": {
      "payment_age_hours": 48,
      "max_cancellation_hours": 24
    }
  }
}

// 409 Conflict
{
  "status": "error",
  "error": {
    "code": "INSUFFICIENT_CREDITS",
    "message": "Cannot cancel payment: insufficient credits to deduct",
    "details": {
      "credits_to_deduct": 1000,
      "available_credits": 500
    }
  }
}
```

---

## 5. 관리자 API

**모든 Admin API는 `admin` 역할 필수**

### 5.1 회원 목록 조회
```http
GET /v1/admin/users?page=1&page_size=20&role=all&search=
Authorization: Bearer <admin_access_token>
```

**쿼리 파라미터**
| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|-------|------|
| page | integer | X | 1 | 페이지 번호 |
| page_size | integer | X | 20 | 페이지당 항목 수 |
| role | string | X | all | `all`, `user`, `admin` |
| search | string | X | - | 이메일/이름 검색 |
| sort_by | string | X | created_at | `created_at`, `email`, `credits` |
| order | string | X | desc | `asc`, `desc` |

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "items": [
      {
        "id": "user_abc123",
        "email": "user@example.com",
        "name": "홍길동",
        "role": "user",
        "credits": {
          "balance": 1500,
          "total_spent": 5000
        },
        "stats": {
          "total_videos": 25,
          "total_payments": 10
        },
        "status": "active",
        "created_at": "2025-11-01T10:00:00Z",
        "last_login": "2025-11-26T11:00:00Z"
      }
    ],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total_items": 1523,
      "total_pages": 77
    }
  }
}
```

**에러 케이스**
```json
// 403 Forbidden
{
  "status": "error",
  "error": {
    "code": "FORBIDDEN",
    "message": "Admin access required"
  }
}
```

---

### 5.2 회원 상세 정보
```http
GET /v1/admin/users/{user_id}
Authorization: Bearer <admin_access_token>
```

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "user": {
      "id": "user_abc123",
      "email": "user@example.com",
      "name": "홍길동",
      "role": "user",
      "status": "active",
      "created_at": "2025-11-01T10:00:00Z",
      "last_login": "2025-11-26T11:00:00Z"
    },
    "credits": {
      "balance": 1500,
      "reserved": 200,
      "available": 1300,
      "total_charged": 10000,
      "total_spent": 8500
    },
    "stats": {
      "total_videos": 25,
      "total_payments": 10,
      "total_payment_amount": 100.00,
      "video_breakdown": {
        "google-veo-2": 15,
        "openai-sora-1": 10
      }
    },
    "recent_activity": [
      {
        "type": "video_generation",
        "job_id": "job_xyz789",
        "timestamp": "2025-11-26T12:00:00Z"
      }
    ]
  }
}
```

---

### 5.3 회원 정보 수정
```http
PATCH /v1/admin/users/{user_id}
Authorization: Bearer <admin_access_token>
```

**요청 바디**
```json
{
  "name": "김철수",
  "role": "admin",
  "status": "suspended"
}
```

**필드 설명**
| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| name | string | X | 사용자 이름 |
| role | string | X | `user`, `admin` |
| status | string | X | `active`, `suspended`, `deleted` |

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "id": "user_abc123",
    "email": "user@example.com",
    "name": "김철수",
    "role": "admin",
    "status": "suspended",
    "updated_at": "2025-11-26T12:00:00Z"
  }
}
```

---

### 5.4 회원 삭제
```http
DELETE /v1/admin/users/{user_id}
Authorization: Bearer <admin_access_token>
```

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "message": "User deleted successfully",
    "deleted_user_id": "user_abc123"
  }
}
```

**에러 케이스**
```json
// 409 Conflict
{
  "status": "error",
  "error": {
    "code": "DELETION_NOT_ALLOWED",
    "message": "Cannot delete user with pending jobs",
    "details": {
      "pending_jobs": 2
    }
  }
}
```

---

### 5.5 크레딧 직접 조정
```http
POST /v1/admin/credits/adjust
Authorization: Bearer <admin_access_token>
```

**요청 바디**
```json
{
  "user_id": "user_abc123",
  "amount": 500,
  "type": "add",
  "reason": "Customer compensation"
}
```

**필드 설명**
| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| user_id | string | O | 대상 사용자 ID |
| amount | integer | O | 크레딧 수량 (양수) |
| type | string | O | `add` (추가), `deduct` (차감) |
| reason | string | O | 조정 사유 |

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "transaction_id": "txn_admin_123",
    "user_id": "user_abc123",
    "amount": 500,
    "type": "add",
    "balance_before": 1500,
    "balance_after": 2000,
    "reason": "Customer compensation",
    "adjusted_by": "admin_xyz",
    "created_at": "2025-11-26T12:00:00Z"
  }
}
```

---

### 5.6 결제 내역 관리 (전체)
```http
GET /v1/admin/payments?page=1&page_size=50&status=all
Authorization: Bearer <admin_access_token>
```

**쿼리 파라미터**
| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|-------|------|
| page | integer | X | 1 | 페이지 번호 |
| page_size | integer | X | 50 | 페이지당 항목 수 |
| status | string | X | all | `all`, `succeeded`, `failed`, `canceled` |
| user_id | string | X | - | 특정 사용자 필터 |
| start_date | string | X | - | 시작 날짜 |
| end_date | string | X | - | 종료 날짜 |

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "items": [
      {
        "payment_id": "pay_abc123",
        "user_id": "user_abc123",
        "user_email": "user@example.com",
        "status": "succeeded",
        "amount": 10.00,
        "currency": "USD",
        "credits_added": 1000,
        "payment_method": "card",
        "created_at": "2025-11-26T12:00:00Z"
      }
    ],
    "pagination": {
      "page": 1,
      "page_size": 50,
      "total_items": 5432,
      "total_pages": 109
    },
    "summary": {
      "total_revenue": 54320.00,
      "total_transactions": 5432,
      "success_rate": 98.5
    }
  }
}
```

---

### 5.7 결제 취소 처리 (관리자)
```http
POST /v1/admin/payments/{payment_id}/refund
Authorization: Bearer <admin_access_token>
```

**요청 바디**
```json
{
  "reason": "Fraudulent transaction",
  "notify_user": true
}
```

**응답 (200 OK)**
```json
{
  "status": "success",
  "data": {
    "payment_id": "pay_abc123",
    "status": "refunded",
    "refund_amount": 10.00,
    "credits_deducted": 1000,
    "user_id": "user_abc123",
    "refunded_by": "admin_xyz",
    "reason": "Fraudulent transaction",
    "refunded_at": "2025-11-26T12:00:00Z"
  }
}
```

---

## OpenAPI 3.0 스키마

### 기본 구조

```yaml
openapi: 3.0.3
info:
  title: Video Generation API
  description: |
    RESTful API for video generation using Google Veo, OpenAI Sora, and other AI models.
    
    ## Authentication
    All endpoints except `/auth/*` require JWT Bearer token authentication.
    
    ## Rate Limiting
    - Auth endpoints: 10 req/min
    - Video generation: 5 req/min
    - Query endpoints: 100 req/min
    - Admin endpoints: 50 req/min
  version: 1.0.0
  contact:
    name: API Support
    email: api-support@veoserver.com
  license:
    name: Proprietary
servers:
  - url: https://api.veoserver.com/v1
    description: Production server
  - url: http://localhost:8000/v1
    description: Development server

security:
  - BearerAuth: []

components:
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
      description: JWT access token obtained from /auth/login or /auth/signup

  schemas:
    User:
      type: object
      properties:
        id:
          type: string
          example: user_abc123
        email:
          type: string
          format: email
          example: user@example.com
        name:
          type: string
          example: 홍길동
        role:
          type: string
          enum: [user, admin]
          example: user
        created_at:
          type: string
          format: date-time
          example: 2025-11-26T12:00:00Z

    Tokens:
      type: object
      properties:
        access_token:
          type: string
          example: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
        refresh_token:
          type: string
          example: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
        token_type:
          type: string
          example: Bearer
        expires_in:
          type: integer
          example: 3600

    VideoJob:
      type: object
      properties:
        job_id:
          type: string
          example: job_xyz789
        status:
          type: string
          enum: [pending, processing, completed, failed]
          example: processing
        progress:
          type: integer
          minimum: 0
          maximum: 100
          example: 45
        video_url:
          type: string
          format: uri
          nullable: true
          example: https://cdn.veoserver.com/videos/job_xyz789.mp4
        created_at:
          type: string
          format: date-time
          example: 2025-11-26T12:00:00Z

    Error:
      type: object
      properties:
        status:
          type: string
          example: error
        error:
          type: object
          properties:
            code:
              type: string
              example: INVALID_CREDENTIALS
            message:
              type: string
              example: Invalid email or password
            details:
              type: object
              additionalProperties: true

    SuccessResponse:
      type: object
      properties:
        status:
          type: string
          example: success
        data:
          type: object
          additionalProperties: true
        meta:
          type: object
          properties:
            timestamp:
              type: string
              format: date-time
            request_id:
              type: string

  responses:
    Unauthorized:
      description: Unauthorized - Invalid or missing token
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/Error'
    Forbidden:
      description: Forbidden - Insufficient permissions
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/Error'
    NotFound:
      description: Resource not found
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/Error'
    RateLimitExceeded:
      description: Rate limit exceeded
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/Error'
      headers:
        X-RateLimit-Limit:
          schema:
            type: integer
        X-RateLimit-Remaining:
          schema:
            type: integer
        X-RateLimit-Reset:
          schema:
            type: integer

paths:
  /auth/signup:
    post:
      summary: 회원가입
      tags: [Authentication]
      security: []
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [email, password, name]
              properties:
                email:
                  type: string
                  format: email
                password:
                  type: string
                  minLength: 8
                name:
                  type: string
      responses:
        '201':
          description: Created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SuccessResponse'
        '409':
          description: User already exists
        '422':
          description: Validation error

  /auth/login:
    post:
      summary: 로그인
      tags: [Authentication]
      security: []
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [email, password]
              properties:
                email:
                  type: string
                password:
                  type: string
      responses:
        '200':
          description: OK
        '401':
          $ref: '#/components/responses/Unauthorized'

  /videos/generate:
    post:
      summary: 비디오 생성 요청
      tags: [Videos]
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [prompt, model]
              properties:
                prompt:
                  type: string
                  maxLength: 500
                model:
                  type: string
                  enum: [google-veo-2, openai-sora-1]
                duration:
                  type: integer
                  minimum: 3
                  maximum: 10
                  default: 5
                resolution:
                  type: string
                  enum: [720p, 1080p, 4k]
                  default: 1080p
      responses:
        '202':
          description: Accepted
        '402':
          description: Insufficient credits
        '429':
          $ref: '#/components/responses/RateLimitExceeded'

  /videos/{job_id}:
    get:
      summary: 작업 상태 조회
      tags: [Videos]
      parameters:
        - name: job_id
          in: path
          required: true
          schema:
            type: string
      responses:
        '200':
          description: OK
        '404':
          $ref: '#/components/responses/NotFound'

tags:
  - name: Authentication
    description: 인증 관련 엔드포인트
  - name: Videos
    description: 비디오 생성 및 조회
  - name: Credits
    description: 크레딧 관리
  - name: Payments
    description: 결제 처리
  - name: Admin
    description: 관리자 기능
```

---

## 부록

### A. 크레딧 정책
- **최소 충전**: $5.00 (500 크레딧)
- **환율**: $1.00 = 100 크레딧
- **비디오 생성 비용**:
  - Google Veo 2 (5초, 1080p): 100 크레딧
  - OpenAI Sora 1 (5초, 1080p): 150 크레딧
  - 4K는 2배, 10초는 2배 적용

### B. 비디오 저장 정책
- **보관 기간**: 생성 후 30일
- **만료 알림**: 만료 7일 전 이메일 발송
- **다운로드 제한**: 없음 (보관 기간 내)

### C. API 변경 이력
| 버전 | 날짜 | 변경 내용 |
|------|------|----------|
| 1.0.0 | 2025-11-26 | 초기 API 설계 |

---

## 문서 끝

**작성자**: api-contract-designer agent  
**최종 수정**: 2025-11-26  
**다음 단계**: 
1. Database schema 설계 (database-architect)
2. 보안 정책 검토 (security-guardian)
3. FastAPI 구현 (modular-builder)
