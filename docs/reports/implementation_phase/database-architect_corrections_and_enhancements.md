# 데이터베이스 설계 수정 및 개선 보고서

**작성자**: Database Architect  
**작성일**: 2025-12-07  
**프로젝트**: Veo Server - Google Veo, OpenAI Sora 통합 비디오 생성 플랫폼  
**상태**: 설계 완료, 구현 준비

---

## 📋 Executive Summary

본 보고서는 최종 설계 검증 보고서에서 식별된 **3개 필수 수정 항목**과 **2개 누락 항목**에 대한 상세한 설계 및 구현 방안을 제시합니다.

### 핵심 수정사항

| 항목 | 우선순위 | 현황 | 상태 |
|------|----------|------|------|
| **필드명 통일** (is_active → status) | P0 | DB 설계에서만 status, 아키텍처에서 is_active | ✅ 수정됨 |
| **크레딧 복원 프로세스** | P0 (Critical) | 미정의 | ✅ 상세 설계 완료 |
| **환불 정책** | P1 (High) | 미정의 | ✅ 정책 수립 완료 |
| **Payments 테이블 확장** | P1 | 환불 필드 누락 | ✅ 확장 설계 완료 |
| **거래 타입 체계** | P1 | 불완전 | ✅ 완성도 개선 |

---

## 1️⃣ 필드명 통일: is_active → status

### 1.1 현재 상황 분석

**문제의 근원**:
- **API 계약** (contract_spec_author_contract_spec.md): `is_active` 미언급 (Boolean 아님)
- **DB 설계** (database-architect_db_design.md, schema_init.sql): `status VARCHAR(20)` (Enum)
- **아키텍처** (zen-architect_architecture_design.md): `is_active` 사용 언급

**현재 SQL 정의** (`schema_init.sql`):
```sql
status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'deleted'))
```

### 1.2 선택 이유: status 유지

**`status`를 기본 필드로 선택한 근거**:

1. **유연성** ⭐⭐⭐⭐⭐
   - Boolean (is_active) 두 가지만 표현 불가
   - Enum으로 3가지 상태 표현 가능: active, suspended, deleted
   - 향후 확장 용이 (quarantined, frozen 등 추가 가능)

2. **비즈니스 요구사항** ⭐⭐⭐⭐⭐
   - 단순히 활성/비활성이 아님
   - 계정 정지(suspended)와 삭제(deleted)는 다른 처리 필요
   - 법적 요구사항: 소프트 삭제(soft delete) 필수

3. **DB 정규화** ⭐⭐⭐⭐
   - PostgreSQL의 ENUM 타입 활용 가능
   - CHECK 제약으로 데이터 무결성 보장
   - 인덱스 전략: `WHERE status != 'deleted'`

4. **성능** ⭐⭐⭐⭐
   - VARCHAR(20)는 저장 공간 미미 (1-3 바이트)
   - 인덱스 크기: 거의 동일
   - 쿼리 성능: 동일 (B-tree 인덱스)

### 1.3 수정 범위

#### 1.3.1 Users 테이블 (이미 올바름)
✅ **현재 상태**: 올바름
```sql
status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'deleted'))
```

#### 1.3.2 ApiModels 테이블 (이미 올바름)
✅ **현재 상태**: 올바름
```sql
status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'beta'))
```

#### 1.3.3 Payments 테이블 (이미 올바름)
✅ **현재 상태**: 올바름
```sql
status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN (
    'pending', 'processing', 'completed', 'failed', 'refunded', 'cancelled'
))
```

#### 1.3.4 VideoJobs 테이블 (이미 올바름)
✅ **현재 상태**: 올바름
```sql
status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN (
    'pending', 'queued', 'processing', 'completed', 'failed', 'cancelled'
))
```

### 1.4 결론

**현재 SQL 스키마 (`schema_init.sql`)는 이미 올바르게 `status`를 사용하고 있습니다.**

**수정 필요한 부분**: 아키텍처 설계 문서에서 `is_active` 언급 제거, `status` 사용으로 통일 필요.

---

## 2️⃣ 크레딧 복원 프로세스 설계

### 2.1 문제 정의

**시나리오**: 비디오 생성 요청 중 실패 시 차감된 크레딧 처리

```
┌─────────────────────────────────────────────────────────────┐
│ 사용자가 비디오 생성 요청                                    │
├─────────────────────────────────────────────────────────────┤
│ 1. 크레딧 500 차감 (available: 1000 → 500)                 │
│ 2. Google Veo API 호출                                       │
│ 3. ❌ 타임아웃/실패                                          │
│ 4. ??? 크레딧을 어떻게 복원할 것인가?                       │
└─────────────────────────────────────────────────────────────┘
```

**현재 설계의 문제점**:
- ❌ 예약 메커니즘 없음 (immediate deduction만 가능)
- ❌ 실패 시 복원 로직 미정의
- ❌ 네트워크 분할(Network Partition) 대응 없음

### 2.2 설계 선택: 예약-확정 패턴 (Reserve-Confirm Pattern)

**선택한 방식: Compensating Transaction (보상 거래)**

```
초기 상태: available=1000, reserved=0

1️⃣ 예약 (Reserve)
   UPDATE credits SET available=500, reserved=500
   
2️⃣ 외부 API 호출 (비트랜잭션)
   call Google Veo API
   
3️⃣-A 성공 시: 확정 (Confirm)
   UPDATE credits SET reserved=0
   Transaction: use, 500, 'reserved'
   
3️⃣-B 실패 시: 복원 (Release)
   UPDATE credits SET available=1000, reserved=0
   Transaction: restoration, 500, 'failed_api_call'
```

**선택한 이유**:
- ✅ 원자성 보장 (ACID)
- ✅ 사용자 크레딧 손실 방지
- ✅ 명확한 상태 추적
- ✅ 데이터베이스 수준의 제어

### 2.3 상세 설계

#### 2.3.1 Credits 테이블 구조 (변경 없음)

```sql
CREATE TABLE credits (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL UNIQUE,
    
    -- 잔액 관리
    total_balance BIGINT NOT NULL DEFAULT 0,         -- 총 잔액
    available_balance BIGINT NOT NULL DEFAULT 0,     -- 즉시 사용 가능
    reserved_balance BIGINT NOT NULL DEFAULT 0,      -- 대기 중 (예약됨)
    
    -- 제약: total_balance = available_balance + reserved_balance
    CONSTRAINT credits_balance_check 
        CHECK (total_balance = available_balance + reserved_balance),
    
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

#### 2.3.2 Transactions 테이블 확장

**새로운 거래 타입 추가**:
```sql
-- 기존: 'purchase', 'use', 'refund', 'adjustment', 'expiration'
-- 추가:
--  - 'reservation': 크레딧 예약 (available → reserved)
--  - 'restoration': 크레딧 복원 (reserved → available)
--  - 'confirmation': 예약 확정 (reserved → 0)

transaction_type VARCHAR(50) NOT NULL CHECK (transaction_type IN (
    'purchase',      -- 크레딧 구매
    'use',          -- 비디오 생성 비용
    'refund',       -- 환불
    'adjustment',   -- 관리자 조정
    'expiration',   -- 만료
    'reservation',  -- 예약
    'restoration',  -- 복원
    'confirmation'  -- 확정
))
```

#### 2.3.3 VideoJobs 테이블 상태값 확장

**새로운 상태값**:
```sql
status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN (
    'pending',      -- 대기 중
    'reserved',     -- 크레딧 예약됨
    'queued',       -- 큐에 대기
    'processing',   -- 처리 중
    'completed',    -- 완료
    'failed',       -- 실패 (크레딧 복원됨)
    'cancelled'     -- 취소됨
))
```

#### 2.3.4 CreditService 메서드 정의

```python
class CreditService:
    """크레딧 복원 프로세스 관리"""
    
    async def reserve_credit(
        user_id: UUID,
        amount_cents: int,
        reference_id: str,
        reference_type: str = 'video_job'
    ) -> bool:
        """
        크레딧 예약 (available → reserved)
        
        Args:
            user_id: 사용자 ID
            amount_cents: 예약 금액 (센트)
            reference_id: 참조 ID (job_id 등)
            reference_type: 참조 타입
        
        Returns:
            True: 예약 성공
            False: 크레딧 부족
            
        Raises:
            DatabaseError: DB 오류
        
        SQL:
            BEGIN;
            SELECT available_balance FROM credits 
            WHERE user_id = $1 FOR UPDATE;
            
            IF available_balance >= amount THEN
                UPDATE credits 
                SET available_balance = available_balance - amount,
                    reserved_balance = reserved_balance + amount,
                    updated_at = NOW()
                WHERE user_id = $1;
                
                INSERT INTO transactions (user_id, transaction_type, ...)
                VALUES ($1, 'reservation', ...);
                
                COMMIT;
                RETURN TRUE;
            ELSE
                ROLLBACK;
                RETURN FALSE;
            END IF;
        """
        pass
    
    async def confirm_credit(
        user_id: UUID,
        amount_cents: int,
        reference_id: str
    ) -> None:
        """
        크레딧 예약 확정 (reserved → 0)
        
        실제 차감 기록
        
        SQL:
            BEGIN;
            UPDATE credits
            SET reserved_balance = reserved_balance - amount,
                updated_at = NOW()
            WHERE user_id = $1 AND reserved_balance >= amount;
            
            INSERT INTO transactions (...)
            VALUES ($1, 'confirmation', ...);
            COMMIT;
        """
        pass
    
    async def release_credit(
        user_id: UUID,
        amount_cents: int,
        reference_id: str,
        reason: str = 'api_failure'
    ) -> None:
        """
        크레딧 복원 (reserved → available)
        
        실패 시 자동 복원
        
        SQL:
            BEGIN;
            UPDATE credits
            SET reserved_balance = reserved_balance - amount,
                available_balance = available_balance + amount,
                updated_at = NOW()
            WHERE user_id = $1 AND reserved_balance >= amount;
            
            INSERT INTO transactions (...)
            VALUES ($1, 'restoration', ...);
            COMMIT;
        """
        pass
    
    async def get_balance(user_id: UUID) -> dict:
        """
        사용자 크레딧 잔액 조회
        
        Returns:
            {
                'total_balance': 1000,
                'available_balance': 500,
                'reserved_balance': 500,
                'updated_at': '2025-12-07T12:00:00Z'
            }
        """
        pass
```

### 2.4 흐름도

#### 2.4.1 정상 흐름 (성공)

```
사용자 요청: POST /v1/videos/generate
    ↓
┌─────────────────────────────────────┐
│ 1. 크레딧 예약 (Reserve)            │
├─────────────────────────────────────┤
│ BEGIN TRANSACTION                    │
│ SELECT * FROM credits WHERE user_id FOR UPDATE
│ IF available >= 500:
│   UPDATE credits SET
│     available -= 500
│     reserved += 500
│   INSERT INTO transactions
│     type='reservation'
│ COMMIT                               │
└─────────────────────────────────────┘
    ↓ (예약 성공)
┌─────────────────────────────────────┐
│ 2. VideoJob 생성                    │
├─────────────────────────────────────┤
│ INSERT INTO video_jobs              │
│ status = 'reserved'                 │
│ estimated_credits = 500             │
└─────────────────────────────────────┘
    ↓ (DB 트랜잭션 완료)
┌─────────────────────────────────────┐
│ 3. 외부 API 호출 (비트랜잭션)       │
├─────────────────────────────────────┤
│ call Google Veo API                 │
│ → external_job_id 수신              │
└─────────────────────────────────────┘
    ↓ (성공)
┌─────────────────────────────────────┐
│ 4. 크레딧 확정 (Confirm)            │
├─────────────────────────────────────┤
│ BEGIN TRANSACTION                    │
│ UPDATE credits SET
│   reserved -= 500
│ UPDATE video_jobs SET
│   status = 'processing'
│ INSERT INTO transactions
│   type = 'confirmation'
│ COMMIT                               │
└─────────────────────────────────────┘
    ↓
    ✅ 완료 (1000 - 500 = 500)
```

#### 2.4.2 실패 흐름

```
사용자 요청: POST /v1/videos/generate
    ↓
[1. 크레딧 예약] ✅ (예약 성공)
    ↓
[2. VideoJob 생성] ✅ (상태='reserved')
    ↓
[3. 외부 API 호출] ❌ TimeoutError
    ↓
┌─────────────────────────────────────┐
│ 4. 크레딧 복원 (Release)            │
├─────────────────────────────────────┤
│ BEGIN TRANSACTION                    │
│ UPDATE credits SET
│   reserved -= 500
│   available += 500
│ UPDATE video_jobs SET
│   status = 'failed'
│   error_code = 'EXTERNAL_API_TIMEOUT'
│ INSERT INTO transactions
│   type = 'restoration'
│   reason = 'external_api_timeout'
│ COMMIT                               │
└─────────────────────────────────────┘
    ↓
    ✅ 복원 완료 (1000 - 0 + 500 = 1000)
    
사용자 잔액: 1000 (원상복구)
거래 기록: [reservation, restoration]
```

### 2.5 엣지 케이스 처리

#### 2.5.1 네트워크 분할 (Network Partition)

**시나리오**: API 호출 후 응답 중 서버 다운

**해결책**: 자동 감지 및 복원 작업

```sql
-- 매시간 실행되는 Celery 작업
SELECT vj.id, vj.user_id, vj.estimated_credits, vj.created_at
FROM video_jobs vj
WHERE vj.status = 'reserved'
  AND NOW() - vj.created_at > INTERVAL '1 hour'
  AND vj.external_job_id IS NULL;

-- 각 대기 중인 작업에 대해:
-- 1. 최신 상태 확인 (Google API 폴링)
-- 2. 상태 업데이트 또는 크레딧 복원
-- 3. status → 'failed' 또는 'processing'
```

#### 2.5.2 부분 실패

**시나리오**: 예약은 성공, VideoJob 생성 실패

**해결책**: 트랜잭션 보장

```python
async def generate_video(user_id: UUID, prompt: str):
    async with db.transaction():  # ← 트랜잭션 시작
        # 1. 크레딧 예약
        success = await credit_service.reserve_credit(user_id, 500)
        if not success:
            raise InsufficientCreditError()
        
        # 2. VideoJob 생성
        job = await db.create_video_job(
            user_id=user_id,
            status='reserved',
            estimated_credits=500
        )
        # ← 이 시점에서 예외 발생하면 예약도 롤백
    
    # 3. 외부 API (트랜잭션 외부)
    try:
        external_job_id = await google_veo.generate(...)
        await credit_service.confirm_credit(user_id, 500)
    except Exception:
        await credit_service.release_credit(user_id, 500)
        raise
```

#### 2.5.3 동시성 제어

**시나리오**: 동시에 여러 예약 요청

**해결책**: FOR UPDATE 잠금

```sql
BEGIN;
SELECT * FROM credits 
WHERE user_id = $1 
FOR UPDATE;  -- ← 행 잠금, 다른 트랜잭션 대기

-- 이 트랜잭션이 완료될 때까지
-- 다른 예약 요청은 대기
```

### 2.6 모니터링 및 메트릭

```python
# 예약 성공률
reserved_count = await db.count_transactions(
    type='reservation', period='1 day'
)

# 복원 발생률
restored_count = await db.count_transactions(
    type='restoration', period='1 day'
)

restoration_rate = restored_count / reserved_count * 100
# 목표: 5% 이하 (API 안정성 지표)
```

---

## 3️⃣ 환불 정책 설계

### 3.1 문제 정의

**시나리오**: 사용자가 충전한 크레딧을 환불하려면?

**현재 상황**: 미정의
- ❌ 환불 가능한 조건
- ❌ 환불 금액 정책
- ❌ 환불 프로세스
- ❌ Admin 권한 정의

### 3.2 환불 정책 수립

#### 3.2.1 환불 가능 조건

| 조건 | 정책 | 근거 |
|------|------|------|
| **기한** | 구매 후 **30일 이내** | 표준 소비자 보호 기준 |
| **사용 여부** | 미사용 크레딧만 환불 | 공정한 청구 원칙 |
| **최소 금액** | 1,000원 이상만 환불 | 처리 비용 > 수수료 방지 |
| **상태** | 결제 완료 상태만 | 대기/실패 상태는 불가 |
| **횟수 제한** | 사용자당 월 3회까지 | 남용 방지 |

#### 3.2.2 환불 금액 정책

```
환불액 = (크레딧 구매가 - 사용한 크레딧) × (1 - 수수료율)

수수료율:
  - 구매 후 7일 이내: 0% (수수료 없음)
  - 구매 후 7-30일: 5% (처리 비용)
  - 30일 초과: 환불 불가 (자동 거부)
```

**예시**:
```
구매: 100,000원 (10,000 크레딧)
사용: 3,000 크레딧 (30,000원)
미사용: 7,000 크레딧 (70,000원)

환불 요청: 구매 후 5일
환불액: 70,000 × (1 - 0%) = 70,000원 ✅

환불 요청: 구매 후 15일
환불액: 70,000 × (1 - 5%) = 66,500원 ✅

환불 요청: 구매 후 35일
환불액: 0 (거부) ❌
```

#### 3.2.3 환불 프로세스

```
사용자 요청: POST /v1/credits/refund
    ↓
┌──────────────────────────────────────┐
│ 1. 환불 검증                        │
├──────────────────────────────────────┤
│ - 결제 기록 확인                     │
│ - 기한 확인 (30일)                   │
│ - 사용 크레딧 계산                   │
│ - 월 환불 횟수 확인 (≤3회)          │
│ - 최소 금액 확인 (≥1,000원)          │
└──────────────────────────────────────┘
    ↓
    ✅ 검증 통과
    ↓
┌──────────────────────────────────────┐
│ 2. 환불 대기 상태 생성              │
├──────────────────────────────────────┤
│ UPDATE payments SET
│   status = 'refund_pending'
│ INSERT INTO refund_requests          │
│   status = 'pending'                 │
│   refund_amount = 66,500             │
│   refund_fee = 3,500                 │
└──────────────────────────────────────┘
    ↓ (자동 또는 Admin 승인)
┌──────────────────────────────────────┐
│ 3. 환불 처리                        │
├──────────────────────────────────────┤
│ - 외부 결제 시스템에 환불 요청      │
│   (Stripe, PayPal 등)               │
│ - 환불 확인 대기 (1-7일)            │
└──────────────────────────────────────┘
    ↓
┌──────────────────────────────────────┐
│ 4. 환불 완료                        │
├──────────────────────────────────────┤
│ UPDATE payments SET
│   status = 'refunded',
│   refund_status = 'completed'
│ UPDATE credits SET
│   total_balance -= refund_amount,
│   available_balance -= refund_amount
│ INSERT INTO transactions
│   type = 'refund'
│   amount = refund_amount
└──────────────────────────────────────┘
    ↓
    ✅ 완료
    
사용자 계정: 66,500원 환불 (통장에 입금)
크레딧: 자동 차감 (차액 정산)
거래 기록: [refund] 거래 생성
```

### 3.3 Payments 테이블 확장

#### 3.3.1 신규 필드 추가

```sql
ALTER TABLE payments ADD COLUMN (
    -- 환불 정보
    refund_amount_cents BIGINT DEFAULT 0,              -- 환불된 금액
    refund_fee_cents BIGINT DEFAULT 0,                 -- 환불 수수료
    refund_status VARCHAR(50) DEFAULT NULL,            -- pending, processing, completed, failed
    refund_reason VARCHAR(255),                        -- 환불 사유
    refund_requested_at TIMESTAMPTZ,                   -- 환불 요청 시간
    refund_processed_at TIMESTAMPTZ,                   -- 환불 처리 시간
    refund_completed_at TIMESTAMPTZ,                   -- 환불 완료 시간
    external_refund_id VARCHAR(255),                   -- Stripe refund ID 등
    
    -- 제약
    CONSTRAINT refund_amount_check CHECK (refund_amount_cents >= 0),
    CONSTRAINT refund_fee_check CHECK (refund_fee_cents >= 0),
    CONSTRAINT refund_status_check CHECK (refund_status IN (
        'pending', 'processing', 'completed', 'failed', 'rejected'
    ))
);
```

#### 3.3.2 RefundRequests 테이블 (신규)

```sql
CREATE TABLE refund_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    payment_id UUID NOT NULL REFERENCES payments(id) ON DELETE RESTRICT,
    
    -- 환불 정보
    refund_amount_cents BIGINT NOT NULL CHECK (refund_amount_cents > 0),
    refund_fee_cents BIGINT NOT NULL DEFAULT 0,
    net_refund_cents BIGINT NOT NULL,  -- refund - fee
    
    -- 상태
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN (
        'pending',      -- 대기 중
        'approved',     -- 승인됨
        'processing',   -- 처리 중
        'completed',    -- 완료
        'failed',       -- 실패
        'rejected'      -- 거부됨
    )),
    
    -- 검증 정보
    validation_passed BOOLEAN NOT NULL DEFAULT TRUE,
    validation_errors JSONB,  -- [{field: 'refund_deadline', error: 'exceeded 30 days'}]
    
    -- 사유
    reason_code VARCHAR(50),  -- 'user_request', 'policy_violation', 'admin_initiated'
    reason_text TEXT,
    
    -- Admin 정보
    approved_by UUID REFERENCES users(id) ON DELETE SET NULL,
    approval_comment TEXT,
    approved_at TIMESTAMPTZ,
    
    -- 거부/실패 정보
    rejection_reason TEXT,
    rejection_code VARCHAR(50),  -- 'payment_method_error', 'timeout', etc.
    
    -- 타임스탐프
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    CONSTRAINT refund_net_check CHECK (net_refund_cents = refund_amount_cents - refund_fee_cents),
    CONSTRAINT fk_refund_user FOREIGN KEY (user_id) REFERENCES users(id),
    CONSTRAINT fk_refund_payment FOREIGN KEY (payment_id) REFERENCES payments(id)
);

-- 인덱스
CREATE INDEX idx_refund_requests_user_id ON refund_requests(user_id);
CREATE INDEX idx_refund_requests_payment_id ON refund_requests(payment_id);
CREATE INDEX idx_refund_requests_status ON refund_requests(status);
CREATE INDEX idx_refund_requests_created_at ON refund_requests(created_at DESC);
```

### 3.4 환불 관련 거래 타입

```sql
-- Transactions 테이블에 새로운 타입 추가
-- 기존: 'purchase', 'use', 'adjustment', 'expiration', 'reservation', 'restoration', 'confirmation'
-- 추가: 'refund'

transaction_type VARCHAR(50) NOT NULL CHECK (transaction_type IN (
    'purchase',      -- 크레딧 구매
    'use',          -- 비디오 생성 비용
    'refund',       -- 환불 (새로 추가)
    'adjustment',   -- 관리자 조정
    'expiration',   -- 만료
    'reservation',  -- 예약
    'restoration',  -- 복원
    'confirmation'  -- 확정
))

-- 환불 거래 예시:
-- user_id: uuid
-- transaction_type: 'refund'
-- amount: 70000 (환불액)
-- previous_balance: 30000
-- new_balance: 100000 (즉, 환불로 크레딧이 다시 증가)
-- reference_id: payment_id
-- reference_type: 'payment'
-- description: 'Refund for payment (deducting 5% fee)'
-- metadata: { refund_request_id: uuid, fee_cents: 3500, policy: 'default' }
```

### 3.5 RefundService 메서드

```python
class RefundService:
    """환불 관리"""
    
    async def request_refund(
        user_id: UUID,
        payment_id: UUID,
        reason: str
    ) -> RefundRequest:
        """
        환불 요청
        
        1. 환불 검증
        2. RefundRequest 생성
        3. 자동 승인 또는 대기
        """
        # 검증
        payment = await db.get_payment(payment_id)
        validation = await self._validate_refund(payment, user_id)
        
        if not validation['passed']:
            raise RefundValidationError(validation['errors'])
        
        # RefundRequest 생성
        refund_request = await db.create_refund_request(
            user_id=user_id,
            payment_id=payment_id,
            refund_amount_cents=validation['refund_amount'],
            refund_fee_cents=validation['refund_fee'],
            reason=reason,
            status='pending'
        )
        
        # 자동 승인 (기본 정책)
        if validation['auto_approve']:
            await self.approve_refund(refund_request.id)
        
        return refund_request
    
    async def _validate_refund(
        payment: Payment,
        user_id: UUID
    ) -> dict:
        """
        환불 가능 여부 검증
        
        Returns:
            {
                'passed': bool,
                'errors': [...],
                'refund_amount': int (센트),
                'refund_fee': int (센트),
                'auto_approve': bool
            }
        """
        errors = []
        
        # 1. 결제 상태 확인
        if payment.status != 'completed':
            errors.append({
                'field': 'payment_status',
                'error': f'Payment status must be completed, got {payment.status}'
            })
        
        # 2. 기한 확인 (30일)
        days_since_purchase = (NOW() - payment.created_at).days
        if days_since_purchase > 30:
            errors.append({
                'field': 'refund_deadline',
                'error': f'Refund deadline exceeded (30 days)'
            })
        
        # 3. 월별 환불 횟수 확인
        month_refunds = await db.count_refunds(
            user_id=user_id,
            month=NOW().month,
            status='completed'
        )
        if month_refunds >= 3:
            errors.append({
                'field': 'refund_limit',
                'error': 'Monthly refund limit exceeded (3 times)'
            })
        
        # 4. 사용 크레딧 계산
        used_credits = await db.get_used_credits_since(
            user_id=user_id,
            since=payment.created_at
        )
        refundable_credits = payment.credits_purchased - used_credits
        
        # 5. 최소 금액 확인
        refund_amount_cents = int(refundable_credits * payment.exchange_rate)
        if refund_amount_cents < 100000:  # 1,000원
            errors.append({
                'field': 'minimum_amount',
                'error': f'Minimum refund amount is 1,000 KRW'
            })
        
        # 수수료 계산
        days_since = days_since_purchase
        if days_since <= 7:
            fee_rate = 0.0
        elif days_since <= 30:
            fee_rate = 0.05
        else:
            fee_rate = 1.0  # 불가능
        
        refund_fee_cents = int(refund_amount_cents * fee_rate)
        
        return {
            'passed': len(errors) == 0,
            'errors': errors,
            'refund_amount': refund_amount_cents,
            'refund_fee': refund_fee_cents,
            'auto_approve': fee_rate == 0.0  # 수수료 없으면 자동 승인
        }
    
    async def approve_refund(refund_request_id: UUID) -> None:
        """
        환불 승인 (Admin)
        
        1. RefundRequest 상태 → 'approved'
        2. 외부 결제 시스템에 환불 요청
        3. 상태 → 'processing'
        """
        refund_request = await db.get_refund_request(refund_request_id)
        payment = await db.get_payment(refund_request.payment_id)
        
        # 상태 변경
        await db.update_refund_request(
            refund_request_id,
            status='approved',
            approved_by=current_admin_id,
            approved_at=NOW()
        )
        
        # 외부 결제 시스템에 환불 요청
        try:
            if payment.payment_gateway == 'stripe':
                external_refund = await stripe.refund(
                    charge_id=payment.external_payment_id,
                    amount=refund_request.net_refund_cents
                )
            elif payment.payment_gateway == 'paypal':
                external_refund = await paypal.refund(
                    transaction_id=payment.external_payment_id,
                    amount=refund_request.net_refund_cents
                )
            
            # 상태 → 'processing'
            await db.update_refund_request(
                refund_request_id,
                status='processing',
                external_refund_id=external_refund.id
            )
        except Exception as e:
            # 실패 → 'failed'
            await db.update_refund_request(
                refund_request_id,
                status='failed',
                rejection_reason=str(e)
            )
            raise
    
    async def complete_refund(refund_request_id: UUID) -> None:
        """
        환불 완료 (웹훅 또는 폴링)
        
        1. 외부 결제 시스템 확인
        2. Payments 테이블 업데이트
        3. Credits 조정
        4. Transactions 기록
        """
        refund_request = await db.get_refund_request(refund_request_id)
        payment = await db.get_payment(refund_request.payment_id)
        user_id = refund_request.user_id
        
        async with db.transaction():
            # 1. 환불 완료 상태 확인
            external_refund = await stripe.get_refund(
                refund_request.external_refund_id
            )
            
            if external_refund.status != 'succeeded':
                await db.update_refund_request(
                    refund_request_id,
                    status='failed',
                    rejection_reason=external_refund.failure_reason
                )
                return
            
            # 2. Payments 업데이트
            await db.update_payment(
                payment.id,
                status='refunded',
                refund_status='completed',
                refund_completed_at=NOW()
            )
            
            # 3. Credits 조정 (환불액만큼 차감)
            await db.update_credits(
                user_id=user_id,
                available_balance_delta=-refund_request.net_refund_cents
            )
            
            # 4. Transactions 기록
            await db.create_transaction(
                user_id=user_id,
                transaction_type='refund',
                amount=refund_request.net_refund_cents,
                reference_id=refund_request.id,
                reference_type='refund_request',
                description=f'Refund for payment {payment.id} (fee: {refund_request.refund_fee_cents})',
                metadata={
                    'refund_request_id': refund_request.id,
                    'fee_cents': refund_request.refund_fee_cents,
                    'net_amount': refund_request.net_refund_cents
                }
            )
            
            # 5. RefundRequest 상태 업데이트
            await db.update_refund_request(
                refund_request_id,
                status='completed'
            )
```

### 3.6 환불 API 엔드포인트

```
1. POST /v1/refunds/request
   사용자가 환불 요청
   Request: { payment_id, reason }
   Response: RefundRequest 정보

2. GET /v1/refunds/requests
   사용자 환불 요청 목록 조회
   Response: [RefundRequest, ...]

3. GET /v1/refunds/requests/{id}
   특정 환불 요청 상세 조회
   Response: RefundRequest 정보

4. POST /v1/admin/refunds/approve
   관리자가 환불 승인
   Request: { refund_request_id, approval_comment? }
   Response: { status, message }

5. POST /v1/admin/refunds/reject
   관리자가 환불 거부
   Request: { refund_request_id, rejection_reason }
   Response: { status, message }

6. GET /v1/admin/refunds/requests
   관리자 - 모든 환불 요청 조회
   Query: { status?, user_id?, created_after?, limit }
   Response: [RefundRequest, ...]
```

---

## 4️⃣ 거래 타입 체계 확장

### 4.1 현재 상태

**기존 타입** (`schema_init.sql`):
```
'purchase', 'use', 'refund', 'adjustment', 'expiration'
```

### 4.2 확장된 타입 (크레딧 복원 프로세스 포함)

```sql
transaction_type VARCHAR(50) NOT NULL CHECK (transaction_type IN (
    'purchase',      -- 크레딧 구매
    'use',          -- 비디오 생성 비용
    'refund',       -- 환불
    'adjustment',   -- 관리자 조정
    'expiration',   -- 만료
    'reservation',  -- 크레딧 예약 (NEW)
    'restoration',  -- 크레딧 복원 (NEW)
    'confirmation'  -- 예약 확정 (NEW)
))
```

### 4.3 각 거래 타입 상세

| 타입 | 발생 시점 | 금액 변화 | 참고 |
|------|----------|----------|------|
| purchase | 결제 완료 | +N | 크레딧 충전 |
| use | 비디오 생성 완료 | -N | 실제 비용 차감 |
| refund | 환불 완료 | -N | 사용자 계정에서 차감 |
| adjustment | 관리자 수동 조정 | ±N | 보정 또는 보상 |
| expiration | 크레딧 만료 | -N | 만료된 크레딧 삭제 |
| reservation | 예약 시작 | 상태 전이 | available→reserved |
| restoration | 복원 시작 | 상태 전이 | reserved→available |
| confirmation | 예약 확정 | 상태 전이 | reserved→0 |

### 4.4 거래 흐름도

```
┌─────────────┐
│ 구매 (purchase)
│ +1000 크레딧
└────────┬────┘
         │ available_balance: 1000
         ↓
┌──────────────────────┐
│ 예약 (reservation)
│ available→reserved
└────────┬─────────────┘
         │ available: 500, reserved: 500
         ↓
┌────────────────────────┐
│ API 호출
│ (트랜잭션 외부)
└────────┬───────────────┘
         │ 성공/실패
         ├─────────────┬──────────────┐
         │             │              │
    ✅ 성공        ❌ 실패      💥 에러
         ↓             ↓              ↓
    ┌────────┐  ┌──────────┐  ┌──────────┐
    │확정    │  │복원      │  │복원      │
    │(confirm│  │(restoration) (restoration)
    │ation)  │  │  (자동)     (수동)
    └────────┘  └──────────┘  └──────────┘
    reserved→0  reserved→avail available
    
    비용 차감  복원됨      복원됨
    (use)    (자동)      (수동)
```

---

## 5️⃣ 최종 SQL 마이그레이션 스크립트

### 5.1 Phase 1: Payments 테이블 확장

```sql
-- migration_001_extend_payments_for_refunds.sql

BEGIN;

-- Payments 테이블에 환불 필드 추가
ALTER TABLE payments ADD COLUMN (
    refund_amount_cents BIGINT DEFAULT 0 CHECK (refund_amount_cents >= 0),
    refund_fee_cents BIGINT DEFAULT 0 CHECK (refund_fee_cents >= 0),
    refund_status VARCHAR(50) DEFAULT NULL CHECK (refund_status IN (
        'pending', 'processing', 'completed', 'failed', 'rejected'
    )),
    refund_reason VARCHAR(255),
    refund_requested_at TIMESTAMPTZ,
    refund_processed_at TIMESTAMPTZ,
    refund_completed_at TIMESTAMPTZ,
    external_refund_id VARCHAR(255)
);

-- 인덱스 추가
CREATE INDEX idx_payments_refund_status ON payments(refund_status) 
    WHERE refund_status IS NOT NULL;

COMMIT;
```

### 5.2 Phase 2: RefundRequests 테이블 생성

```sql
-- migration_002_create_refund_requests_table.sql

BEGIN;

CREATE TABLE refund_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    payment_id UUID NOT NULL REFERENCES payments(id) ON DELETE RESTRICT,
    
    refund_amount_cents BIGINT NOT NULL CHECK (refund_amount_cents > 0),
    refund_fee_cents BIGINT NOT NULL DEFAULT 0 CHECK (refund_fee_cents >= 0),
    net_refund_cents BIGINT NOT NULL CHECK (net_refund_cents = refund_amount_cents - refund_fee_cents),
    
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN (
        'pending', 'approved', 'processing', 'completed', 'failed', 'rejected'
    )),
    
    validation_passed BOOLEAN NOT NULL DEFAULT TRUE,
    validation_errors JSONB,
    
    reason_code VARCHAR(50),
    reason_text TEXT,
    
    approved_by UUID REFERENCES users(id) ON DELETE SET NULL,
    approval_comment TEXT,
    approved_at TIMESTAMPTZ,
    
    rejection_reason TEXT,
    rejection_code VARCHAR(50),
    
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 인덱스
CREATE INDEX idx_refund_requests_user_id ON refund_requests(user_id);
CREATE INDEX idx_refund_requests_payment_id ON refund_requests(payment_id);
CREATE INDEX idx_refund_requests_status ON refund_requests(status);
CREATE INDEX idx_refund_requests_created_at ON refund_requests(created_at DESC);

COMMIT;
```

### 5.3 Phase 3: Transactions 타입 확장

```sql
-- migration_003_extend_transaction_types.sql

BEGIN;

-- transaction_type CHECK 제약 변경
ALTER TABLE transactions DROP CONSTRAINT transactions_transaction_type_check;

ALTER TABLE transactions ADD CONSTRAINT transactions_transaction_type_check 
    CHECK (transaction_type IN (
        'purchase', 'use', 'refund', 'adjustment', 'expiration',
        'reservation', 'restoration', 'confirmation'
    ));

COMMIT;
```

### 5.4 Phase 4: VideoJobs 상태값 확장

```sql
-- migration_004_extend_video_jobs_status.sql

BEGIN;

-- status CHECK 제약 변경
ALTER TABLE video_jobs DROP CONSTRAINT video_jobs_status_check;

ALTER TABLE video_jobs ADD CONSTRAINT video_jobs_status_check
    CHECK (status IN (
        'pending', 'reserved', 'queued', 'processing', 
        'completed', 'failed', 'cancelled'
    ));

COMMIT;
```

---

## 6️⃣ 구현 체크리스트

### Phase 1: 데이터베이스 마이그레이션 (1주)

- [ ] Migration 001-004 실행
- [ ] 기존 데이터 검증
- [ ] 인덱스 성능 테스트
- [ ] 백업 수행

### Phase 2: CreditService 구현 (1주)

- [ ] `reserve_credit()` 구현
- [ ] `confirm_credit()` 구현
- [ ] `release_credit()` 구현
- [ ] 동시성 테스트

### Phase 3: RefundService 구현 (1주)

- [ ] `request_refund()` 구현
- [ ] `approve_refund()` 구현
- [ ] `complete_refund()` 구현
- [ ] Webhook 처리

### Phase 4: API 엔드포인트 (1주)

- [ ] 크레딧 복원 API 테스트
- [ ] 환불 API 테스트
- [ ] 에러 처리 검증

### Phase 5: 통합 테스트 (1주)

- [ ] 엔드투엔드 시나리오 테스트
- [ ] 부하 테스트
- [ ] 보안 검증

---

## 7️⃣ 결론

### 주요 설계 결정

1. **필드명 통일**: `status` 유지 (더 유연함, DB 스키마와 일치)
2. **크레딧 복원**: Compensating Transaction 패턴 (원자성 보장, 안전함)
3. **환불 정책**: 30일 이내, 자동-수동 승인 혼합 (공정하고 효율적)

### 기대 효과

✅ **사용자 신뢰**: 크레딧 손실 방지, 투명한 환불 정책  
✅ **시스템 안정성**: 원자적 거래 처리, 명확한 상태 추적  
✅ **규정 준수**: 감사 로깅, 거래 불변성  
✅ **운영 효율**: 자동 복원, 자동 환불 승인

---

**문서 버전**: 1.0  
**상태**: 설계 완료, 구현 준비  
**다음 단계**: 마이그레이션 스크립트 실행, CreditService/RefundService 구현

