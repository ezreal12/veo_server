# Veo Server 데이터베이스 설계 문서

## 📋 Executive Summary

Google Veo, OpenAI Sora 등 비디오 생성 API를 연동한 RESTful API 서버의 PostgreSQL 기반 데이터베이스 설계입니다.

**설계 원칙:**
- 단순성: 복잡한 정규화보다 명확한 구조 우선
- ACID 보장: 트랜잭션 무결성 필수
- 확장성: 신규 AI 모델 추가 시 유연한 구조
- 보안: PII 암호화, 감사 로그, 역할 기반 접근 제어

---

## 🗄️ 데이터베이스 구조 개요

### 핵심 도메인
1. **사용자 관리** - Users, UserRoles
2. **크레딧 시스템** - Credits, Transactions
3. **결제 관리** - Payments, PaymentMethods
4. **비디오 생성** - VideoJobs, JobStatus
5. **AI 모델 관리** - ApiModels, ModelPricing
6. **감시/감사** - AuditLogs, SystemLogs

---

## 📊 테이블 상세 정의

### 1. Users (사용자)

**목적:** 회원 정보 및 인증 관리

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    username VARCHAR(100) NOT NULL UNIQUE,
    role VARCHAR(20) NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    full_name VARCHAR(255),
    phone VARCHAR(20),
    
    -- 계정 상태
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'deleted')),
    email_verified BOOLEAN DEFAULT FALSE,
    email_verified_at TIMESTAMPTZ,
    
    -- 메타데이터
    last_login_at TIMESTAMPTZ,
    last_login_ip VARCHAR(45),
    login_count INT DEFAULT 0,
    
    -- 타임스탐프
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,
    
    CONSTRAINT users_role_check CHECK (role IN ('user', 'admin')),
    CONSTRAINT users_status_check CHECK (status IN ('active', 'suspended', 'deleted'))
);

-- 인덱스
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_status ON users(status) WHERE status != 'deleted';
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_created_at ON users(created_at DESC);
```

**필드 설명:**
- `id`: UUID 기본키 (보안 및 확장성)
- `password_hash`: bcrypt 해시 (평문 저장 절대 금지)
- `role`: 역할 (user/admin) - 접근 제어용
- `status`: 계정 상태 (active/suspended/deleted)
- `email_verified_at`: 이메일 인증 여부 추적
- `deleted_at`: 소프트 삭제 (데이터 보존)

**인덱스 전략:**
- `email`, `username`: 빈번한 조회 (로그인)
- `status`: active 계정만 조회할 때 성능 향상
- `created_at`: 시간순 정렬 쿼리 최적화

---

### 2. UserRoles (사용자 권한)

**목적:** 세분화된 권한 관리 (향후 확장성)

```sql
CREATE TABLE user_roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_name VARCHAR(50) NOT NULL,
    granted_at TIMESTAMPTZ DEFAULT NOW(),
    granted_by UUID REFERENCES users(id) ON DELETE SET NULL,
    
    UNIQUE(user_id, role_name),
    CONSTRAINT fk_user_roles_user FOREIGN KEY (user_id) 
        REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX idx_user_roles_user_id ON user_roles(user_id);
CREATE INDEX idx_user_roles_role_name ON user_roles(role_name);
```

**비고:** 초기 단계에서는 users.role로 충분하나, 향후 다중 역할 필요 시 확장 가능

---

### 3. Credits (크레딧 잔액)

**목적:** 사용자별 크레딧 잔액 관리 (원자적 업데이트)

```sql
CREATE TABLE credits (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    
    -- 크레딧 잔액 (센트 단위로 저장하여 정수 연산)
    total_balance BIGINT NOT NULL DEFAULT 0 CHECK (total_balance >= 0),
    available_balance BIGINT NOT NULL DEFAULT 0 CHECK (available_balance >= 0),
    reserved_balance BIGINT NOT NULL DEFAULT 0 CHECK (reserved_balance >= 0),
    
    -- 누적 통계
    total_purchased BIGINT NOT NULL DEFAULT 0,
    total_used BIGINT NOT NULL DEFAULT 0,
    total_refunded BIGINT NOT NULL DEFAULT 0,
    
    -- 타임스탐프
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_transaction_at TIMESTAMPTZ,
    
    CONSTRAINT fk_credits_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT credits_balance_check CHECK (total_balance = available_balance + reserved_balance)
);

-- 인덱스
CREATE INDEX idx_credits_user_id ON credits(user_id);
CREATE INDEX idx_credits_available_balance ON credits(available_balance) 
    WHERE available_balance > 0;
```

**설계 포인트:**
- `total_balance = available_balance + reserved_balance`: 크레딧 일관성 보증
- 센트 단위 저장 (부동소수점 연산 오류 방지)
- UNIQUE(user_id): 사용자당 1개 레코드만 존재 → 동시성 제어 용이

---

### 4. Transactions (거래 내역)

**목적:** 모든 크레딧 변동 추적 (감시 및 규정 준수)

```sql
CREATE TABLE transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- 거래 유형
    transaction_type VARCHAR(50) NOT NULL CHECK (transaction_type IN (
        'purchase', 'use', 'refund', 'adjustment', 'expiration'
    )),
    
    -- 금액
    amount BIGINT NOT NULL CHECK (amount > 0),
    previous_balance BIGINT NOT NULL,
    new_balance BIGINT NOT NULL,
    
    -- 참조 정보
    reference_id VARCHAR(255),  -- payment_id, job_id 등
    reference_type VARCHAR(50),  -- 'payment', 'video_job', 'admin_adjustment' 등
    
    -- 설명
    description TEXT,
    metadata JSONB,  -- 추가 정보 저장 (유연성)
    
    -- 타임스탐프
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    CONSTRAINT fk_transactions_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
);

-- 인덱스
CREATE INDEX idx_transactions_user_id ON transactions(user_id);
CREATE INDEX idx_transactions_created_at ON transactions(created_at DESC);
CREATE INDEX idx_transactions_type ON transactions(transaction_type);
CREATE INDEX idx_transactions_reference ON transactions(reference_type, reference_id);
```

**불변성 (Immutable Audit Log):**
- 거래 레코드는 생성 후 수정/삭제 불가
- `amount`, `previous_balance`, `new_balance` 검증으로 무결성 보증

---

### 5. Payments (결제 정보)

**목적:** 외부 결제 시스템 통합 (결제 게이트웨이)

```sql
CREATE TABLE payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- 결제 기본 정보
    amount_cents BIGINT NOT NULL CHECK (amount_cents > 0),
    currency VARCHAR(3) DEFAULT 'USD',
    
    -- 결제 상태
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN (
        'pending', 'processing', 'completed', 'failed', 'refunded', 'cancelled'
    )),
    
    -- 외부 결제 시스템 ID
    external_payment_id VARCHAR(255),  -- stripe_id, paypal_id 등
    payment_gateway VARCHAR(50),       -- 'stripe', 'paypal', 'credit_card' 등
    
    -- 부가 정보
    credits_purchased BIGINT NOT NULL CHECK (credits_purchased > 0),
    exchange_rate DECIMAL(10, 6) DEFAULT 1.0,
    
    -- 에러 정보
    error_code VARCHAR(50),
    error_message TEXT,
    
    -- 타임스탐프
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    
    CONSTRAINT fk_payments_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
);

-- 인덱스
CREATE INDEX idx_payments_user_id ON payments(user_id);
CREATE INDEX idx_payments_status ON payments(status);
CREATE INDEX idx_payments_external_id ON payments(external_payment_id) 
    WHERE external_payment_id IS NOT NULL;
CREATE INDEX idx_payments_created_at ON payments(created_at DESC);
```

---

### 6. ApiModels (지원 AI 모델)

**목적:** 비디오 생성 AI 모델 메타데이터 관리

```sql
CREATE TABLE api_models (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 모델 기본 정보
    provider VARCHAR(50) NOT NULL,  -- 'google', 'openai'
    model_name VARCHAR(100) NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    
    -- 모델 스펙
    description TEXT,
    version VARCHAR(50),
    max_duration_seconds INT,        -- 최대 생성 시간 (초)
    max_resolution VARCHAR(20),      -- '1080p', '4k' 등
    supported_formats TEXT[],        -- ['mp4', 'webm'] 등
    
    -- 크레딧 정가
    base_credits_per_minute BIGINT NOT NULL CHECK (base_credits_per_minute > 0),
    
    -- 상태
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'beta')),
    is_available BOOLEAN DEFAULT TRUE,
    
    -- 제한
    rate_limit_per_hour INT DEFAULT NULL,
    
    -- 타임스탐프
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(provider, model_name),
    CONSTRAINT fk_api_models_provider_model UNIQUE (provider, model_name)
);

-- 인덱스
CREATE INDEX idx_api_models_provider ON api_models(provider);
CREATE INDEX idx_api_models_status ON api_models(status);
CREATE INDEX idx_api_models_available ON api_models(is_available) WHERE is_available = TRUE;
```

**예시 데이터:**
```sql
INSERT INTO api_models (provider, model_name, display_name, base_credits_per_minute, status)
VALUES 
    ('google', 'veo-1', 'Google Veo 1.0', 500, 'active'),
    ('openai', 'sora', 'OpenAI Sora', 800, 'beta');
```

---

### 7. VideoJobs (비디오 생성 작업)

**목적:** 사용자의 비디오 생성 요청 추적

```sql
CREATE TABLE video_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    model_id UUID NOT NULL REFERENCES api_models(id) ON DELETE RESTRICT,
    
    -- 작업 기본 정보
    prompt TEXT NOT NULL,
    
    -- 입력 파라미터
    duration_seconds INT NOT NULL CHECK (duration_seconds > 0),
    resolution VARCHAR(20),
    output_format VARCHAR(10),
    
    -- 크레딧 정보
    estimated_credits BIGINT NOT NULL CHECK (estimated_credits > 0),
    actual_credits_used BIGINT,
    
    -- 작업 상태
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN (
        'pending', 'queued', 'processing', 'completed', 'failed', 'cancelled'
    )),
    progress_percent INT DEFAULT 0 CHECK (progress_percent >= 0 AND progress_percent <= 100),
    
    -- 결과 정보
    output_url VARCHAR(2048),
    result_metadata JSONB,  -- 생성된 비디오 메타데이터
    
    -- 에러 정보
    error_code VARCHAR(50),
    error_message TEXT,
    
    -- 외부 API 추적
    external_job_id VARCHAR(255),  -- Google Veo job ID 등
    
    -- 타임스탐프
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    
    -- 파티션/아카이브용
    month_created VARCHAR(7) GENERATED ALWAYS AS (TO_CHAR(created_at, 'YYYY-MM')) STORED,
    
    CONSTRAINT fk_video_jobs_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_video_jobs_model FOREIGN KEY (model_id)
        REFERENCES api_models(id) ON DELETE RESTRICT
);

-- 인덱스
CREATE INDEX idx_video_jobs_user_id ON video_jobs(user_id);
CREATE INDEX idx_video_jobs_status ON video_jobs(status);
CREATE INDEX idx_video_jobs_created_at ON video_jobs(created_at DESC);
CREATE INDEX idx_video_jobs_external_id ON video_jobs(external_job_id) 
    WHERE external_job_id IS NOT NULL;
CREATE INDEX idx_video_jobs_user_status ON video_jobs(user_id, status);
CREATE INDEX idx_video_jobs_month ON video_jobs(month_created);  -- 파티셔닝 준비
```

**설계 고려사항:**
- `estimated_credits`: 예약금 차감
- `actual_credits_used`: 최종 차감 금액
- `external_job_id`: 비동기 작업 추적
- `month_created`: 시간 범위 쿼리 최적화 및 파티셔닝 준비

---

### 8. AuditLogs (감시 로그)

**목적:** 관리자 활동 및 민감한 작업 추적

```sql
CREATE TABLE audit_logs (
    id BIGSERIAL PRIMARY KEY,  -- 대용량을 위해 BIGSERIAL
    
    -- 주체 정보
    actor_id UUID REFERENCES users(id) ON DELETE SET NULL,
    actor_role VARCHAR(20),
    
    -- 행동 정보
    action VARCHAR(100) NOT NULL,  -- 'update_user', 'adjust_credits' 등
    resource_type VARCHAR(50),     -- 'user', 'credits', 'payment' 등
    resource_id VARCHAR(255),
    
    -- 변경 데이터
    old_values JSONB,
    new_values JSONB,
    
    -- 요청 정보
    ip_address VARCHAR(45),
    user_agent TEXT,
    
    -- 상태
    success BOOLEAN DEFAULT TRUE,
    error_message TEXT,
    
    -- 타임스탐프
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 파티션 기준
    month_created VARCHAR(7) GENERATED ALWAYS AS (TO_CHAR(created_at, 'YYYY-MM')) STORED
);

-- 인덱스
CREATE INDEX idx_audit_logs_actor_id ON audit_logs(actor_id);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at DESC);
CREATE INDEX idx_audit_logs_action ON audit_logs(action);
CREATE INDEX idx_audit_logs_resource ON audit_logs(resource_type, resource_id);
CREATE INDEX idx_audit_logs_month ON audit_logs(month_created);  -- 파티셔닝 준비
```

---

### 9. SystemLogs (시스템 로그)

**목적:** API 호출, 에러 추적 (선택적)

```sql
CREATE TABLE system_logs (
    id BIGSERIAL PRIMARY KEY,
    
    -- 요청 정보
    endpoint VARCHAR(255),
    method VARCHAR(10),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    
    -- 응답
    http_status INT,
    response_time_ms INT,
    
    -- 에러
    error_type VARCHAR(100),
    error_message TEXT,
    
    -- 메타
    ip_address VARCHAR(45),
    
    -- 타임스탐프
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    month_created VARCHAR(7) GENERATED ALWAYS AS (TO_CHAR(created_at, 'YYYY-MM')) STORED
);

-- 인덱스 (선택적 - 로그 크기에 따라)
CREATE INDEX idx_system_logs_created_at ON system_logs(created_at DESC);
CREATE INDEX idx_system_logs_user_id ON system_logs(user_id);
CREATE INDEX idx_system_logs_month ON system_logs(month_created);
```

---

## 📐 Entity-Relationship Diagram (ERD)

```
┌─────────────┐
│    Users    │
│─────────────│
│ id (PK)     │
│ email       │
│ password_hash│
│ role        │
│ status      │
│ created_at  │
└─────────────┘
       │
       ├── 1:1 ──────────┐
       │                  │
       │            ┌──────────┐
       │            │ Credits  │
       │            │──────────│
       │            │ user_id  │
       │            │ balance  │
       │            └──────────┘
       │
       ├── 1:M ──────────┐
       │                  │
       │         ┌────────────────┐
       │         │ Transactions   │
       │         │────────────────│
       │         │ user_id (FK)   │
       │         │ amount         │
       │         │ created_at     │
       │         └────────────────┘
       │
       ├── 1:M ──────────┐
       │                  │
       │        ┌─────────────────┐
       │        │  Payments       │
       │        │─────────────────│
       │        │ user_id (FK)    │
       │        │ amount_cents    │
       │        │ status          │
       │        └─────────────────┘
       │
       └── 1:M ──────────┐
                          │
             ┌────────────────────┐
             │   VideoJobs        │
             │────────────────────│
             │ user_id (FK)       │
             │ model_id (FK)      │
             │ status             │
             │ estimated_credits  │
             │ actual_credits_used│
             └────────────────────┘
                         │
                         │ M:1
                         │
             ┌────────────────────┐
             │   ApiModels        │
             │────────────────────│
             │ id (PK)            │
             │ provider           │
             │ model_name         │
             │ credits_per_minute │
             └────────────────────┘

┌─────────────────┐
│  AuditLogs      │
│─────────────────│
│ id (PK)         │
│ actor_id (FK)   │
│ action          │
│ resource_type   │
│ created_at      │
└─────────────────┘

┌─────────────────┐
│  SystemLogs     │
│─────────────────│
│ id (PK)         │
│ user_id (FK)    │
│ endpoint        │
│ status          │
│ created_at      │
└─────────────────┘
```

---

## 🔒 보안 설계

### 1. PII 보호

```sql
-- 파일 설정: postgresql.conf
ssl = on
ssl_cert_file = '/path/to/cert.pem'
ssl_key_file = '/path/to/key.pem'

-- 민감한 필드 암호화 (선택적)
-- password_hash는 이미 bcrypt로 단방향 암호화됨
-- phone 필드는 pgcrypto 활용:
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 암호화 함수
SELECT PGP_SYM_ENCRYPT('phone_number', 'secret_key');
SELECT PGP_SYM_DECRYPT(encrypted_phone, 'secret_key');
```

### 2. 역할 기반 접근 제어 (RBAC)

```sql
-- 롤 정의
CREATE ROLE readonly_user WITH NOINHERIT;
CREATE ROLE admin_user WITH NOINHERIT;

-- 권한 부여
GRANT SELECT ON public.api_models TO readonly_user;
GRANT SELECT, UPDATE ON public.users TO admin_user;
GRANT SELECT, INSERT, UPDATE ON public.audit_logs TO admin_user;

-- 사용자에 롤 할당
CREATE USER app_user WITH PASSWORD 'secure_password';
GRANT readonly_user TO app_user;
```

### 3. 감사 로그 트리거

```sql
-- 사용자 변경 감사
CREATE OR REPLACE FUNCTION audit_user_changes()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO audit_logs (
        actor_id, action, resource_type, resource_id, 
        old_values, new_values, success
    ) VALUES (
        current_user_id(),  -- 세션에서 가져옴
        'update_user',
        'user',
        NEW.id::text,
        jsonb_build_object(
            'email', OLD.email,
            'status', OLD.status,
            'role', OLD.role
        ),
        jsonb_build_object(
            'email', NEW.email,
            'status', NEW.status,
            'role', NEW.role
        ),
        TRUE
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER user_audit_trigger
AFTER UPDATE ON users
FOR EACH ROW
EXECUTE FUNCTION audit_user_changes();
```

---

## ⚙️ 동시성 제어

### 1. 크레딧 차감 원자성

**문제:** 동시에 여러 요청이 크레딧 차감 시도 → 오버드래프트 위험

**해결책: 명시적 잠금**

```sql
-- 트랜잭션 시작
BEGIN;

-- 행 잠금 (다른 트랜잭션 대기)
SELECT * FROM credits 
WHERE user_id = $1 
FOR UPDATE;

-- 크레딧 확인
IF available_balance >= required_credits THEN
    -- 예약 차감
    UPDATE credits
    SET reserved_balance = reserved_balance + required_credits
    WHERE user_id = $1;
    
    -- 거래 기록
    INSERT INTO transactions (...)
    VALUES (...);
ELSE
    -- 크레딧 부족
    ROLLBACK;
END IF;

COMMIT;
```

**PostgreSQL 권장 설정:**

```sql
-- isolation level
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;

-- 타임아웃 설정
SET lock_timeout = '5 seconds';
SET statement_timeout = '30 seconds';
```

### 2. 비디오 작업 동시성

```sql
-- VideoJob 생성 시 행 잠금 없음 (직렬화 가능)
-- 외부 API 호출은 트랜잭션 외부에서 수행
-- 폴링 또는 웹훅으로 상태 업데이트

-- 멱등성 확보 (중복 업데이트 방지)
UPDATE video_jobs
SET status = 'completed', 
    output_url = $1,
    completed_at = NOW()
WHERE id = $2 
AND status NOT IN ('completed', 'failed');  -- 이미 완료된 경우 무시
```

---

## 📈 성능 최적화 전략

### 1. 인덱스 설계 원칙

| 테이블 | 인덱스 | 용도 | 타입 |
|--------|--------|------|------|
| users | (email) | 로그인 | B-Tree |
| users | (status) WHERE status='active' | 활성 사용자만 | Partial |
| credits | (available_balance) WHERE >0 | 크레딧 있는 사용자 | Partial |
| transactions | (user_id, created_at DESC) | 사용자 거래 내역 | Composite |
| video_jobs | (user_id, status) | 사용자 작업 조회 | Composite |
| video_jobs | (month_created) | 파티션 준비 | B-Tree |

### 2. 쿼리 최적화 예시

```sql
-- ❌ 나쁜 예: 전체 스캔
SELECT * FROM transactions 
WHERE EXTRACT(MONTH FROM created_at) = 11;

-- ✅ 좋은 예: 파티션 활용
SELECT * FROM transactions 
WHERE created_at >= '2025-11-01' 
  AND created_at < '2025-12-01';

-- ❌ 나쁜 예: 함수 사용
SELECT * FROM video_jobs 
WHERE DATE(created_at) = '2025-11-26';

-- ✅ 좋은 예: 범위 쿼리
SELECT * FROM video_jobs 
WHERE created_at >= '2025-11-26' 
  AND created_at < '2025-11-27';
```

### 3. 테이블 스펙이 필요한 경우

```sql
-- ANALYZE로 통계 수집
ANALYZE users;
ANALYZE credits;
ANALYZE video_jobs;

-- EXPLAIN로 실행 계획 확인
EXPLAIN (ANALYZE, BUFFERS) 
SELECT * FROM users WHERE email = 'test@example.com';
```

---

## 📊 파티셔닝 및 아카이브 전략

### 1. 시간 기반 파티셔닝 (Range Partitioning)

거래량이 많은 경우 월별 파티션으로 나눔:

```sql
-- 파티션 테이블 생성
CREATE TABLE transactions_partitioned (
    id UUID,
    user_id UUID,
    transaction_type VARCHAR(50),
    amount BIGINT,
    created_at TIMESTAMPTZ,
    ...
) PARTITION BY RANGE (DATE_TRUNC('month', created_at));

-- 월별 파티션 생성
CREATE TABLE transactions_2025_11 
    PARTITION OF transactions_partitioned
    FOR VALUES FROM ('2025-11-01') TO ('2025-12-01');

CREATE TABLE transactions_2025_12 
    PARTITION OF transactions_partitioned
    FOR VALUES FROM ('2025-12-01') TO ('2026-01-01');
```

**마이그레이션 전략:**
- 초기: 파티션 없음 (단순성)
- 1년 후: 월별 파티션 도입 (거래량 증가 시)
- 아카이브: 과거 데이터는 별도 storage로 이동

### 2. 자동 파티션 유지

```sql
-- 매월 새 파티션 생성 (CRON JOB)
CREATE OR REPLACE FUNCTION create_new_partition()
RETURNS void AS $$
DECLARE
    v_next_month DATE;
BEGIN
    v_next_month := DATE_TRUNC('month', NOW()) + INTERVAL '1 month';
    
    EXECUTE 'CREATE TABLE IF NOT EXISTS transactions_' || 
        TO_CHAR(v_next_month, 'YYYY_MM') || 
        ' PARTITION OF transactions_partitioned 
         FOR VALUES FROM (''' || v_next_month || 
        ''') TO (''' || (v_next_month + INTERVAL '1 month') || ''')';
END;
$$ LANGUAGE plpgsql;

-- cron으로 매월 1일 실행
-- 0 0 1 * * psql -d veo_db -c "SELECT create_new_partition();"
```

---

## 🔄 마이그레이션 전략

### 원칙: 작고, 역가능하며, 테스트된 변경

### Phase 1: 초기 스키마 생성 (초기)

```sql
-- migration_001_initial_schema.sql
-- 모든 테이블 생성 (위에서 정의)
```

### Phase 2: 추가 인덱스 (성능 모니터링 후)

```sql
-- migration_002_add_composite_indexes.sql
CREATE INDEX CONCURRENTLY idx_video_jobs_user_status 
    ON video_jobs(user_id, status);
```

### Phase 3: 파티셔닝 도입 (데이터 크기 증가 시)

```sql
-- migration_003_partition_transactions.sql
-- 기존 데이터 복사, 파티션 테이블로 전환
```

### Phase 4: 컬럼 추가 (기능 확장)

```sql
-- migration_004_add_video_job_quality.sql
ALTER TABLE video_jobs 
ADD COLUMN quality_preset VARCHAR(20) DEFAULT 'medium';

ALTER TABLE video_jobs 
ADD COLUMN retry_count INT DEFAULT 0;
```

**마이그레이션 도구:**
- Alembic (SQLAlchemy)
- Django Migrations
- Flyway
- 또는 수동 SQL 스크립트 (간단한 경우)

---

## 💾 백업 및 복구 전략

### 1. 백업 정책

```bash
# 일일 전체 백업 (자정)
0 0 * * * pg_dump veo_db | gzip > /backup/veo_db_$(date +\%Y\%m\%d).sql.gz

# 시간별 WAL 아카이브 (스트리밍 복제)
archive_mode = on
archive_command = 'test ! -f /backup/wal/%f && cp %p /backup/wal/%f'
archive_timeout = 3600
```

### 2. 복구 절차

```bash
# 특정 시점 복구 (PITR)
pg_restore -d veo_db /backup/veo_db_20251126.sql.gz --clean

# 또는 WAL을 통한 복구
pg_ctl restore -D /var/lib/postgresql/data -r /backup/wal
```

### 3. 백업 검증

```sql
-- 정기적으로 복구 테스트
-- 1. 복구본 DB에 데이터 복원
-- 2. 행 수 확인
SELECT COUNT(*) FROM users;
SELECT COUNT(*) FROM transactions;
-- 3. 무결성 검증
REINDEX DATABASE veo_db;
```

---

## 🚀 확장 시나리오

### 시나리오 1: 새로운 AI 모델 추가

**현재 구조로 즉시 지원:**
```sql
INSERT INTO api_models (provider, model_name, base_credits_per_minute)
VALUES ('anthropic', 'claude-gen-video', 600);
```

### 시나리오 2: 프리미엄 사용자 구분

**간단한 확장:**
```sql
ALTER TABLE users ADD COLUMN tier VARCHAR(20) DEFAULT 'free';
-- 'free', 'pro', 'enterprise'

ALTER TABLE api_models ADD COLUMN min_tier VARCHAR(20) DEFAULT 'free';
-- 권한 확인 시 users.tier >= api_models.min_tier
```

### 시나리오 3: 팀/조직 관리

**향후 추가 테이블:**
```sql
CREATE TABLE organizations (
    id UUID PRIMARY KEY,
    name VARCHAR(255),
    owner_id UUID REFERENCES users(id),
    created_at TIMESTAMPTZ
);

CREATE TABLE organization_members (
    id UUID PRIMARY KEY,
    org_id UUID REFERENCES organizations(id),
    user_id UUID REFERENCES users(id),
    role VARCHAR(20),
    UNIQUE(org_id, user_id)
);

-- users 테이블에 조직 ID 추가
ALTER TABLE users ADD COLUMN primary_org_id UUID REFERENCES organizations(id);
```

---

## 📝 주요 쿼리 패턴

### 1. 사용자 로그인
```sql
SELECT id, password_hash, role, status 
FROM users 
WHERE email = $1 
AND status = 'active';
```

### 2. 크레딧 조회 및 차감
```sql
BEGIN;
SELECT available_balance 
FROM credits 
WHERE user_id = $1 
FOR UPDATE;

UPDATE credits 
SET available_balance = available_balance - $2
WHERE user_id = $1;

INSERT INTO transactions (...) VALUES (...);
COMMIT;
```

### 3. 사용자의 최근 비디오 작업 조회
```sql
SELECT id, status, prompt, created_at, output_url 
FROM video_jobs 
WHERE user_id = $1 
ORDER BY created_at DESC 
LIMIT 20;
```

### 4. 월별 수익 분석
```sql
SELECT 
    DATE_TRUNC('month', p.created_at) as month,
    COUNT(*) as payment_count,
    SUM(p.amount_cents) as total_revenue,
    COUNT(DISTINCT p.user_id) as unique_users
FROM payments p
WHERE p.status = 'completed'
GROUP BY DATE_TRUNC('month', p.created_at)
ORDER BY month DESC;
```

### 5. 활동 중인 사용자 통계
```sql
SELECT 
    u.id,
    u.email,
    COUNT(vj.id) as total_jobs,
    SUM(vj.actual_credits_used) as total_credits_used,
    MAX(vj.created_at) as last_job_at
FROM users u
LEFT JOIN video_jobs vj ON u.id = vj.user_id
WHERE u.status = 'active'
GROUP BY u.id
ORDER BY total_credits_used DESC;
```

---

## 🛠️ 개발/테스트 데이터 초기화

```sql
-- 개발 환경 데이터 주입
INSERT INTO api_models (provider, model_name, display_name, base_credits_per_minute, status)
VALUES 
    ('google', 'veo-1', 'Google Veo 1.0', 500, 'active'),
    ('openai', 'sora', 'OpenAI Sora', 800, 'beta');

-- 테스트 사용자
INSERT INTO users (email, password_hash, username, role, status, email_verified)
VALUES 
    ('admin@test.com', '$2b$12$...', 'admin', 'admin', 'active', TRUE),
    ('user@test.com', '$2b$12$...', 'testuser', 'user', 'active', TRUE);

-- 크레딧 초기화
INSERT INTO credits (user_id, total_balance, available_balance)
SELECT id, 10000, 10000 FROM users WHERE role = 'user';
```

---

## ⚠️ 주요 제약사항

1. **암호 저장**: bcrypt 또는 scrypt 사용 (평문 저장 금지)
2. **거래 불변성**: Transactions 테이블의 레코드는 수정/삭제 불가
3. **크레딧 정수성**: 소수점 계산으로 인한 오차 방지 (센트 단위)
4. **외래키 제약**: 모델 삭제 시 해당 작업 존재 → RESTRICT로 방지
5. **시간대**: 모든 타임스탐프는 UTC(TIMESTAMPTZ) 사용
6. **ID 형식**: UUID v4 사용 (예측 불가능, 분산 친화적)

---

## 📋 체크리스트

**스키마 생성 전:**
- [ ] 모든 테이블의 UNIQUE, CHECK 제약 확인
- [ ] 외래키 관계 검증
- [ ] 인덱스 전략 검토
- [ ] 타임스탐프 필드가 TIMESTAMPTZ인지 확인

**프로덕션 배포 전:**
- [ ] SSL/TLS 설정 확인
- [ ] 백업 정책 수립 및 테스트
- [ ] 롤 및 권한 설정 완료
- [ ] 모니터링 및 로깅 설정
- [ ] 성능 베이스라인 수집

**정기 유지:**
- [ ] 월 1회 VACUUM ANALYZE
- [ ] 월 1회 인덱스 재구성 (REINDEX)
- [ ] 분기 1회 백업 복구 테스트

---

## 🔗 관련 문서

- API Contract Design: `/docs/reports/design_phase/api-contract-designer_api_spec.md`
- 보안 가이드: `/docs/security/security_guidelines.md`
- 마이그레이션 가이드: `/docs/migrations/migration_guide.md`

---

**작성일**: 2025-11-26  
**버전**: 1.0  
**상태**: 설계 완료
