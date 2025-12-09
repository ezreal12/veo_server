# VEO Server - Public Contract Specification

**Document Version**: 1.0
**Created**: 2025-11-26
**Author**: contract-spec-author (Claude Sonnet 4.5)
**Project**: Google Veo, OpenAI Sora Integration - Video Generation API Server
**Status**: Final Contract Definition

---

## Executive Summary

This Contract Specification defines the external API agreement for VEO Server, a video generation platform integrated with Google Veo and OpenAI Sora. It specifies the exact interfaces, data models, error conditions, and guarantees that consumers can rely upon.

**Contract Scope**: 5 modules covering authentication, video generation, credit management, payments, and administration.

**Key Characteristics**:
- Simple, RESTful API design
- Stateless JWT authentication
- Credit-based access model
- Comprehensive error handling
- Clear separation of concerns

---

## Table of Contents

1. [Contract Foundation](#contract-foundation)
2. [Module 1: Authentication Module](#module-1-authentication-module)
3. [Module 2: Video Generation Module](#module-2-video-generation-module)
4. [Module 3: Credit Management Module](#module-3-credit-management-module)
5. [Module 4: Payment Module](#module-4-payment-module)
6. [Module 5: Administration Module](#module-5-administration-module)
7. [Global Data Models](#global-data-models)
8. [Error Specification](#error-specification)
9. [Performance & Guarantees](#performance--guarantees)

---

## Contract Foundation

### API Versioning

**URL Format**: `/v1/` prefix for all endpoints
**Media Type**: `application/json`
**Encoding**: UTF-8
**Character Set**: ISO-8859-1 for input, UTF-8 for output

### Authentication

**All endpoints except `/auth/signup` and `/auth/login` require JWT authentication.**

**Header Format**:
```
Authorization: Bearer <access_token>
```

**Token Characteristics**:
- Algorithm: HS256
- Access Token TTL: 15 minutes
- Refresh Token TTL: 7 days
- Claims: `user_id`, `email`, `role`, `iat`, `exp`, `iss`

### Response Format

**Success Response** (2xx):
```json
{
  "status": "success",
  "data": { },
  "meta": {
    "timestamp": "2025-11-26T12:00:00Z",
    "request_id": "req_xyz123"
  }
}
```

**Error Response** (4xx, 5xx):
```json
{
  "status": "error",
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable message",
    "details": { }
  },
  "meta": {
    "timestamp": "2025-11-26T12:00:00Z",
    "request_id": "req_xyz123"
  }
}
```

### Rate Limiting

Rate limit headers in all responses:
- `X-RateLimit-Limit`: Request limit
- `X-RateLimit-Remaining`: Remaining requests
- `X-RateLimit-Reset`: Unix timestamp when limit resets

**Limits by Endpoint Group**:
- Authentication: 10 req/min
- Video Generation: 5 req/min
- Query Operations: 100 req/min
- Admin Operations: 50 req/min

---

## Module 1: Authentication Module

**Purpose**: User registration, login, logout, and token management.

**Responsibility Boundary**: User credential management, JWT token lifecycle, session invalidation.

**Dependencies**: None (root module)

---

### 1.1 User Signup

**Endpoint**: `POST /v1/auth/signup`

**Authentication**: Not required

**Request Schema**:
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!",
  "name": "John Doe"
}
```

**Field Specifications**:
| Field | Type | Length | Required | Constraints |
|-------|------|--------|----------|-------------|
| email | string | 255 | ✓ | Valid email format, unique |
| password | string | 255 | ✓ | Min 12 chars, uppercase, lowercase, digit, special char |
| name | string | 255 | ✓ | Non-empty, alphanumeric + spaces |

**Response** (201 Created):
```json
{
  "status": "success",
  "data": {
    "user": {
      "id": "uuid-string",
      "email": "user@example.com",
      "name": "John Doe",
      "role": "user",
      "created_at": "2025-11-26T12:00:00Z"
    },
    "tokens": {
      "access_token": "eyJhbGciOiJIUzI1NiIs...",
      "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
      "token_type": "Bearer",
      "expires_in": 900
    }
  }
}
```

**Possible Errors**:
- `USER_ALREADY_EXISTS` (409): Email already registered
- `VALIDATION_ERROR` (422): Invalid email, weak password, or invalid name

**Guarantees**:
- User created in atomic transaction
- Tokens issued simultaneously
- Access token valid for exactly 900 seconds
- Refresh token valid for exactly 604800 seconds (7 days)

---

### 1.2 User Login

**Endpoint**: `POST /v1/auth/login`

**Authentication**: Not required

**Request Schema**:
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!"
}
```

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "user": {
      "id": "uuid-string",
      "email": "user@example.com",
      "name": "John Doe",
      "role": "user"
    },
    "tokens": {
      "access_token": "eyJhbGciOiJIUzI1NiIs...",
      "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
      "token_type": "Bearer",
      "expires_in": 900
    }
  }
}
```

**Possible Errors**:
- `INVALID_CREDENTIALS` (401): Wrong email or password
- `USER_NOT_FOUND` (401): Email doesn't exist
- `ACCOUNT_SUSPENDED` (403): Account is suspended
- `RATE_LIMIT_EXCEEDED` (429): Too many login attempts (>5 in 1 hour)

**Guarantees**:
- No partial login state
- Password never logged or exposed
- Login tracked with timestamp and IP address
- Account locked for 15 minutes after 5 failed attempts

---

### 1.3 User Logout

**Endpoint**: `POST /v1/auth/logout`

**Authentication**: Required (Bearer token)

**Request Schema**:
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "message": "Logged out successfully"
  }
}
```

**Possible Errors**:
- `UNAUTHORIZED` (401): Missing or invalid token
- `INVALID_REFRESH_TOKEN` (401): Refresh token invalid or expired

**Guarantees**:
- Access token immediately invalidated
- Refresh token added to blacklist for remainder of TTL
- All sessions for user remain active (multiple device support)

---

### 1.4 Token Refresh

**Endpoint**: `POST /v1/auth/refresh`

**Authentication**: Not required (uses refresh token only)

**Request Schema**:
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "tokens": {
      "access_token": "eyJhbGciOiJIUzI1NiIs...",
      "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
      "token_type": "Bearer",
      "expires_in": 900
    }
  }
}
```

**Possible Errors**:
- `TOKEN_INVALID` (401): Invalid or expired refresh token
- `TOKEN_BLACKLISTED` (401): Token previously invalidated
- `USER_NOT_FOUND` (401): User account deleted

**Guarantees**:
- Old refresh token rotated (invalidated after issue)
- New tokens issued atomically
- Token refresh idempotent (same refresh token → same new token)

---

## Module 2: Video Generation Module

**Purpose**: Handle video generation requests using external AI providers.

**Responsibility Boundary**: Request validation, credit deduction, external API orchestration, job tracking, result retrieval.

**Dependencies**: Credit Module, External APIs (Google Veo, OpenAI Sora)

---

### 2.1 Generate Video

**Endpoint**: `POST /v1/videos/generate`

**Authentication**: Required

**Request Schema**:
```json
{
  "prompt": "A serene sunset over mountains",
  "model": "google-veo-2",
  "duration": 5,
  "resolution": "1080p",
  "aspect_ratio": "16:9"
}
```

**Field Specifications**:
| Field | Type | Enum | Required | Default | Constraints |
|-------|------|------|----------|---------|-------------|
| prompt | string | - | ✓ | - | 1-500 characters, no HTML tags |
| model | string | google-veo-2, openai-sora-1 | ✓ | - | Must be supported |
| duration | int | - | ✗ | 5 | 3-10 seconds |
| resolution | string | 720p, 1080p, 4k | ✗ | 1080p | Valid resolution |
| aspect_ratio | string | 16:9, 9:16, 1:1 | ✗ | 16:9 | Valid ratio |

**Response** (202 Accepted):
```json
{
  "status": "success",
  "data": {
    "job_id": "job_uuid",
    "status": "pending",
    "estimated_completion_seconds": 120,
    "cost": {
      "credits": 100,
      "model": "google-veo-2"
    },
    "created_at": "2025-11-26T12:00:00Z"
  }
}
```

**Possible Errors**:
- `INSUFFICIENT_CREDITS` (402): Required > Available
- `INVALID_MODEL` (400): Model not supported
- `VALIDATION_ERROR` (422): Invalid prompt, duration, or resolution
- `RATE_LIMIT_EXCEEDED` (429): User exceeds 5 requests/minute
- `SERVICE_UNAVAILABLE` (503): External API unreachable

**Guarantees**:
- Credit cost calculated before deduction
- Credit deducted atomically with job creation
- If external API fails → credit restored (Compensating Transaction)
- Job status never becomes "pending" after response sent
- Job_id globally unique (UUID v4)
- No duplicate processing (idempotent by request body hash)

---

### 2.2 Get Job Status

**Endpoint**: `GET /v1/videos/{job_id}`

**Authentication**: Required

**Path Parameters**:
| Parameter | Type | Required |
|-----------|------|----------|
| job_id | string | ✓ |

**Response** (200 OK) - Processing:
```json
{
  "status": "success",
  "data": {
    "job_id": "job_uuid",
    "status": "processing",
    "progress_percent": 45,
    "estimated_remaining_seconds": 60,
    "created_at": "2025-11-26T12:00:00Z",
    "updated_at": "2025-11-26T12:01:30Z"
  }
}
```

**Response** (200 OK) - Completed:
```json
{
  "status": "success",
  "data": {
    "job_id": "job_uuid",
    "status": "completed",
    "progress_percent": 100,
    "video_url": "https://cdn.example.com/videos/job_uuid.mp4",
    "thumbnail_url": "https://cdn.example.com/thumbs/job_uuid.jpg",
    "metadata": {
      "duration_seconds": 5,
      "resolution": "1080p",
      "file_size_bytes": 15728640,
      "format": "mp4",
      "created_model": "google-veo-2"
    },
    "created_at": "2025-11-26T12:00:00Z",
    "completed_at": "2025-11-26T12:02:00Z"
  }
}
```

**Response** (200 OK) - Failed:
```json
{
  "status": "success",
  "data": {
    "job_id": "job_uuid",
    "status": "failed",
    "error": {
      "code": "VIDEO_GENERATION_FAILED",
      "message": "External API timeout after 60 seconds"
    },
    "created_at": "2025-11-26T12:00:00Z",
    "failed_at": "2025-11-26T12:05:00Z"
  }
}
```

**Status Values**:
- `pending`: Awaiting processing
- `processing`: Currently generating
- `completed`: Ready for download
- `failed`: Generation failed (credit restored)

**Possible Errors**:
- `NOT_FOUND` (404): Job doesn't exist
- `FORBIDDEN` (403): User doesn't own job
- `UNAUTHORIZED` (401): Invalid token

**Guarantees**:
- Status transitions strictly ordered
- Progress value 0-100 inclusive
- Completed video accessible for 30 days
- Failed job credit always restored
- Status never changes after completion/failure

---

### 2.3 Download Video

**Endpoint**: `GET /v1/videos/{job_id}/result`

**Authentication**: Required

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "job_id": "job_uuid",
    "video_url": "https://cdn.example.com/videos/job_uuid.mp4",
    "thumbnail_url": "https://cdn.example.com/thumbs/job_uuid.jpg",
    "download_url": "https://cdn.example.com/downloads/job_uuid.mp4?token=xyz",
    "expires_at": "2025-12-26T12:00:00Z",
    "metadata": {
      "duration_seconds": 5,
      "resolution": "1080p",
      "file_size_bytes": 15728640,
      "format": "mp4",
      "created_model": "google-veo-2"
    }
  }
}
```

**Possible Errors**:
- `NOT_FOUND` (404): Job not completed or doesn't exist
- `RESOURCE_EXPIRED` (410): Video older than 30 days
- `FORBIDDEN` (403): User doesn't own job

**Guarantees**:
- Download URL valid for 24 hours
- Video accessible for exactly 30 days from completion
- Expiry date always 30 days from `completed_at`
- Multiple downloads allowed

---

## Module 3: Credit Management Module

**Purpose**: Track and manage user credit balances.

**Responsibility Boundary**: Balance queries, transaction history, credit transfers (deduct/add), reservation management.

**Dependencies**: None (foundational module)

---

### 3.1 Get Credit Balance

**Endpoint**: `GET /v1/credits/balance`

**Authentication**: Required

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "balance": 1500,
    "available": 1300,
    "reserved": 200,
    "currency": "credits",
    "last_updated_at": "2025-11-26T12:00:00Z"
  }
}
```

**Field Specifications**:
| Field | Type | Constraints |
|-------|------|-------------|
| balance | integer | >= 0, total_available + reserved |
| available | integer | >= 0, can be used for new operations |
| reserved | integer | >= 0, locked for in-progress operations |
| currency | string | Always "credits" |
| last_updated_at | string | ISO 8601 timestamp |

**Guarantees**:
- `balance` = `available` + `reserved` (always)
- Updated within 1 second of any transaction
- Response reflects most recent committed state

---

### 3.2 Get Transaction History

**Endpoint**: `GET /v1/credits/transactions`

**Authentication**: Required

**Query Parameters**:
| Parameter | Type | Default | Max | Constraints |
|-----------|------|---------|-----|-------------|
| page | integer | 1 | - | >= 1 |
| page_size | integer | 20 | 100 | 1-100 |
| type | string | all | - | all, charge, usage, refund |
| start_date | string | - | - | ISO 8601 date |
| end_date | string | - | - | ISO 8601 date |

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "items": [
      {
        "id": "txn_uuid",
        "type": "usage",
        "amount": 100,
        "balance_after": 1400,
        "description": "Video generation - google-veo-2",
        "reference_id": "job_uuid",
        "created_at": "2025-11-26T12:00:00Z"
      }
    ],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total_items": 150,
      "total_pages": 8
    }
  }
}
```

**Transaction Types**:
- `charge`: Credit purchase (positive amount)
- `usage`: Credit consumption (negative amount shown as positive, applied negatively)
- `refund`: Refund issued (positive amount)
- `adjustment`: Admin manual adjustment

**Guarantees**:
- Transactions immutable (never modified after creation)
- Chronologically ordered (newest first)
- `balance_after` calculated from cumulative transactions
- Amount always positive (sign indicated by type)
- All user transactions returned (none filtered)

---

## Module 4: Payment Module

**Purpose**: Process credit purchases and manage payment history.

**Responsibility Boundary**: Payment processing, credit top-up, payment history, cancellation.

**Dependencies**: Credit Module, External Payment Provider (Stripe/PayPal)

---

### 4.1 Charge/Purchase Credits

**Endpoint**: `POST /v1/payments/charge`

**Authentication**: Required

**Request Schema**:
```json
{
  "amount": 10.00,
  "currency": "USD",
  "payment_method": "card",
  "payment_details": {
    "card_token": "tok_visa_..."
  }
}
```

**Field Specifications**:
| Field | Type | Required | Constraints |
|-------|------|----------|-------------|
| amount | number | ✓ | >= 5.00, <= 10000.00 |
| currency | string | ✓ | "USD" only |
| payment_method | string | ✓ | "card", "paypal" |
| payment_details.card_token | string | ✓ (if card) | From payment provider |

**Response** (201 Created):
```json
{
  "status": "success",
  "data": {
    "payment_id": "pay_uuid",
    "status": "succeeded",
    "amount": 10.00,
    "currency": "USD",
    "credits_added": 1000,
    "transaction_id": "txn_uuid",
    "receipt_url": "https://api.example.com/receipts/pay_uuid.pdf",
    "created_at": "2025-11-26T12:00:00Z"
  }
}
```

**Possible Errors**:
- `PAYMENT_FAILED` (402): Payment declined
- `INVALID_AMOUNT` (400): Amount < 5.00 or > 10000.00
- `VALIDATION_ERROR` (422): Invalid card token or details
- `RATE_LIMIT_EXCEEDED` (429): More than 5 purchases/day

**Credit Conversion**:
- Fixed: 1 USD = 100 credits
- $5 = 500 credits
- $10 = 1000 credits
- $100 = 10000 credits

**Guarantees**:
- Credit added atomically with payment success
- Failed payment → no credit added
- Payment processing idempotent (duplicate charge → same result)
- Receipt generated immediately upon success
- Transaction record immutable after creation

---

### 4.2 Payment History

**Endpoint**: `GET /v1/payments/history`

**Authentication**: Required

**Query Parameters**:
| Parameter | Type | Default | Constraints |
|-----------|------|---------|-------------|
| page | integer | 1 | >= 1 |
| page_size | integer | 20 | 1-100 |
| status | string | all | all, succeeded, failed, canceled |

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "items": [
      {
        "payment_id": "pay_uuid",
        "status": "succeeded",
        "amount": 10.00,
        "currency": "USD",
        "credits_added": 1000,
        "payment_method": "card",
        "last_4_digits": "4242",
        "receipt_url": "https://api.example.com/receipts/pay_uuid.pdf",
        "created_at": "2025-11-26T12:00:00Z"
      }
    ],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total_items": 25,
      "total_pages": 2
    }
  }
}
```

**Guarantees**:
- Only succeeded payments shown by default
- Filter by status (succeeded/failed/canceled)
- Newest payments first
- Card details masked (last 4 digits only)

---

### 4.3 Cancel Payment

**Endpoint**: `POST /v1/payments/cancel`

**Authentication**: Required

**Request Schema**:
```json
{
  "payment_id": "pay_uuid",
  "reason": "Changed my mind"
}
```

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "payment_id": "pay_uuid",
    "status": "canceled",
    "refund_amount": 10.00,
    "credits_deducted": 1000,
    "canceled_at": "2025-11-26T13:00:00Z"
  }
}
```

**Possible Errors**:
- `CANCELLATION_NOT_ALLOWED` (400): Payment > 24 hours old
- `INSUFFICIENT_CREDITS` (409): User used credits after purchase
- `PAYMENT_NOT_FOUND` (404): Payment doesn't exist
- `PAYMENT_ALREADY_CANCELED` (409): Already canceled

**Guarantees**:
- Only payments < 24 hours old can be canceled
- If credits already used → full refund if available, error otherwise
- Canceled payment status final (can't re-cancel)
- Refund issued to original payment method
- Credit deduction recorded as transaction

---

## Module 5: Administration Module

**Purpose**: Manage users, credits, and payments (admin-only operations).

**Responsibility Boundary**: User account management, manual credit adjustments, payment oversight, audit logging.

**Dependencies**: All modules (views only)

**Security Requirement**: All endpoints require `role="admin"` in JWT token.

---

### 5.1 List Users

**Endpoint**: `GET /v1/admin/users`

**Authentication**: Required (Admin only)

**Query Parameters**:
| Parameter | Type | Default | Constraints |
|-----------|------|---------|-------------|
| page | integer | 1 | >= 1 |
| page_size | integer | 20 | 1-100 |
| role | string | all | all, user, admin |
| search | string | - | Email or name substring |
| sort_by | string | created_at | created_at, email, credits |
| order | string | desc | asc, desc |

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "items": [
      {
        "id": "user_uuid",
        "email": "user@example.com",
        "name": "John Doe",
        "role": "user",
        "status": "active",
        "credits": {
          "balance": 1500,
          "total_spent": 5000
        },
        "stats": {
          "total_videos": 25,
          "total_payments": 10
        },
        "created_at": "2025-11-01T10:00:00Z",
        "last_login_at": "2025-11-26T11:00:00Z"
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

**Guarantees**:
- Only admin users see all user list
- Search case-insensitive
- Results sorted as requested
- Stats reflect cumulative values

---

### 5.2 Get User Details

**Endpoint**: `GET /v1/admin/users/{user_id}`

**Authentication**: Required (Admin only)

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "user": {
      "id": "user_uuid",
      "email": "user@example.com",
      "name": "John Doe",
      "role": "user",
      "status": "active",
      "created_at": "2025-11-01T10:00:00Z",
      "last_login_at": "2025-11-26T11:00:00Z"
    },
    "credits": {
      "balance": 1500,
      "available": 1300,
      "reserved": 200,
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
    }
  }
}
```

---

### 5.3 Update User

**Endpoint**: `PATCH /v1/admin/users/{user_id}`

**Authentication**: Required (Admin only)

**Request Schema**:
```json
{
  "name": "Jane Doe",
  "role": "admin",
  "status": "suspended"
}
```

**Updateable Fields**:
| Field | Type | Constraints |
|-------|------|-------------|
| name | string | Non-empty, 1-255 chars |
| role | string | user, admin |
| status | string | active, suspended, deleted |

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "id": "user_uuid",
    "email": "user@example.com",
    "name": "Jane Doe",
    "role": "admin",
    "status": "suspended",
    "updated_at": "2025-11-26T12:00:00Z"
  }
}
```

**Guarantees**:
- Changes atomic (all-or-nothing)
- Suspended users can't login
- Status change logged to audit_logs
- Can't delete self

---

### 5.4 Adjust Credits

**Endpoint**: `POST /v1/admin/credits/adjust`

**Authentication**: Required (Admin only)

**Request Schema**:
```json
{
  "user_id": "user_uuid",
  "amount": 500,
  "type": "add",
  "reason": "Compensation for service outage"
}
```

**Field Specifications**:
| Field | Type | Required | Constraints |
|-------|------|----------|-------------|
| user_id | string | ✓ | Valid user UUID |
| amount | integer | ✓ | > 0 |
| type | string | ✓ | add, deduct |
| reason | string | ✓ | 1-500 chars |

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "transaction_id": "txn_uuid",
    "user_id": "user_uuid",
    "amount": 500,
    "type": "add",
    "balance_before": 1500,
    "balance_after": 2000,
    "reason": "Compensation for service outage",
    "adjusted_by": "admin_uuid",
    "created_at": "2025-11-26T12:00:00Z"
  }
}
```

**Guarantees**:
- Adjustment atomic
- Reason recorded for audit trail
- Transaction immutable after creation
- Can adjust any user balance to >= 0

---

### 5.5 List Payments (Admin)

**Endpoint**: `GET /v1/admin/payments`

**Authentication**: Required (Admin only)

**Query Parameters**:
| Parameter | Type | Default | Constraints |
|-----------|------|---------|-------------|
| page | integer | 1 | >= 1 |
| page_size | integer | 50 | 1-100 |
| status | string | all | all, succeeded, failed, canceled |
| user_id | string | - | Filter by user |
| start_date | string | - | ISO 8601 |
| end_date | string | - | ISO 8601 |

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "items": [
      {
        "payment_id": "pay_uuid",
        "user_id": "user_uuid",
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
      "total_revenue_cents": 543200,
      "total_transactions": 5432,
      "success_rate_percent": 98.5
    }
  }
}
```

**Guarantees**:
- Admin sees all payments (no filtering by user ownership)
- Summary statistics accurate as of query time
- Date range inclusive (start_date to end_date inclusive)

---

### 5.6 Refund Payment (Admin)

**Endpoint**: `POST /v1/admin/payments/{payment_id}/refund`

**Authentication**: Required (Admin only)

**Request Schema**:
```json
{
  "reason": "Fraudulent transaction",
  "notify_user": true
}
```

**Response** (200 OK):
```json
{
  "status": "success",
  "data": {
    "payment_id": "pay_uuid",
    "status": "refunded",
    "refund_amount": 10.00,
    "credits_deducted": 1000,
    "user_id": "user_uuid",
    "refunded_by": "admin_uuid",
    "reason": "Fraudulent transaction",
    "refunded_at": "2025-11-26T12:00:00Z"
  }
}
```

**Possible Errors**:
- `PAYMENT_NOT_FOUND` (404): Payment doesn't exist
- `REFUND_NOT_ALLOWED` (400): Can't refund non-succeeded payment
- `INSUFFICIENT_CREDITS` (409): User can't afford deduction

**Guarantees**:
- Refund reverses credit addition
- If user can't afford deduction → error (credit stays)
- User notified via email if `notify_user=true`
- Refund logged as transaction type "refund"

---

## Global Data Models

### User Model

**Schema**:
```json
{
  "id": "uuid-v4",
  "email": "user@example.com",
  "name": "John Doe",
  "role": "user|admin",
  "status": "active|suspended|deleted",
  "created_at": "2025-11-26T12:00:00Z",
  "last_login_at": "2025-11-26T11:00:00Z"
}
```

**Field Constraints**:
| Field | Type | Length | Pattern | Unique |
|-------|------|--------|---------|--------|
| id | UUID | - | v4 | ✓ |
| email | string | 255 | RFC 5322 | ✓ |
| name | string | 255 | [A-Za-z0-9 ] | ✗ |
| role | enum | - | user\|admin | ✗ |
| status | enum | - | active\|suspended\|deleted | ✗ |

---

### Credit Model

**Schema**:
```json
{
  "balance": 1500,
  "available": 1300,
  "reserved": 200,
  "currency": "credits"
}
```

**Invariants**:
- `balance` = `available` + `reserved` (always true)
- `available` >= 0
- `reserved` >= 0
- All values integers (no decimals)

---

### Transaction Model

**Schema**:
```json
{
  "id": "uuid-v4",
  "type": "charge|usage|refund|adjustment",
  "amount": 100,
  "balance_after": 1400,
  "description": "Video generation - google-veo-2",
  "reference_id": "job_uuid|pay_uuid",
  "created_at": "2025-11-26T12:00:00Z"
}
```

**Immutability**: Once created, never modified or deleted.

**Type Values**:
- `charge`: Credit purchase (positive)
- `usage`: Credit consumption (applied negatively)
- `refund`: Refund issued (positive)
- `adjustment`: Admin adjustment (positive or negative)

---

### Video Job Model

**Schema**:
```json
{
  "id": "uuid-v4",
  "status": "pending|processing|completed|failed",
  "prompt": "A serene sunset...",
  "model": "google-veo-2",
  "duration": 5,
  "resolution": "1080p",
  "progress_percent": 45,
  "video_url": "https://cdn.example.com/...",
  "created_at": "2025-11-26T12:00:00Z",
  "completed_at": "2025-11-26T12:02:00Z"
}
```

**Status Transitions** (strict order):
```
pending → processing → completed
     ↓
    failed
```

---

### Payment Model

**Schema**:
```json
{
  "id": "uuid-v4",
  "status": "pending|succeeded|failed|canceled|refunded",
  "amount_cents": 1000,
  "currency": "USD",
  "credits_added": 1000,
  "payment_method": "card|paypal",
  "last_4_digits": "4242",
  "created_at": "2025-11-26T12:00:00Z",
  "completed_at": "2025-11-26T12:01:00Z"
}
```

**Status Transitions**:
```
pending → succeeded
     ↓
   failed

succeeded → canceled
       ↓
     refunded
```

---

## Error Specification

### Error Code Reference (70+ codes)

#### Authentication Errors (401)

| Code | HTTP | Description | Recoverable |
|------|------|-------------|------------|
| INVALID_CREDENTIALS | 401 | Wrong email/password | ✓ |
| USER_NOT_FOUND | 401 | Email doesn't exist | ✓ |
| UNAUTHORIZED | 401 | Missing auth token | ✓ |
| TOKEN_EXPIRED | 401 | Access token expired | ✓ |
| TOKEN_INVALID | 401 | Malformed/tampered token | ✓ |
| TOKEN_BLACKLISTED | 401 | Token invalidated (logged out) | ✓ |
| INVALID_REFRESH_TOKEN | 401 | Refresh token invalid | ✓ |

#### Authorization Errors (403)

| Code | HTTP | Description |
|------|------|-------------|
| FORBIDDEN | 403 | Insufficient permissions |
| ADMIN_ACCESS_REQUIRED | 403 | Admin role required |
| ACCOUNT_SUSPENDED | 403 | User account suspended |

#### User Errors (409)

| Code | HTTP | Description |
|------|------|-------------|
| USER_ALREADY_EXISTS | 409 | Email already registered |
| USER_DELETED | 401 | User account deleted |

#### Credit Errors (402, 409)

| Code | HTTP | Description |
|------|------|-------------|
| INSUFFICIENT_CREDITS | 402 | Balance < required |
| INSUFFICIENT_CREDITS_FOR_REFUND | 409 | Can't deduct on refund |
| CREDIT_ADJUSTMENT_FAILED | 400 | Invalid adjustment amount |

#### Payment Errors (402, 409)

| Code | HTTP | Description |
|------|------|-------------|
| PAYMENT_FAILED | 402 | Payment declined |
| PAYMENT_NOT_FOUND | 404 | Payment doesn't exist |
| PAYMENT_ALREADY_CANCELED | 409 | Already canceled |
| CANCELLATION_NOT_ALLOWED | 400 | > 24 hours old |
| REFUND_NOT_ALLOWED | 400 | Non-succeeded payment |
| INVALID_AMOUNT | 400 | Amount < $5 or > $10000 |

#### Video Generation Errors (400, 402, 404, 500)

| Code | HTTP | Description |
|------|------|-------------|
| INVALID_MODEL | 400 | Model not supported |
| INVALID_PROMPT | 422 | Prompt too long/invalid |
| INVALID_DURATION | 422 | Duration 3-10 seconds |
| INVALID_RESOLUTION | 422 | Resolution invalid |
| VIDEO_NOT_FOUND | 404 | Job doesn't exist |
| VIDEO_GENERATION_FAILED | 500 | External API failed |
| VIDEO_GENERATION_TIMEOUT | 504 | Generation > 60s |
| VIDEO_EXPIRED | 410 | Video > 30 days old |

#### Validation Errors (422)

| Code | HTTP | Description |
|------|------|-------------|
| VALIDATION_ERROR | 422 | Invalid request body |
| INVALID_EMAIL | 422 | Malformed email |
| WEAK_PASSWORD | 422 | Password doesn't meet policy |
| INVALID_NAME | 422 | Name invalid |
| INVALID_QUERY_PARAM | 422 | Query parameter invalid |
| INVALID_PATH_PARAM | 422 | Path parameter invalid |

#### Rate Limiting (429)

| Code | HTTP | Description |
|------|------|-------------|
| RATE_LIMIT_EXCEEDED | 429 | Request quota exceeded |
| TOO_MANY_LOGIN_ATTEMPTS | 429 | > 5 in 1 hour |
| TOO_MANY_SIGNUPS | 429 | > 10 in 1 hour |

#### Resource Errors (404)

| Code | HTTP | Description |
|------|------|-------------|
| NOT_FOUND | 404 | Resource doesn't exist |
| ENDPOINT_NOT_FOUND | 404 | Invalid endpoint |

#### Server Errors (500, 503)

| Code | HTTP | Description |
|------|------|-------------|
| INTERNAL_ERROR | 500 | Unexpected server error |
| SERVICE_UNAVAILABLE | 503 | Temporary outage |
| DATABASE_ERROR | 500 | DB connection failed |

### Error Response Format

**All errors follow this schema**:
```json
{
  "status": "error",
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable message",
    "details": {
      "field": "value",
      "constraint": "value"
    }
  },
  "meta": {
    "timestamp": "2025-11-26T12:00:00Z",
    "request_id": "req_xyz123"
  }
}
```

**Error Code Naming Convention**:
- All uppercase
- Snake_case for multi-word codes
- Prefixed with error type when ambiguous

---

## Performance & Guarantees

### API Response Times (p95)

| Endpoint | Target | Max |
|----------|--------|-----|
| Auth (signup/login) | 200ms | 500ms |
| Credit balance | 100ms | 200ms |
| Video status | 150ms | 500ms |
| Video generation request | 500ms | 2s |
| Admin queries | 500ms | 5s |

### Throughput Guarantees

| Operation | Throughput | Notes |
|-----------|-----------|-------|
| Authentication | 100 req/s | Per instance |
| Credit queries | 1000 req/s | Cached, <1s staleness |
| Video requests | 10 req/s | Limited by external API |
| Admin queries | 50 req/s | Audited |

### Availability & Uptime

| Metric | Target | SLA |
|--------|--------|-----|
| API Availability | 99.9% | Excluding maintenance |
| Video generation success | 95% | External API reliability |
| Payment processing | 99.5% | Depends on provider |

### Consistency Guarantees

| Operation | Guarantee |
|-----------|-----------|
| Credit deduction | Atomic with video job creation |
| Payment processing | Atomic with credit addition |
| Token invalidation | Immediate (Redis) |
| Transaction immutability | Permanent, never modified |
| User status | Applies within 1 second |

### Concurrency Guarantees

| Operation | Mechanism |
|-----------|-----------|
| Concurrent credit deduction | `SELECT...FOR UPDATE` lock |
| Concurrent payment | Unique payment ID prevents duplicates |
| Concurrent video request | Independent jobs, no conflict |

---

## Contract Governance

### Version Management

**Current Version**: 1.0

**Backwards Compatibility**: New fields added without breaking changes. Deprecated fields marked with warning.

**Deprecation Policy**: 6-month notice before removing endpoint.

### Support Policy

**Breaking Changes**: Require major version (v2, v3).

**Additive Changes**: Minor version increment.

**Bug Fixes**: Patch version increment.

---

## Contract Signed Off

This Contract Specification represents the binding external agreement for VEO Server.

**Approved For Implementation**: ✓ Phase 3

**Conditions**:
- Database schema finalized
- Error codes implemented completely
- Rate limiting enforced
- JWT validation on all protected endpoints
- All response models include `meta` object

---

**Document**: VEO Server - Public Contract Specification v1.0
**Status**: FINAL
**Effective Date**: 2025-11-26
**Next Review**: 2025-12-26
