# VEO Server Admin 사이트(관리자 대시보드) 아키텍처 및 미구현 분석 보고서

**작성일**: 2025-12-09
**프로젝트**: VEO Server - Video Generation API Platform
**모듈**: Admin Site (관리자 대시보드)
**분석 범위**: Admin 사이트 전체 구조, 미구현 부분, 구현 계획

---

## 📊 Executive Summary

### Admin 사이트 개요

VEO Server의 **Admin 사이트(관리자 대시보드)**는 관리자가 다음을 관리할 수 있는 전용 시스템입니다:

| 관리 영역 | 기능 | 중요도 |
|----------|------|--------|
| **사용자 관리** | 회원 조회, 정보 수정, 계정 정지 | 🔴 CRITICAL |
| **크레딧 관리** | 크레딧 직접 조정, 이유 기록 | 🔴 CRITICAL |
| **결제 관리** | 결제 내역 조회, 환불 처리 | 🔴 CRITICAL |
| **감사 로그** | 관리자 작업 기록, 투명성 보장 | 🟡 HIGH |
| **시스템 통계** | 대시보드, 수익, 사용자 분석 | 🟡 HIGH |

### 현황 요약

| 항목 | 상태 | 진행율 |
|------|------|--------|
| **설계 & 명세** | ✅ 완료 | 100% |
| **API 명세** | ✅ 완료 | 100% |
| **보안 설계** | ✅ 완료 | 100% |
| **테스트 계획** | ✅ 완료 | 100% |
| **구현** | ⚠️ 미구현 | 0% |
| **프론트엔드** | ⚠️ 미구현 | 0% |

---

## 🎯 Part 1: Admin 사이트 상세 기능명세

### 1.1 회원 관리 (User Management)

#### API 엔드포인트

```python
# 회원 목록 조회
GET /api/v1/admin/users
Query Parameters:
  - page: int (default=1)
  - page_size: int (default=20, max=100)
  - role: str | None ("user", "admin", "premium")
  - status: str | None ("active", "inactive", "suspended", "deleted")
  - search: str | None (이메일 또는 사용자명 검색)
  - sort_by: str (default="created_at") ("email", "name", "created_at", "last_login_at")
  - order: str (default="desc") ("asc", "desc")

Response: PaginatedUserListResponse
{
  "users": [
    {
      "id": "uuid",
      "email": "user@example.com",
      "username": "username",
      "role": "user",
      "status": "active",
      "current_credits": 1000,
      "is_email_verified": true,
      "created_at": "2025-12-09T10:00:00Z",
      "last_login_at": "2025-12-08T15:30:00Z",
      "video_count": 5,
      "total_spent": 500,
      "total_paid": 1000
    }
  ],
  "total": 150,
  "page": 1,
  "page_size": 20,
  "total_pages": 8
}
```

**기능**:
- ✅ 페이지네이션 (최대 100개 조회 가능)
- ✅ 역할별 필터링 (user/admin/premium)
- ✅ 상태별 필터링 (active/inactive/suspended/deleted)
- ✅ 이메일/사용자명 검색 (와일드카드 포함)
- ✅ 정렬 (생성일, 이메일, 마지막 로그인)
- ✅ 사용자당 통계 포함 (비디오 수, 지출액)

```python
# 회원 상세 조회
GET /api/v1/admin/users/{user_id}

Response: AdminUserDetailResponse
{
  "id": "uuid",
  "email": "user@example.com",
  "username": "username",
  "role": "user",
  "status": "active",
  "current_credits": 1000,
  "is_email_verified": true,
  "created_at": "2025-12-09T10:00:00Z",
  "updated_at": "2025-12-09T10:00:00Z",
  "last_login_at": "2025-12-08T15:30:00Z",

  # 통계
  "video_generation": {
    "total_count": 5,
    "by_model": {
      "veo-2": 3,
      "veo-1": 2,
      "sora": 0
    },
    "success_count": 4,
    "failed_count": 1,
    "total_credits_spent": 500
  },

  # 결제
  "payment_info": {
    "total_payments": 3,
    "total_amount": 1000.00,
    "last_payment": "2025-12-05T12:00:00Z",
    "average_payment": 333.33
  },

  # 크레딧
  "credit_info": {
    "balance": 1000,
    "reserved": 50,
    "total_earned": 1000,
    "total_spent": 500,
    "total_refunded": 0
  },

  # 최근 활동
  "recent_activities": [
    {
      "type": "video_generated",
      "timestamp": "2025-12-08T15:30:00Z",
      "details": "Generated with veo-2"
    },
    {
      "type": "payment",
      "timestamp": "2025-12-05T12:00:00Z",
      "details": "Paid $99.99 for 1000 credits"
    }
  ]
}
```

**포함 정보**:
- 기본 정보 (이메일, 사용자명, 역할, 상태)
- 크레딧 정보 (잔액, 사용량, 적립액)
- 비디오 생성 통계 (모델별 분석, 성공률)
- 결제 통계 (횟수, 총액, 평균액)
- 최근 활동 로그

```python
# 회원 정보 수정
PATCH /api/v1/admin/users/{user_id}

Request: AdminUserUpdateRequest
{
  "role": "admin",  # "user", "premium", "admin" 중 선택
  "status": "suspended",  # "active", "inactive", "suspended", "deleted"
  "is_email_verified": true,
  "notes": "Suspended due to violation of terms of service"  # 선택사항
}

Response: AdminUserDetailResponse
```

**수정 가능 항목**:
- 역할 (user → admin, premium → user 등)
- 상태 (active ↔ suspended ↔ deleted)
- 이메일 인증 여부
- 관리자 노트 추가

```python
# 회원 삭제 (소프트 삭제)
DELETE /api/v1/admin/users/{user_id}

Query Parameters:
  - reason: str | None ("user_request", "policy_violation", "other")

Response: StatusResponse
{
  "success": true,
  "message": "User deleted successfully",
  "deleted_user_id": "uuid"
}
```

**주의사항**:
- 소프트 삭제 (실제 삭제 X, status = deleted)
- 이유 기록 (감사 로그)
- 관련 데이터 (비디오, 거래) 유지

---

### 1.2 크레딧 관리 (Credit Management)

#### API 엔드포인트

```python
# 크레딧 직접 조정
POST /api/v1/admin/credits/adjust

Request: AdminCreditAdjustmentRequest
{
  "user_id": "uuid",
  "amount": 100,  # 양수(추가) 또는 음수(차감)
  "type": "compensation",  # "compensation", "promotion", "policy_correction", "refund", "other"
  "reason": "Customer compensation for service outage",  # 필수
  "notes": "Email confirmation sent to user"  # 선택사항
}

Response: CreditAdjustmentResponse
{
  "transaction_id": "uuid",
  "user_id": "uuid",
  "previous_balance": 1000,
  "amount": 100,
  "new_balance": 1100,
  "type": "compensation",
  "reason": "Customer compensation for service outage",
  "adjusted_by": "admin_id_uuid",
  "adjusted_at": "2025-12-09T10:30:00Z",
  "recorded_at": "2025-12-09T10:30:00Z"
}
```

**기능**:
- ✅ 크레딧 추가 (amount > 0)
- ✅ 크레딧 차감 (amount < 0)
- ✅ 조정 사유 필수 기입
- ✅ 동시성 제어 (Optimistic Locking)
- ✅ 감사 로그 자동 기록
- ✅ 사용자 알림 옵션

**조정 유형**:
```python
ADJUSTMENT_TYPES = {
    "compensation": "고객 보상 (서비스 장애 등)",
    "promotion": "프로모션 (이벤트 등)",
    "policy_correction": "정책 수정 (오류 정정)",
    "refund": "환불 처리",
    "other": "기타"
}
```

#### 크레딧 조정 검증

```python
# 검증 규칙
1. 최소/최대 조정액: -1,000,000 ~ +10,000,000
2. 음수 조정 시: 잔액 > |amount| (음수 잔액 방지)
3. 동시성: Optimistic Locking (version 확인)
4. 이유 필수: 최소 10자 이상
5. 감사 로그: 자동 생성 (admin_id, reason, timestamp)
```

---

### 1.3 결제 관리 (Payment Management)

#### API 엔드포인트

```python
# 결제 내역 조회
GET /api/v1/admin/payments

Query Parameters:
  - page: int (default=1)
  - page_size: int (default=20, max=100)
  - status: str | None ("pending", "completed", "failed", "refunded", "canceled")
  - user_id: str | None (특정 사용자 결제만)
  - start_date: str | None (ISO 8601, 예: "2025-12-01T00:00:00Z")
  - end_date: str | None (ISO 8601)
  - sort_by: str (default="created_at") ("amount", "created_at", "status")
  - order: str (default="desc")

Response: PaginatedPaymentListResponse
{
  "payments": [
    {
      "id": "uuid",
      "user_id": "uuid",
      "user_email": "user@example.com",
      "amount": 99.99,
      "currency": "USD",
      "credits_amount": 1000,
      "status": "completed",
      "stripe_payment_intent_id": "pi_...",
      "stripe_charge_id": "ch_...",
      "created_at": "2025-12-09T10:00:00Z",
      "completed_at": "2025-12-09T10:05:00Z"
    }
  ],
  "total": 345,
  "statistics": {
    "total_revenue": 34567.89,
    "total_payments": 345,
    "success_count": 320,
    "failed_count": 15,
    "refunded_count": 10,
    "success_rate": 92.75,
    "average_payment": 100.20
  }
}
```

**필터링 기능**:
- ✅ 상태별 (pending, completed, failed, refunded, canceled)
- ✅ 사용자별 (특정 사용자 결제만)
- ✅ 기간별 (start_date ~ end_date)
- ✅ 정렬 (금액, 날짜, 상태)

**통계 포함**:
- 총 수익 (Total Revenue)
- 결제 건수
- 성공률 (Success Rate)
- 평균 결제액

```python
# 결제 환불 처리
POST /api/v1/admin/payments/{payment_id}/refund

Request: AdminPaymentRefundRequest
{
  "reason": "customer_request",  # "customer_request", "technical_issue", "duplicate", "other"
  "notes": "User requested refund due to unsatisfactory service",
  "notify_user": true  # 사용자 이메일 알림
}

Response: PaymentRefundResponse
{
  "refund_id": "uuid",
  "payment_id": "uuid",
  "user_id": "uuid",
  "refund_amount": 99.99,
  "refund_status": "processing",  # "processing", "succeeded", "failed"
  "stripe_refund_id": "re_...",
  "reason": "customer_request",
  "refunded_by": "admin_id_uuid",
  "refunded_at": "2025-12-09T10:30:00Z",
  "user_notified": true
}
```

**환불 프로세스**:
1. 관리자가 환불 이유 선택
2. Stripe API 호출하여 실제 환불 처리
3. 환불 거래 DB에 기록
4. 사용자 신용 복원 (선택사항)
5. 사용자 이메일 알림 (선택사항)
6. 감사 로그 기록

---

### 1.4 감시 & 로깅 (Audit Logging)

#### API 엔드포인트

```python
# 감사 로그 조회
GET /api/v1/admin/audit-logs

Query Parameters:
  - page: int (default=1)
  - page_size: int (default=50)
  - admin_id: str | None (특정 관리자 작업만)
  - action: str | None ("user_updated", "credit_adjusted", "payment_refunded", etc)
  - resource_type: str | None ("user", "credit", "payment", "video")
  - resource_id: str | None (특정 리소스 작업만)
  - start_date: str | None
  - end_date: str | None

Response: PaginatedAuditLogResponse
{
  "logs": [
    {
      "id": "uuid",
      "admin_id": "admin_uuid",
      "admin_email": "admin@example.com",
      "action": "user_updated",
      "resource_type": "user",
      "resource_id": "user_uuid",
      "target_user_email": "user@example.com",
      "changes": {
        "role": {"from": "user", "to": "admin"},
        "status": {"from": "active", "to": "suspended"}
      },
      "reason": "Policy violation detected",
      "ip_address": "192.168.1.1",
      "user_agent": "Mozilla/5.0...",
      "timestamp": "2025-12-09T10:30:00Z"
    }
  ],
  "total": 1234
}
```

**기록 대상**:
- 사용자 수정 (역할, 상태)
- 사용자 삭제
- 크레딧 조정
- 결제 환불
- 시스템 설정 변경

**기록 정보**:
- 작업 관리자 (admin_id, email)
- 작업 유형 (action)
- 대상 리소스 (resource_type, resource_id)
- 변경사항 (before/after)
- 작업 이유
- IP 주소, User Agent
- 작업 시간 (timestamp)

---

### 1.5 시스템 통계 (System Statistics)

#### API 엔드포인트

```python
# 시스템 통계 조회
GET /api/v1/admin/statistics

Query Parameters:
  - period: str (default="month") ("today", "week", "month", "quarter", "year", "all")

Response: SystemStatisticsResponse
{
  "overview": {
    "total_users": 1250,
    "active_users": 890,
    "suspended_users": 45,
    "deleted_users": 25,

    "total_admins": 5,

    "total_credits_issued": 5000000,
    "total_credits_spent": 3500000,
    "total_credits_refunded": 50000
  },

  "revenue": {
    "total_revenue": 125000.00,
    "transaction_count": 345,
    "success_rate": 92.75,
    "average_payment": 362.32,
    "refund_rate": 2.90
  },

  "videos": {
    "total_generated": 5432,
    "by_model": {
      "veo-2": 3000,
      "veo-1": 1500,
      "sora": 932
    },
    "success_rate": 94.5,
    "average_credits_per_video": 87
  },

  "trends": {
    "daily_active_users": [45, 52, 38, ...],  # 지난 30일
    "daily_revenue": [3245.50, 2890.00, ...],  # 지난 30일
    "daily_videos_generated": [120, 145, 98, ...]  # 지난 30일
  },

  "alerts": [
    {
      "type": "high_failure_rate",
      "severity": "warning",
      "message": "Video generation success rate dropped to 87% (target: 95%)",
      "timestamp": "2025-12-09T10:00:00Z"
    }
  ]
}
```

**통계 범주**:
1. **사용자**: 총 수, 활성, 정지, 삭제
2. **수익**: 총액, 건수, 성공률, 환불률
3. **비디오**: 생성 수, 모델별 분석, 성공률
4. **트렌드**: 일일 데이터 (30일 기준)
5. **알림**: 문제 상황 자동 감지

---

## 🔐 Part 2: Admin 권한 체계 (RBAC)

### 2.1 역할 정의

```python
# 역할 (Role) 정의
ROLES = {
    "user": "일반 사용자 (비디오 생성)",
    "premium": "프리미엄 사용자 (제한 해제)",
    "admin": "관리자 (시스템 관리)"
}

# Admin의 세부 권한
ADMIN_PERMISSIONS = {
    # 회원 관리
    "admin:users:list": "사용자 목록 조회",
    "admin:users:detail": "사용자 상세 정보",
    "admin:users:update": "사용자 정보 수정",
    "admin:users:delete": "사용자 삭제",

    # 크레딧 관리
    "admin:credits:adjust": "크레딧 직접 조정",
    "admin:credits:view": "크레딧 거래 내역 조회",

    # 결제 관리
    "admin:payments:list": "결제 내역 조회",
    "admin:payments:refund": "결제 환불",

    # 감시
    "admin:audit:view": "감사 로그 조회",

    # 통계
    "admin:statistics:view": "시스템 통계 조회"
}
```

### 2.2 접근 제어 (Access Control)

```
엔드포인트               필요 역할      권한
─────────────────────────────────────────────────
GET /api/v1/users/me              user       user:profile:read
PUT /api/v1/users/me              user       user:profile:update
GET /api/v1/videos                user       user:videos:list
POST /api/v1/videos/generate      user       user:videos:create
GET /api/v1/credits/balance       user       user:credits:read
POST /api/v1/payments/create      user       user:payments:create

────────────────────────────────────────────────── (관리자 전용)
GET /api/v1/admin/users           admin      admin:users:list
GET /api/v1/admin/users/{id}      admin      admin:users:detail
PATCH /api/v1/admin/users/{id}    admin      admin:users:update
DELETE /api/v1/admin/users/{id}   admin      admin:users:delete
POST /api/v1/admin/credits/adjust admin      admin:credits:adjust
GET /api/v1/admin/payments        admin      admin:payments:list
POST /api/v1/admin/payments/{id}/refund  admin  admin:payments:refund
GET /api/v1/admin/audit-logs      admin      admin:audit:view
GET /api/v1/admin/statistics      admin      admin:statistics:view
```

### 2.3 인증 메커니즘

```python
# JWT 토큰 구조
{
  "user_id": "uuid",
  "role": "admin",  # "user" | "premium" | "admin"
  "email": "admin@example.com",
  "permissions": ["admin:users:list", "admin:credits:adjust", ...],
  "exp": 1702200600,  # 15분 유효
  "iat": 1702199700
}

# 토큰 검증 플로우
1. Bearer 토큰 추출
2. JWT 서명 검증 (HS256)
3. 만료 시간 확인
4. 토큰에서 user_id, role 추출
5. 데이터베이스에서 사용자 조회
6. role == "admin" 확인 → 403 Forbidden 반환 (아니면)
7. 필요시 특정 권한 확인
```

### 2.4 Rate Limiting

```python
# Admin API Rate Limiting
RATE_LIMITS = {
    "general_api": "100 requests/min",
    "admin_api": "50 requests/min",  # 더 엄격
    "payment_api": "20 requests/min"  # 가장 엄격
}

# 초과 시 응답
HTTP 429 Too Many Requests
{
  "error": "RATE_LIMIT_EXCEEDED",
  "message": "Too many requests. Please try again later.",
  "retry_after": 60  # 초
}
```

---

## 🛠️ Part 3: 미구현된 부분 상세 분석

### 3.1 백엔드 구현 미구현

#### 3.1.1 데이터베이스 모델 (Models)

**필요한 모델들** (Admin 관련):

```python
# 1. User 모델 (기존 모델 확장)
class User(Base):
    __tablename__ = "users"

    id: UUID = Column(UUID, primary_key=True)
    email: str = Column(String(254), unique=True, index=True)
    username: str = Column(String(32), unique=True)
    password_hash: str = Column(String(255))

    # 기본 정보
    role: str = Column(String(20), default="user")  # user, premium, admin
    status: str = Column(String(20), default="active")  # active, inactive, suspended, deleted
    is_email_verified: bool = Column(Boolean, default=False)

    # 신용
    current_credits: int = Column(Integer, default=0)

    # 시간
    created_at: datetime = Column(DateTime, default=datetime.utcnow)
    updated_at: datetime = Column(DateTime, onupdate=datetime.utcnow)
    last_login_at: datetime | None = Column(DateTime, nullable=True)

    # 관계
    credit_transactions: list[CreditTransaction] = relationship("CreditTransaction")
    audit_logs: list[AuditLog] = relationship("AuditLog")
```

**상태 전환**:
```python
         ┌─────────────┐
         │   active    │
         └──────┬──────┘
                │
         ┌──────▼──────┐
    ┌────│ suspended   │◄──┐
    │    └──────┬──────┘   │
    │           │          │
    │    ┌──────▼──────┐   │
    └───►│  deleted    │   │
         └─────────────┘   │
              (소프트)      │
                           │
                    (복구 불가)
```

```python
# 2. AuditLog 모델 (관리자 작업 기록)
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: UUID = Column(UUID, primary_key=True, default=uuid4)

    # 작업 관리자
    admin_id: UUID = Column(UUID, ForeignKey("users.id"))

    # 작업 정보
    action: str = Column(String(50))  # user_updated, credit_adjusted, payment_refunded
    resource_type: str = Column(String(30))  # user, credit, payment, video
    resource_id: UUID = Column(UUID, nullable=True)

    # 대상 사용자
    target_user_id: UUID = Column(UUID, ForeignKey("users.id"), nullable=True)

    # 변경사항
    changes: dict = Column(JSON)  # {"role": {"from": "user", "to": "admin"}}

    # 상세
    reason: str = Column(String(500), nullable=True)
    ip_address: str = Column(String(45), nullable=True)  # IPv4/IPv6
    user_agent: str = Column(String(255), nullable=True)

    # 시간
    created_at: datetime = Column(DateTime, default=datetime.utcnow)

    # 인덱스
    __table_args__ = (
        Index("idx_admin_id", "admin_id"),
        Index("idx_action", "action"),
        Index("idx_resource", "resource_type", "resource_id"),
        Index("idx_created_at", "created_at"),
    )
```

```python
# 3. AdminSession 모델 (관리자 세션 추적)
class AdminSession(Base):
    __tablename__ = "admin_sessions"

    id: UUID = Column(UUID, primary_key=True, default=uuid4)

    # 관리자
    admin_id: UUID = Column(UUID, ForeignKey("users.id"))

    # 세션 정보
    session_token: str = Column(String(500), unique=True)
    ip_address: str = Column(String(45))
    user_agent: str = Column(String(255))

    # 시간
    created_at: datetime = Column(DateTime, default=datetime.utcnow)
    expires_at: datetime = Column(DateTime)
    last_activity_at: datetime = Column(DateTime, default=datetime.utcnow)

    # 종료
    ended_at: datetime | None = Column(DateTime, nullable=True)
    end_reason: str | None = Column(String(50))  # logout, expired, manual_kill
```

#### 3.1.2 Pydantic 스키마 (Schemas)

**필요한 Admin 요청 스키마**:

```python
# 1. 회원 관리 스키마
class AdminUserListRequest(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    role: str | None = None  # "user", "premium", "admin"
    status: str | None = None  # "active", "inactive", "suspended", "deleted"
    search: str | None = Field(default=None, max_length=100)  # 이메일/사용자명
    sort_by: str = Field(default="created_at")
    order: str = Field(default="desc")

class AdminUserUpdateRequest(BaseModel):
    role: str | None = None  # "user", "premium", "admin"
    status: str | None = None  # "active", "suspended", "deleted"
    is_email_verified: bool | None = None
    notes: str | None = Field(default=None, max_length=500)

# 2. 크레딧 조정 스키마
class AdminCreditAdjustmentRequest(BaseModel):
    user_id: UUID
    amount: int = Field(...)  # 양수 또는 음수
    type: str  # "compensation", "promotion", "policy_correction", "refund", "other"
    reason: str = Field(..., min_length=10, max_length=500)
    notes: str | None = Field(default=None, max_length=500)
    notify_user: bool = Field(default=True)

# 3. 결제 환불 스키마
class AdminPaymentRefundRequest(BaseModel):
    reason: str  # "customer_request", "technical_issue", "duplicate", "other"
    notes: str | None = Field(default=None, max_length=500)
    notify_user: bool = Field(default=True)

# 4. 감시 로그 조회 스키마
class AdminAuditLogListRequest(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=200)
    admin_id: UUID | None = None
    action: str | None = None
    resource_type: str | None = None  # "user", "credit", "payment"
    resource_id: UUID | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
```

**필요한 Admin 응답 스키마**:

```python
# 1. 회원 목록 응답
class AdminUserResponse(BaseModel):
    id: UUID
    email: EmailStr
    username: str
    role: str
    status: str
    current_credits: int
    is_email_verified: bool
    created_at: datetime
    last_login_at: datetime | None
    video_count: int
    total_spent: float
    total_paid: float

    class Config:
        from_attributes = True

class AdminUserListResponse(BaseModel):
    users: list[AdminUserResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

# 2. 회원 상세 응답
class AdminUserDetailResponse(AdminUserResponse):
    updated_at: datetime

    # 통계
    video_generation: dict  # {total_count, by_model, success_count, ...}
    payment_info: dict  # {total_payments, total_amount, ...}
    credit_info: dict  # {balance, reserved, total_earned, ...}
    recent_activities: list[dict]

# 3. 크레딧 조정 응답
class CreditAdjustmentResponse(BaseModel):
    transaction_id: UUID
    user_id: UUID
    previous_balance: int
    amount: int
    new_balance: int
    type: str
    reason: str
    adjusted_by: UUID  # admin_id
    adjusted_at: datetime

    class Config:
        from_attributes = True

# 4. 환불 응답
class PaymentRefundResponse(BaseModel):
    refund_id: UUID
    payment_id: UUID
    user_id: UUID
    refund_amount: Decimal
    refund_status: str  # "processing", "succeeded", "failed"
    stripe_refund_id: str | None
    reason: str
    refunded_by: UUID
    refunded_at: datetime
    user_notified: bool

    class Config:
        from_attributes = True

# 5. 감시 로그 응답
class AuditLogResponse(BaseModel):
    id: UUID
    admin_id: UUID
    admin_email: str
    action: str
    resource_type: str
    resource_id: UUID | None
    target_user_email: str | None
    changes: dict
    reason: str | None
    ip_address: str | None
    user_agent: str | None
    timestamp: datetime

    class Config:
        from_attributes = True

class AuditLogListResponse(BaseModel):
    logs: list[AuditLogResponse]
    total: int
    page: int
    page_size: int
```

#### 3.1.3 비즈니스 로직 서비스 (Services)

**AdminService 구현 필요** (~300줄):

```python
class AdminService:
    """관리자 기능 비즈니스 로직"""

    # 1. 회원 관리
    async def list_users(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        role: str | None = None,
        status: str | None = None,
        search: str | None = None,
        sort_by: str = "created_at",
        order: str = "desc"
    ) -> AdminUserListResponse:
        """사용자 목록 조회 (필터링, 정렬, 페이지네이션)"""
        # SELECT ... WHERE role=? AND status LIKE ?
        # ORDER BY ... ASC/DESC
        # LIMIT ? OFFSET ?

    async def get_user_details(
        db: AsyncSession,
        user_id: UUID
    ) -> AdminUserDetailResponse:
        """사용자 상세 정보 조회"""
        # SELECT user, credit, payments, videos
        # 통계 계산: 비디오 수, 지출액, 성공률 등

    async def update_user(
        db: AsyncSession,
        user_id: UUID,
        updates: AdminUserUpdateRequest,
        admin_id: UUID
    ) -> User:
        """사용자 정보 수정 (역할, 상태)"""
        # 변경사항 기록
        # AuditLog 생성

    async def delete_user(
        db: AsyncSession,
        user_id: UUID,
        reason: str | None,
        admin_id: UUID
    ) -> None:
        """사용자 삭제 (소프트 삭제)"""
        # status = "deleted"
        # AuditLog 생성

    # 2. 크레딧 관리
    async def adjust_credit(
        db: AsyncSession,
        user_id: UUID,
        amount: int,
        type: str,
        reason: str,
        admin_id: UUID,
        notify_user: bool = True
    ) -> CreditAdjustmentResponse:
        """크레딧 직접 조정"""
        # Optimistic Locking으로 동시성 제어
        # CreditTransaction 생성
        # AuditLog 생성
        # 이메일 알림 (선택사항)

    # 3. 결제 관리
    async def list_payments(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        user_id: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        sort_by: str = "created_at",
        order: str = "desc"
    ) -> PaginatedPaymentListResponse:
        """결제 내역 조회 (필터링, 통계 포함)"""
        # 필터링 적용
        # 통계 계산: total_revenue, success_rate, etc.

    async def refund_payment(
        db: AsyncSession,
        payment_id: UUID,
        reason: str,
        notes: str | None,
        notify_user: bool,
        admin_id: UUID
    ) -> PaymentRefundResponse:
        """결제 환불 처리"""
        # Stripe API 호출 (실제 환불)
        # PaymentTransaction 생성
        # 신용 복원 (선택사항)
        # AuditLog 생성
        # 이메일 알림 (선택사항)

    # 4. 감시
    async def get_audit_logs(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 50,
        admin_id: UUID | None = None,
        action: str | None = None,
        resource_type: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None
    ) -> AuditLogListResponse:
        """감시 로그 조회"""
        # 필터링 적용
        # 페이지네이션

    async def create_audit_log(
        db: AsyncSession,
        admin_id: UUID,
        action: str,
        resource_type: str,
        resource_id: UUID | None,
        target_user_id: UUID | None,
        changes: dict,
        reason: str | None,
        ip_address: str | None,
        user_agent: str | None
    ) -> AuditLog:
        """감시 로그 기록 (내부용)"""

    # 5. 통계
    async def get_system_statistics(
        db: AsyncSession,
        period: str = "month"
    ) -> SystemStatisticsResponse:
        """시스템 통계 조회"""
        # 사용자 통계
        # 수익 통계
        # 비디오 생성 통계
        # 트렌드 데이터
        # 경고 (이상 상황 감지)
```

#### 3.1.4 API 라우터 (API Routes)

**app/api/v1/admin.py** 생성 필요 (~400줄):

```python
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.dependencies import get_current_admin, get_db
from app.core.database import get_db
from app.schemas import AdminUserListRequest, AdminUserUpdateRequest, ...
from app.services import AdminService

router = APIRouter(prefix="/admin", tags=["Admin"])
admin_service = AdminService()

# 1. 회원 관리
@router.get("/users", response_model=AdminUserListResponse)
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    role: str | None = None,
    status: str | None = None,
    search: str | None = Query(None, max_length=100),
    sort_by: str = "created_at",
    order: str = "desc",
    current_admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> AdminUserListResponse:
    """사용자 목록 조회"""
    return await admin_service.list_users(
        db=db,
        page=page,
        page_size=page_size,
        role=role,
        status=status,
        search=search,
        sort_by=sort_by,
        order=order
    )

@router.get("/users/{user_id}", response_model=AdminUserDetailResponse)
async def get_user_detail(
    user_id: UUID,
    current_admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> AdminUserDetailResponse:
    """사용자 상세 정보"""
    return await admin_service.get_user_details(db=db, user_id=user_id)

@router.patch("/users/{user_id}", response_model=AdminUserDetailResponse)
async def update_user(
    user_id: UUID,
    request: AdminUserUpdateRequest,
    current_admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> AdminUserDetailResponse:
    """사용자 정보 수정"""
    updated_user = await admin_service.update_user(
        db=db,
        user_id=user_id,
        updates=request,
        admin_id=current_admin["user_id"]
    )
    return await admin_service.get_user_details(db=db, user_id=updated_user.id)

@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    reason: str | None = None,
    current_admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> None:
    """사용자 삭제 (소프트 삭제)"""
    await admin_service.delete_user(
        db=db,
        user_id=user_id,
        reason=reason,
        admin_id=current_admin["user_id"]
    )

# 2. 크레딧 관리
@router.post("/credits/adjust", response_model=CreditAdjustmentResponse)
async def adjust_credit(
    request: AdminCreditAdjustmentRequest,
    current_admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> CreditAdjustmentResponse:
    """크레딧 직접 조정"""
    return await admin_service.adjust_credit(
        db=db,
        user_id=request.user_id,
        amount=request.amount,
        type=request.type,
        reason=request.reason,
        admin_id=current_admin["user_id"],
        notify_user=request.notify_user
    )

# 3. 결제 관리
@router.get("/payments", response_model=PaginatedPaymentListResponse)
async def list_payments(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str | None = None,
    user_id: UUID | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    sort_by: str = "created_at",
    order: str = "desc",
    current_admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> PaginatedPaymentListResponse:
    """결제 내역 조회"""
    return await admin_service.list_payments(
        db=db,
        page=page,
        page_size=page_size,
        status=status,
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        sort_by=sort_by,
        order=order
    )

@router.post("/payments/{payment_id}/refund", response_model=PaymentRefundResponse)
async def refund_payment(
    payment_id: UUID,
    request: AdminPaymentRefundRequest,
    current_admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> PaymentRefundResponse:
    """결제 환불"""
    return await admin_service.refund_payment(
        db=db,
        payment_id=payment_id,
        reason=request.reason,
        notes=request.notes,
        notify_user=request.notify_user,
        admin_id=current_admin["user_id"]
    )

# 4. 감시
@router.get("/audit-logs", response_model=AuditLogListResponse)
async def get_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    admin_id: UUID | None = None,
    action: str | None = None,
    resource_type: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    current_admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> AuditLogListResponse:
    """감시 로그 조회"""
    return await admin_service.get_audit_logs(
        db=db,
        page=page,
        page_size=page_size,
        admin_id=admin_id,
        action=action,
        resource_type=resource_type,
        start_date=start_date,
        end_date=end_date
    )

# 5. 통계
@router.get("/statistics", response_model=SystemStatisticsResponse)
async def get_statistics(
    period: str = Query("month"),
    current_admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> SystemStatisticsResponse:
    """시스템 통계"""
    return await admin_service.get_system_statistics(db=db, period=period)
```

### 3.2 프론트엔드 구현 미구현

#### 3.2.1 프로젝트 구조

```
frontend/
├── src/
│   ├── pages/
│   │   ├── admin/
│   │   │   ├── layout.tsx                    # Admin 레이아웃
│   │   │   ├── dashboard.tsx                 # 대시보드
│   │   │   ├── users/
│   │   │   │   ├── page.tsx                  # 회원 목록
│   │   │   │   ├── [id]/
│   │   │   │   │   └── page.tsx              # 회원 상세
│   │   │   │   └── components/
│   │   │   │       ├── UserTable.tsx         # 회원 테이블
│   │   │   │       ├── UserDetailModal.tsx   # 상세 모달
│   │   │   │       └── UserFilterBar.tsx     # 필터/검색
│   │   │   ├── credits/
│   │   │   │   ├── page.tsx                  # 크레딧 관리
│   │   │   │   └── components/
│   │   │   │       └── CreditAdjustForm.tsx  # 조정 폼
│   │   │   ├── payments/
│   │   │   │   ├── page.tsx                  # 결제 내역
│   │   │   │   └── components/
│   │   │   │       ├── PaymentTable.tsx      # 결제 테이블
│   │   │   │       └── RefundModal.tsx       # 환불 모달
│   │   │   ├── audit-logs/
│   │   │   │   └── page.tsx                  # 감시 로그
│   │   │   └── settings/
│   │   │       └── page.tsx                  # 설정 (향후)
│   │   └── auth/
│   │       ├── login.tsx                     # 로그인
│   │       └── register.tsx                  # 회원가입
│   │
│   ├── components/
│   │   ├── layout/
│   │   │   ├── AdminNavbar.tsx               # 상단 네비게이션
│   │   │   ├── AdminSidebar.tsx              # 좌측 사이드바
│   │   │   └── AdminLayout.tsx               # 전체 레이아웃
│   │   ├── admin/
│   │   │   ├── UserTable.tsx                 # 회원 테이블
│   │   │   ├── CreditForm.tsx                # 크레딧 조정 폼
│   │   │   ├── PaymentTable.tsx              # 결제 테이블
│   │   │   ├── RefundModal.tsx               # 환불 처리 모달
│   │   │   ├── AuditLogTable.tsx             # 감시 로그 테이블
│   │   │   └── StatisticsChart.tsx           # 통계 차트
│   │   └── common/
│   │       ├── Button.tsx                    # 버튼 (shadcn/ui)
│   │       ├── Input.tsx                     # 입력 (shadcn/ui)
│   │       ├── Select.tsx                    # 선택 (shadcn/ui)
│   │       ├── Modal.tsx                     # 모달 (shadcn/ui)
│   │       ├── Pagination.tsx                # 페이지네이션
│   │       └── Alert.tsx                     # 알림 (shadcn/ui)
│   │
│   ├── hooks/
│   │   ├── useAdminAuth.ts                   # Admin 인증 훅
│   │   ├── useUsers.ts                       # 회원 조회 훅
│   │   ├── useCredits.ts                     # 크레딧 조회 훅
│   │   ├── usePayments.ts                    # 결제 조회 훅
│   │   └── useStatistics.ts                  # 통계 조회 훅
│   │
│   ├── lib/
│   │   ├── api.ts                            # API 클라이언트
│   │   ├── auth.ts                           # 인증 관련
│   │   └── utils.ts                          # 유틸 함수
│   │
│   ├── types/
│   │   ├── admin.ts                          # Admin 타입
│   │   ├── api.ts                            # API 응답 타입
│   │   └── common.ts                         # 공통 타입
│   │
│   ├── stores/
│   │   └── auth.ts                           # Zustand 상태 관리
│   │
│   └── styles/
│       ├── globals.css                       # 전역 스타일
│       └── admin.css                         # Admin 스타일

├── package.json
├── tsconfig.json
└── next.config.js
```

#### 3.2.2 주요 페이지 및 컴포넌트

**1. Admin Dashboard (admin/dashboard.tsx)**

```typescript
// 대시보드 페이지
//
// 표시 내용:
// 1. 상단 KPI 카드
//    - 총 사용자 수
//    - 활성 사용자 (오늘)
//    - 총 수익 (이달)
//    - 생성된 비디오 수 (이달)
//
// 2. 차트
//    - 일일 활성 사용자 트렌드 (30일)
//    - 일일 수익 트렌드 (30일)
//    - 모델별 비디오 생성 비율
//    - 결제 상태별 분포
//
// 3. 최근 활동
//    - 최근 회원가입
//    - 최근 결제
//    - 최근 관리자 작업
//
// 4. 경고 (Alerts)
//    - 비디오 생성 실패율 상승
//    - 결제 실패 증가
//    - 비정상 거래 감지 등
```

**2. 회원 관리 페이지 (admin/users/page.tsx)**

```typescript
// 회원 목록 페이지
//
// 기능:
// 1. 필터/검색
//    - 역할별 필터 (user, premium, admin)
//    - 상태별 필터 (active, suspended, deleted)
//    - 이메일/사용자명 검색
//
// 2. 테이블
//    - 회원 목록 (페이지네이션)
//    - 각 행에 작업 버튼 (상세, 수정, 삭제)
//
// 3. 모달
//    - 회원 상세 정보
//    - 역할/상태 수정
//    - 삭제 확인
//
// 4. 통계
//    - 총 회원 수
//    - 역할별 분포
//    - 상태별 분포
```

**3. 크레딧 관리 페이지 (admin/credits/page.tsx)**

```typescript
// 크레딧 관리 페이지
//
// 기능:
// 1. 사용자 검색
//    - 사용자명/이메일로 검색
//
// 2. 크레딧 조정 폼
//    - 사용자 선택
//    - 조정액 입력 (양수/음수)
//    - 조정 유형 선택 (compensation, promotion, etc)
//    - 조정 사유 입력 (필수)
//
// 3. 거래 내역
//    - 최근 크레딧 거래
//    - 조정자, 조정 사유, 조정액
//
// 4. 통계
//    - 총 발급 크레딧
//    - 총 사용 크레딧
//    - 총 환불 크레딧
```

**4. 결제 관리 페이지 (admin/payments/page.tsx)**

```typescript
// 결제 내역 페이지
//
// 기능:
// 1. 필터/검색
//    - 상태별 필터 (completed, failed, refunded, etc)
//    - 기간별 필터 (from ~ to)
//    - 사용자 검색
//
// 2. 결제 테이블
//    - 결제 목록 (페이지네이션)
//    - 사용자, 금액, 상태, 날짜
//    - 환불 버튼
//
// 3. 환불 모달
//    - 환불 사유 선택
//    - 추가 노트
//    - 사용자 알림 옵션
//
// 4. 통계
//    - 총 수익
//    - 성공률
//    - 환불률
//    - 평균 결제액
```

#### 3.2.3 API 클라이언트 (lib/api.ts)

```typescript
// Admin API 클라이언트
//
// 메서드:
// - listUsers(filters) → 회원 목록
// - getUserDetail(id) → 회원 상세
// - updateUser(id, data) → 회원 수정
// - deleteUser(id, reason) → 회원 삭제
// - adjustCredit(data) → 크레딧 조정
// - listPayments(filters) → 결제 목록
// - refundPayment(id, data) → 결제 환불
// - getAuditLogs(filters) → 감시 로그
// - getStatistics(period) → 통계
```

### 3.3 테스트 미구현

#### 3.3.1 필요한 테스트

```python
# Admin API 테스트 (17개)

# 회원 관리 (5개)
- test_admin_list_users_success
- test_admin_list_users_with_filters
- test_admin_get_user_detail
- test_admin_update_user
- test_admin_delete_user

# 크레딧 관리 (3개)
- test_admin_adjust_credit_add
- test_admin_adjust_credit_deduct
- test_admin_adjust_credit_insufficient_balance

# 결제 관리 (4개)
- test_admin_list_payments
- test_admin_refund_payment_success
- test_admin_refund_payment_already_refunded
- test_admin_refund_payment_stripe_failure

# 권한 검증 (3개)
- test_admin_api_requires_admin_role
- test_admin_api_rejects_user_role
- test_admin_api_rejects_unauthenticated

# 감시 로그 (2개)
- test_admin_action_recorded_in_audit_log
- test_admin_audit_log_query

# E2E (4개)
- test_admin_workflow_user_management
- test_admin_workflow_credit_adjustment
- test_admin_workflow_payment_refund
- test_admin_workflow_statistics_dashboard
```

---

## 📋 Part 4: Admin 사이트 구현 계획

### 4.1 구현 로드맵

#### Phase 1: 백엔드 데이터 계층 (1주)
```
1. Models 구현
   - User, AuditLog, AdminSession 확장
   - 인덱스, 제약조건 정의

2. Migrations 작성
   - Alembic SQL 작성
   - 테이블 생성, 인덱스 추가

3. 테스트
   - 모델 저장/조회 테스트
   - 인덱스 성능 검증
```

#### Phase 2: 백엔드 비즈니스 로직 (1.5주)
```
1. AdminService 구현
   - 회원 관리 메서드
   - 크레딧 관리 메서드
   - 결제 관리 메서드
   - 감시 로그 메서드
   - 통계 메서드

2. Schemas 구현
   - 요청 스키마 (30개)
   - 응답 스키마 (30개)

3. 테스트
   - Unit tests (10개)
   - Integration tests (7개)
```

#### Phase 3: API 라우터 (1주)
```
1. admin.py 라우터
   - 회원 관리 엔드포인트 (4개)
   - 크레딧 관리 엔드포인트 (1개)
   - 결제 관리 엔드포인트 (2개)
   - 감시 로그 엔드포인트 (1개)
   - 통계 엔드포인트 (1개)

2. 검증 & 문서
   - 입력 검증
   - API 문서 자동 생성 (Swagger)

3. 테스트
   - E2E tests (4개)
```

#### Phase 4: 프론트엔드 (2주)
```
1. 기초 설정
   - Next.js 프로젝트 생성
   - shadcn/ui 설치
   - 레이아웃 구성

2. 페이지 구현
   - Dashboard (1일)
   - 회원 관리 (2일)
   - 크레딧 관리 (1일)
   - 결제 관리 (1일)
   - 감시 로그 (0.5일)

3. 컴포넌트
   - 테이블 (UserTable, PaymentTable, etc)
   - 폼 (CreditForm, FilterBar)
   - 모달 (DetailModal, RefundModal)
   - 차트 (Recharts)

4. 테스트
   - Component tests
   - E2E tests (Playwright)
```

#### Phase 5: 통합 & 배포 (1주)
```
1. 통합 테스트
   - 전체 워크플로우
   - 백엔드-프론트엔드 통합

2. 보안 검증
   - RBAC 확인
   - JWT 검증
   - CORS 설정

3. 성능 최적화
   - 쿼리 최적화 (인덱스)
   - 캐싱 추가
   - API 레이트 제한

4. 배포
   - Docker 이미지 작성
   - CI/CD 파이프라인
   - 모니터링 설정
```

### 4.2 예상 일정

| Phase | 작업 | 예상 기간 |
|-------|------|---------|
| 1 | 데이터 계층 | 1주 |
| 2 | 비즈니스 로직 | 1.5주 |
| 3 | API 라우터 | 1주 |
| 4 | 프론트엔드 | 2주 |
| 5 | 통합 & 배포 | 1주 |
| **총** | | **6.5주** |

---

## 📚 Part 5: 관련 문서 위치

### 참고 가능한 완성된 문서

| 문서 | 파일 경로 | 내용 | 상태 |
|------|----------|------|------|
| **API 명세** | docs/reports/design_phase/api-contract-designer_api_spec.md | Admin API 6개 라우터, 전체 엔드포인트 | ✅ |
| **보안 설계** | docs/reports/design_phase/security-guardian_security_design.md | RBAC, JWT, 권한 검증 | ✅ |
| **구현 가이드** | docs/reports/contract_spec_author_implementation_guide.md | 상세 구현 지침 | ✅ |
| **테스트 명세** | docs/reports/implementation_phase/detailed_test_specifications.md | 17개 테스트 항목 | ✅ |
| **테스트 전략** | docs/reports/implementation_phase/test_coverage_strategy.md | 80% 커버리지 목표 | ✅ |
| **현황 분석** | docs/reports/VEO_SERVER_DEVELOPMENT_STATUS_REPORT.md | 전체 현황 (Admin 포함) | ✅ |
| **프로젝트 아키텍처** | docs/reports/PROJECT_ARCHITECTURE_AND_STATUS.md | 전체 구조 및 미구현 부분 | ✅ |
| **마스터 아카이브** | docs/PROJECT_EXECUTION_MASTER_ARCHIVE.md | 실행 계획 및 요약 | ✅ |

---

## 🏁 Part 6: 결론

### Admin 사이트 현황 요약

#### ✅ 완성된 부분
- **설계**: API 명세, 보안 정책, 구현 가이드 (100%)
- **기초 인프라**: JWT 인증, 권한 검증, 예외 처리 (100%)
- **테스트 계획**: 17개 테스트 항목, 80% 커버리지 목표 (100%)

#### ⚠️ 미구현된 부분
- **백엔드**: Models, Schemas, Services, API Routes (0%)
- **프론트엔드**: 모든 페이지, 컴포넌트, 상태 관리 (0%)
- **테스트**: 모든 테스트 (0%)

### 개발 우선순위

🔴 **CRITICAL**:
1. User 모델 확장 (role, status 필드)
2. AuditLog 모델 (감시)
3. AdminService (5가지 기능)
4. admin.py 라우터 (9개 엔드포인트)

🟡 **HIGH**:
5. Admin 프론트엔드 (5개 페이지)
6. 테스트 (17개)

### 핵심 특징

✅ **강력한 권한 제어**
- RBAC 기반 (user, premium, admin)
- JWT 토큰 검증
- 에러 처리 완벽

✅ **완벽한 감시 시스템**
- 모든 관리자 작업 기록
- 변경사항 추적 (before/after)
- IP, User Agent 기록

✅ **안전한 금융 거래**
- Optimistic Locking (동시성 제어)
- 감사 로그
- Stripe 환불 통합

✅ **직관적인 대시보드**
- 실시간 통계
- 트렌드 차트
- 경고 시스템

---

**작성일**: 2025-12-09
**분석 깊이**: 매우 상세 (Very Thorough)
**구현 난이도**: 중상 (Medium-High)
**예상 개발 기간**: 6.5주
**최종 평가**: **기획 완벽, 구현 필요, 가능성 높음**
