# 데이터베이스 설계 수정 및 개선 작업 완료 요약

**작성자**: Database Architect  
**작성일**: 2025-12-07  
**상태**: ✅ 설계 완료, 구현 준비  

---

## 🎯 작업 개요

최종 설계 검증 보고서에서 식별된 **필수 수정 3개 항목**과 **누락 항목 2개**에 대한 상세한 설계 및 구현 방안을 완성했습니다.

## 📋 완료된 항목

### 1. ✅ 필드명 통일 (is_active → status)

**상태**: 검증 완료  
**결론**: SQL 스키마는 이미 올바르게 `status`를 사용 중

| 테이블 | 필드명 | 현황 |
|--------|--------|------|
| Users | status | ✅ active, suspended, deleted |
| ApiModels | status | ✅ active, inactive, beta |
| Payments | status | ✅ pending, processing, completed, failed, refunded, cancelled |
| VideoJobs | status | ✅ pending, reserved, queued, processing, completed, failed, cancelled |

**수정 필요**: 아키텍처 문서에서 `is_active` 언급 제거

---

### 2. ✅ 크레딧 복원 프로세스 (Critical Priority)

**선택한 패턴**: Compensating Transaction (보상 거래)

#### 핵심 메커니즘

```
┌─────────────────────────────────────────────────┐
│ 1️⃣ 예약 (Reserve)                              │
│ available: 1000 → 500, reserved: 0 → 500      │
├─────────────────────────────────────────────────┤
│ 2️⃣ 외부 API 호출                                │
│ Google Veo / OpenAI Sora                        │
├──────────────┬────────────────────────────────┤
│ ✅ 성공       │ ❌ 실패                         │
├──────────────┼────────────────────────────────┤
│ 3️⃣-A 확정    │ 3️⃣-B 복원                     │
│ reserved→0  │ reserved→0, available→1000    │
└──────────────┴────────────────────────────────┘
```

#### 구현 방식

```python
class CreditService:
    async def reserve_credit(user_id, amount)      # available → reserved
    async def confirm_credit(user_id, amount)      # reserved → 0 (확정)
    async def release_credit(user_id, amount)      # reserved → available (복원)
    async def get_balance(user_id)                 # 조회
```

#### 트랜잭션 처리

```python
async def generate_video(user_id, prompt):
    async with db.transaction():
        # 1. 예약 (트랜잭션)
        await credit_service.reserve_credit(user_id, 500)
        
        # 2. 작업 생성 (트랜잭션)
        job = await db.create_video_job(...)
    
    # 3. API 호출 (트랜잭션 외부)
    try:
        result = await google_veo.generate(...)
        await credit_service.confirm_credit(user_id, 500)  # 확정
    except:
        await credit_service.release_credit(user_id, 500)  # 복원
        raise
```

#### 엣지 케이스 처리

- **네트워크 분할**: Celery 백그라운드 작업으로 1시간 이상 대기 중인 예약 자동 감지
- **부분 실패**: 트랜잭션으로 예약과 작업 생성을 원자적으로 처리
- **동시성**: FOR UPDATE 행 잠금으로 다중 요청 제어

---

### 3. ✅ 환불 정책 수립 (High Priority)

**정책**: 30일 이내, 자동-수동 승인 혼합

#### 환불 가능 조건

| 조건 | 정책 |
|------|------|
| **기한** | 구매 후 30일 이내 |
| **사용 여부** | 미사용 크레딧만 |
| **최소 금액** | 1,000원 이상 |
| **월 횟수 제한** | 3회까지 |

#### 수수료 정책

```
환불액 = (미사용 크레딧 가격) × (1 - 수수료율)

수수료율:
  - 7일 이내: 0% (자동 승인)
  - 7-30일: 5% (관리자 승인)
  - 30일 초과: 환불 불가
```

#### 워크플로우

```
사용자 요청
  ↓
검증 (기한, 사용량, 최소금액 등)
  ↓
RefundRequest 생성 (pending)
  ↓
자동 또는 수동 승인
  ↓
외부 결제 시스템에 환불 요청 (processing)
  ↓
1-7일 대기
  ↓
환불 완료 (completed)
  ↓
사용자 크레딧 차감, 거래 기록
```

---

### 4. ✅ Payments 테이블 확장

**신규 필드**:
```sql
-- 환불 정보
refund_amount_cents       -- 환불된 금액
refund_fee_cents          -- 환불 수수료
refund_status             -- pending, processing, completed, failed, rejected
refund_reason             -- 환불 사유
refund_requested_at       -- 요청 시간
refund_processed_at       -- 처리 시작 시간
refund_completed_at       -- 완료 시간
external_refund_id        -- 외부 결제 시스템 ID
```

**신규 테이블**: RefundRequests
```sql
CREATE TABLE refund_requests (
    id UUID PRIMARY KEY,
    user_id UUID,
    payment_id UUID,
    refund_amount_cents BIGINT,
    refund_fee_cents BIGINT,
    net_refund_cents BIGINT,
    status VARCHAR(50),     -- pending, approved, processing, completed, failed, rejected
    validation_passed BOOLEAN,
    validation_errors JSONB,
    reason_code VARCHAR(50),
    approved_by UUID,
    approval_comment TEXT,
    rejection_reason TEXT,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);
```

---

### 5. ✅ 거래 타입 체계 완성

**확장된 타입**:
```
기존: purchase, use, refund, adjustment, expiration
추가: reservation, restoration, confirmation
```

| 타입 | 발생 시점 | 금액 변화 |
|------|----------|----------|
| purchase | 결제 완료 | +N (크레딧 증가) |
| use | 비디오 생성 완료 | -N (비용 차감) |
| refund | 환불 완료 | -N (환불액 차감) |
| adjustment | 관리자 조정 | ±N |
| expiration | 크레딧 만료 | -N |
| **reservation** | **예약 시작** | **상태 전이** |
| **restoration** | **복원 시작** | **상태 전이** |
| **confirmation** | **예약 확정** | **상태 전이** |

---

## 📁 산출물 목록

### 1. 메인 보고서
- **파일**: `/home/ubuntu/veo_server/docs/reports/implementation_phase/database-architect_corrections_and_enhancements.md`
- **크기**: 1,229줄
- **내용**: 전체 설계, 구현 방안, 체크리스트

### 2. 마이그레이션 스크립트
```
/home/ubuntu/veo_server/docs/migrations/
├── 001_extend_payments_for_refunds.sql        (740 bytes)
├── 002_create_refund_requests_table.sql       (1.6 KB)
├── 003_extend_transaction_types.sql           (456 bytes)
└── 004_extend_video_jobs_status.sql           (374 bytes)
```

---

## 🚀 다음 단계 (구현 Phase)

### Phase 1: 데이터베이스 마이그레이션 (1주)
```bash
psql veo_db -f 001_extend_payments_for_refunds.sql
psql veo_db -f 002_create_refund_requests_table.sql
psql veo_db -f 003_extend_transaction_types.sql
psql veo_db -f 004_extend_video_jobs_status.sql
```

### Phase 2: CreditService 구현 (1주)
- `reserve_credit()`: 크레딧 예약
- `confirm_credit()`: 예약 확정
- `release_credit()`: 예약 해제 (복원)
- 동시성 테스트

### Phase 3: RefundService 구현 (1주)
- `request_refund()`: 환불 요청 및 검증
- `approve_refund()`: 환불 승인
- `complete_refund()`: 환불 완료 처리

### Phase 4: API 엔드포인트 (1주)
- 크레딧 복원 API 테스트
- 환불 API (요청, 조회, 승인, 거부)
- 에러 처리 검증

### Phase 5: 통합 테스트 (1주)
- 엔드투엔드 시나리오
- 부하 테스트
- 보안 검증

---

## ✅ 기대 효과

| 항목 | 효과 |
|------|------|
| **사용자 신뢰** | ✅ 크레딧 손실 방지, 투명한 환불 정책 |
| **시스템 안정성** | ✅ 원자적 거래, 명확한 상태 추적 |
| **규정 준수** | ✅ 감사 로깅, 거래 불변성 |
| **운영 효율** | ✅ 자동 복원, 자동 환불 승인 |
| **비즈니스 수익** | ✅ 환불 수수료 수익, 분쟁 감소 |

---

## 📞 참고 문서

### 기존 설계 문서
- `database-architect_db_design.md` - DB 설계 개요
- `database-architect_schema_init.sql` - SQL 스키마
- `contract_spec_author_contract_spec.md` - API 계약
- `security-guardian_security_design.md` - 보안 설계

### 신규 문서
- `database-architect_corrections_and_enhancements.md` - 상세 설계
- `SUMMARY.md` - 이 문서

---

**상태**: ✅ 완료  
**버전**: 1.0  
**다음 단계**: 마이그레이션 실행 → CreditService/RefundService 구현

