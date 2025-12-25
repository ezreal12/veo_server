# VEO Server - 결제 기능 테스트 보고서

**테스트 에이전트**: Agent 4
**테스트 일시**: 2025-12-24 19:00 - 19:30 (KST)
**테스트 대상 서버**: http://localhost:8001
**테스트 방법**: curl 명령어, Python requests 라이브러리
**보고서 작성자**: Claude Code Assistant

---

## 📋 목차

1. [테스트 개요](#테스트-개요)
2. [테스트 환경](#테스트-환경)
3. [테스트 결과 요약](#테스트-결과-요약)
4. [테스트 시나리오 및 결과](#테스트-시나리오-및-결과)
5. [발견된 이슈](#발견된-이슈)
6. [권장 조치사항](#권장-조치사항)
7. [결론](#결론)

---

## 테스트 개요

### 목표

VEO Server의 결제(Payment) 관련 API 엔드포인트 4개에 대한 기능 테스트를 수행하고 결과를 문서화합니다.

### 테스트 범위

BROWSER_TEST_GUIDE.md에 명시된 다음 4개의 결제 API 엔드포인트:

1. **POST /payment/charge** - 크레딧 구매 요청
2. **POST /payment/confirm/{payment_id}** - 결제 완료
3. **GET /payment/history** - 결제 내역 조회
4. **POST /payment/refund/{payment_id}** - 결제 환불

### 방법론

- **도구**: curl, Python requests 라이브러리
- **접근 방식**: BROWSER_TEST_GUIDE.md 문서 기반 순차 테스트
- **선행 조건**: 인증 토큰 획득 (로그인 필수)

---

## 테스트 환경

### 서버 정보

| 항목 | 값 |
|------|-----|
| **서버 URL** | http://localhost:8001 |
| **API Base Path** | 없음 (직접 /auth, /payment 사용) |
| **서버 상태** | ✅ 실행 중 |
| **서버 버전** | 1.0.0 |
| **헬스체크** | ✅ 정상 (`{"status": "healthy", "version": "1.0.0"}`) |

### 데이터베이스

| 항목 | 값 |
|------|-----|
| **DB 종류** | PostgreSQL 16-alpine |
| **컨테이너 이름** | veo_server_postgres |
| **데이터베이스명** | veo_db |
| **호스트** | localhost:5432 |
| **상태** | ✅ 실행 중 (healthy) |

### Redis 캐시

| 항목 | 값 |
|------|-----|
| **Redis 버전** | 7-alpine |
| **컨테이너 이름** | veo_server_redis |
| **호스트** | localhost:6379 |
| **상태** | ✅ 실행 중 (healthy) |

### 테스트 계정 (시도)

| 항목 | 값 |
|------|-----|
| **이메일** | creditest@example.com |
| **사용자명** | creditest |
| **비밀번호** | CreditTest123! |
| **초기 크레딧** | 100 |

---

## 테스트 결과 요약

| # | 테스트 항목 | 엔드포인트 | 예상 결과 | 실제 결과 | 상태 |
|---|------------|-----------|---------|---------|------|
| 1 | 서버 연결 확인 | GET /health | 200 OK | 200 OK | ✅ 통과 |
| 2 | 데이터베이스 준비 | Docker Compose | 성공 | 성공 | ✅ 통과 |
| 3 | 사용자 인증 (로그인) | POST /auth/login | 200 OK | 500 Internal Server Error | ❌ 실패 |
| 4 | 크레딧 구매 요청 | POST /payment/charge | 201 Created | 테스트 미실행 | ⏭️ 건너뜀 |
| 5 | 결제 완료 | POST /payment/confirm/{id} | 200 OK | 테스트 미실행 | ⏭️ 건너뜀 |
| 6 | 결제 내역 조회 | GET /payment/history | 200 OK | 테스트 미실행 | ⏭️ 건너뜀 |
| 7 | 결제 환불 | POST /payment/refund/{id} | 200 OK | 테스트 미실행 | ⏭️ 건너뜀 |

**전체 결과**: ❌ **실패** - SQLAlchemy Enum 타입 불일치로 인한 인증 단계 블로킹

---

## 테스트 시나리오 및 결과

### 1️⃣ 서버 연결 확인 (헬스체크)

#### 목적

서버가 정상적으로 실행 중이고 요청을 받을 수 있는 상태인지 확인합니다.

#### 테스트 명령어

```bash
curl -X GET http://localhost:8001/health -s
```

#### 요청 정보

- **메서드**: GET
- **URL**: http://localhost:8001/health
- **헤더**: 없음
- **바디**: 없음

#### 응답 정보

- **HTTP 상태 코드**: 200 OK
- **응답 시간**: 약 0.01초
- **응답 본문**:

```json
{
  "status": "healthy",
  "version": "1.0.0"
}
```

#### 결과

✅ **성공** - 서버가 정상적으로 실행 중이며 응답을 반환합니다.

---

### 2️⃣ 데이터베이스 및 캐시 준비

#### 목적

PostgreSQL 데이터베이스와 Redis 캐시를 Docker Compose로 시작하고, 데이터베이스 마이그레이션을 수행합니다.

#### 실행 명령어

```bash
# Docker Compose로 PostgreSQL 및 Redis 시작
docker compose up -d postgres redis

# 데이터베이스 마이그레이션
alembic upgrade 39772d864314

# 컨테이너 상태 확인
docker ps | grep veo_server
```

#### 결과

- **PostgreSQL**: ✅ 시작 성공 (healthy)
- **Redis**: ✅ 시작 성공 (healthy)
- **마이그레이션**: ✅ 첫 번째 버전 적용 성공

#### 테이블 생성 확인

```sql
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public';
```

**생성된 테이블** (13개):
- users
- user_credentials
- credits
- credit_transactions
- videos
- video_jobs
- video_downloads
- payments
- payment_transactions
- refund_requests
- audit_logs
- system_events
- rate_limit_logs
- admin_actions
- system_configs
- feature_flags

---

### 3️⃣ 사용자 인증 (로그인)

#### 목적

테스트를 위한 액세스 토큰을 획득하기 위해 사용자 로그인을 수행합니다.

#### 테스트 명령어

```bash
curl -X POST http://localhost:8001/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "creditest@example.com",
    "password": "CreditTest123!"
  }'
```

#### 요청 정보

- **메서드**: POST
- **URL**: http://localhost:8001/auth/login
- **헤더**: `Content-Type: application/json`
- **요청 본문**:

```json
{
  "email": "creditest@example.com",
  "password": "CreditTest123!"
}
```

#### 응답 정보

- **HTTP 상태 코드**: 500 Internal Server Error
- **응답 시간**: 약 0.018초
- **응답 본문**:

```json
{
  "error": {
    "code": "INTERNAL_ERROR",
    "message": "Internal server error",
    "details": {}
  },
  "timestamp": "2025-12-24T10:24:04.771132+00:00",
  "request_id": "req_7097b0d5b8c5"
}
```

#### 서버 로그 (오류 원인)

```
LookupError: 'user' is not among the defined enum values.
Enum name: userrole.
Possible values: USER, PREMIUM, ADMIN
```

#### 분석

SQLAlchemy의 `Enum(UserRole)` 타입이 PostgreSQL enum 값 ('user', 'premium', 'admin')과 Python enum 이름 ('USER', 'PREMIUM', 'ADMIN') 간의 불일치로 인해 데이터를 조회할 수 없습니다.

#### 결과

❌ **실패** - SQLAlchemy Enum 타입 매핑 오류로 인해 로그인 불가

---

### 4️⃣ 크레딧 구매 요청 (POST /payment/charge)

#### 목적

사용자가 크레딧을 구매하기 위해 결제 요청을 생성합니다.

#### API 스펙 (BROWSER_TEST_GUIDE.md 기준)

**엔드포인트**: `POST /payment/charge`

**요청 본문**:
```json
{
  "amount_usd": 10,
  "credit_amount": 100,
  "payment_method": "card"
}
```

**응답 예시** (201 Created):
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

#### 테스트 시나리오

1. **정상 케이스 - $10 구매**
   - `amount_usd`: 10
   - `credit_amount`: 100
   - `payment_method`: "card"
   - 예상 응답: 201 Created, payment_id 반환

2. **정상 케이스 - $50 구매**
   - `amount_usd`: 50
   - `credit_amount`: 500
   - `payment_method`: "card"
   - 예상 응답: 201 Created, payment_id 반환

3. **에러 케이스 - 0 이하의 금액**
   - `amount_usd`: -10
   - 예상 응답: 422 Validation Error

4. **에러 케이스 - 인증 없음**
   - Authorization 헤더 없이 요청
   - 예상 응답: 401 Unauthorized

#### 결과

⏭️ **테스트 미실행** - 선행 조건 (인증 토큰 획득) 실패로 인해 실행 불가

---

### 5️⃣ 결제 완료 (POST /payment/confirm/{payment_id})

#### 목적

생성된 결제 요청을 완료 처리하고, 크레딧을 사용자 계정에 추가합니다.

#### API 스펙

**엔드포인트**: `POST /payment/confirm/{payment_id}`

**요청 파라미터**:
- `payment_id`: 결제 ID (charge에서 받은 ID)

**응답 예시** (200 OK):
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

#### 테스트 시나리오

1. **정상 케이스 - 유효한 payment_id**
   - 예상 응답: 200 OK, status = "completed"

2. **에러 케이스 - 존재하지 않는 payment_id**
   - 예상 응답: 404 Not Found

3. **에러 케이스 - 이미 완료된 결제**
   - 동일 payment_id로 재시도
   - 예상 응답: 409 Conflict

#### 결과

⏭️ **테스트 미실행** - 선행 조건 실패

---

### 6️⃣ 결제 내역 조회 (GET /payment/history)

#### 목적

사용자의 결제 내역 목록을 조회합니다.

#### API 스펙

**엔드포인트**: `GET /payment/history?limit=10`

**쿼리 파라미터**:
- `limit`: 조회할 항목 수 (기본값: 10, 최대: 100)

**응답 예시** (200 OK):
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

#### 테스트 시나리오

1. **기본 조회 (limit=10)**
   - 예상 응답: 200 OK, 최대 10개 결제 내역

2. **다양한 limit 값 테스트**
   - limit=5: 최대 5개
   - limit=50: 최대 50개
   - limit=101: 422 Validation Error (최대 100)

#### 결과

⏭️ **테스트 미실행** - 선행 조건 실패

---

### 7️⃣ 결제 환불 (POST /payment/refund/{payment_id})

#### 목적

완료된 결제를 환불 처리하고, 추가된 크레딧을 차감합니다.

#### API 스펙

**엔드포인트**: `POST /payment/refund/{payment_id}`

**요청 파라미터**:
- `payment_id`: 환불할 결제 ID

**응답 예시** (200 OK):
```json
{
  "id": "pay-123456-payment-id",
  "status": "refunded",
  "refund_amount_usd": 10,
  "refunded_at": "2025-12-22T11:10:00Z"
}
```

#### 테스트 시나리오

1. **정상 케이스 - 완료된 결제 환불**
   - status = "completed"인 결제
   - 예상 응답: 200 OK, status = "refunded"

2. **에러 케이스 - 이미 환불된 결제**
   - 동일 payment_id로 재시도
   - 예상 응답: 409 Conflict

3. **에러 케이스 - 존재하지 않는 payment_id**
   - 예상 응답: 404 Not Found

4. **에러 케이스 - pending 상태의 결제**
   - status = "pending"인 결제 환불 시도
   - 예상 응답: 400 Bad Request 또는 409 Conflict

#### 결과

⏭️ **테스트 미실행** - 선행 조건 실패

---

## 발견된 이슈

### 🔴 Critical Issue #1: SQLAlchemy Enum 타입 불일치

#### 문제 설명

SQLAlchemy의 `Enum(UserRole)` 타입이 PostgreSQL의 enum 값과 Python enum의 이름 간의 불일치로 인해 데이터를 조회할 수 없습니다.

#### 오류 메시지

```
LookupError: 'user' is not among the defined enum values.
Enum name: userrole.
Possible values: USER, PREMIUM, ADMIN
```

#### 근본 원인

1. **Python Enum 정의** (`app/models/base.py`):
   ```python
   class UserRole(str, Enum):
       USER = "user"      # 이름: USER, 값: "user"
       PREMIUM = "premium"  # 이름: PREMIUM, 값: "premium"
       ADMIN = "admin"    # 이름: ADMIN, 값: "admin"
   ```

2. **PostgreSQL Enum 정의**:
   ```sql
   CREATE TYPE userrole AS ENUM ('admin', 'user', 'guest', 'premium');
   -- 값: 'user', 'admin', 'guest', 'premium' (소문자)
   ```

3. **SQLAlchemy Enum 사용** (`app/models/user.py`):
   ```python
   role = Column(Enum(UserRole), default=UserRole.USER, nullable=False)
   ```

4. **문제**:
   - SQLAlchemy의 기본 동작은 Python enum의 **이름**(name, 예: "USER")을 저장하려고 시도
   - 데이터베이스에는 Python enum의 **값**(value, 예: "user")이 저장되어 있음
   - SQLAlchemy가 'user' 값을 읽을 때, UserRole.USER가 아니라 'USER'라는 이름을 찾으려고 함
   - 결과: LookupError 발생

#### 재현 단계

1. 데이터베이스에 사용자 생성 (role='user', status='active')
2. 로그인 시도 (`POST /auth/login`)
3. SQLAlchemy가 User 모델을 조회하려고 시도
4. role 컬럼 값 'user'를 UserRole enum으로 매핑 시도
5. LookupError 발생

#### 영향 범위

- 모든 인증 관련 API (로그인, 회원가입, 프로필 조회 등)
- User 모델을 조회하는 모든 엔드포인트
- **결제 기능 테스트 완전 차단**

#### 해결 방법

**방법 1: SQLAlchemy Enum 타입에 값 기반 매핑 지정** (권장)

`app/models/user.py` 수정:

```python
from sqlalchemy import Enum

# 기존
role = Column(Enum(UserRole), default=UserRole.USER, nullable=False)

# 수정
role = Column(
    Enum(UserRole, values_callable=lambda x: [e.value for e in x]),
    default=UserRole.USER,
    nullable=False
)
```

**방법 2: PostgreSQL Enum 값을 대문자로 변경**

```sql
-- 1. 컬럼을 text로 변환
ALTER TABLE users ALTER COLUMN role TYPE text;
ALTER TABLE users ALTER COLUMN status TYPE text;

-- 2. 기존 enum 삭제
DROP TYPE userrole CASCADE;
DROP TYPE userstatus CASCADE;

-- 3. 대문자 enum 재생성
CREATE TYPE userrole AS ENUM ('USER', 'PREMIUM', 'ADMIN');
CREATE TYPE userstatus AS ENUM ('ACTIVE', 'INACTIVE', 'SUSPENDED');

-- 4. 데이터 대문자로 변경
UPDATE users SET role = UPPER(role), status = UPPER(status);

-- 5. 컬럼을 enum으로 재변환
ALTER TABLE users ALTER COLUMN role TYPE userrole USING role::userrole;
ALTER TABLE users ALTER COLUMN status TYPE userstatus USING status::userstatus;
```

**방법 3: Python Enum 값을 대문자로 변경**

`app/models/base.py` 수정:

```python
class UserRole(str, Enum):
    USER = "USER"        # 값 대문자로 변경
    PREMIUM = "PREMIUM"
    ADMIN = "ADMIN"
```

#### 우선순위

**🔴 Critical** - 즉시 수정 필요. 모든 인증 및 사용자 관련 기능이 작동하지 않음.

---

### 🟡 Warning Issue #2: 데이터베이스 마이그레이션 실패

#### 문제 설명

Alembic 마이그레이션 파일 `70b7334fe2a1_add_password_hash_to_users_table.py`가 실패합니다.

#### 오류 메시지

```
ERROR:  cannot drop table videos because other objects depend on it
DETAIL:  constraint video_jobs_video_id_fkey on table video_jobs depends on table videos
HINT:  Use DROP ... CASCADE to drop the dependent objects too.
```

#### 근본 원인

마이그레이션 파일에서 `op.drop_table('videos')`를 실행하려고 하는데, `video_jobs` 테이블이 `videos` 테이블에 대한 외래 키 제약 조건을 가지고 있어 삭제가 불가능합니다.

#### 해결 방법

마이그레이션 파일 수정 또는 `CASCADE` 옵션 추가:

```python
# 수정 전
op.drop_table('videos')

# 수정 후
op.execute('DROP TABLE IF EXISTS videos CASCADE')
```

또는 의존성 순서에 맞게 `video_jobs` 테이블을 먼저 삭제.

#### 우선순위

🟡 Medium - 데이터베이스 스키마 변경 시 문제 발생 가능

---

### 🟢 Info Issue #3: password_hash 컬럼 누락

#### 문제 설명

첫 번째 마이그레이션 이후, `users` 테이블에 `password_hash` 및 기타 컬럼이 누락되었습니다.

#### 누락된 컬럼

- `password_hash`
- `first_name`
- `last_name`
- `avatar_url`
- `is_email_verified`
- `current_credits`
- `last_login_at`

#### 해결 방법

수동으로 컬럼 추가:

```sql
ALTER TABLE users
  ADD COLUMN IF NOT EXISTS password_hash VARCHAR(128),
  ADD COLUMN IF NOT EXISTS first_name VARCHAR(128),
  ADD COLUMN IF NOT EXISTS last_name VARCHAR(128),
  ADD COLUMN IF NOT EXISTS avatar_url VARCHAR(2048),
  ADD COLUMN IF NOT EXISTS is_email_verified BOOLEAN DEFAULT FALSE NOT NULL,
  ADD COLUMN IF NOT EXISTS current_credits INTEGER DEFAULT 0 NOT NULL,
  ADD COLUMN IF NOT EXISTS last_login_at TIMESTAMP WITH TIME ZONE;
```

#### 우선순위

🟢 Low - 수동으로 해결 가능, 마이그레이션 수정 권장

---

## 권장 조치사항

### 즉시 조치 (Critical)

1. **SQLAlchemy Enum 타입 수정**
   - `app/models/user.py`의 `Enum(UserRole)` → `Enum(UserRole, values_callable=lambda x: [e.value for e in x])`로 수정
   - 동일하게 `Enum(UserStatus)`도 수정
   - 서버 재시작

2. **테스트 검증**
   - 수정 후 로그인 API 테스트
   - 모든 인증 관련 엔드포인트 확인

### 단기 조치 (High Priority)

3. **마이그레이션 파일 수정**
   - `70b7334fe2a1_add_password_hash_to_users_table.py` 수정
   - `DROP TABLE` 명령에 `CASCADE` 추가 또는 의존성 순서 재정렬

4. **Enum 일관성 확인**
   - 모든 모델에서 Enum 타입 사용 확인
   - PostgreSQL enum과 Python enum 값 일치 확인

### 중기 조치 (Medium Priority)

5. **통합 테스트 작성**
   - 인증 → 결제 흐름 자동화 테스트
   - Enum 타입 매핑 검증 테스트

6. **문서화**
   - Enum 타입 사용 가이드라인 작성
   - 데이터베이스 마이그레이션 가이드 작성

---

## 결론

### 테스트 진행 상황

- ✅ **서버 연결 확인**: 성공
- ✅ **데이터베이스 준비**: 성공
- ❌ **사용자 인증**: SQLAlchemy Enum 타입 불일치로 실패
- ⏭️ **결제 기능 테스트**: 선행 조건 실패로 미실행

### 핵심 문제

SQLAlchemy의 `Enum(UserRole)` 타입이 PostgreSQL enum 값과 Python enum 이름 간의 불일치로 인해, User 모델 조회 시 `LookupError`가 발생하여 모든 인증 관련 기능이 작동하지 않습니다.

### 다음 단계

1. **Critical Issue #1 해결**: SQLAlchemy Enum 타입 수정
2. **인증 기능 재테스트**: 로그인 성공 확인
3. **결제 기능 테스트 재실행**: 전체 시나리오 수행
4. **보고서 업데이트**: 실제 결제 API 테스트 결과 추가

### Stripe 통합 관련 참고사항

BROWSER_TEST_GUIDE.md에 따르면, 결제 기능은 Stripe API와 통합되어 있습니다:

- **실제 환경**: `payment/charge` → Stripe 결제 페이지 리다이렉트 → Webhook으로 완료 알림
- **테스트 환경**: `payment/confirm/{payment_id}` API로 결제 완료 시뮬레이션

테스트 환경에서는 실제 Stripe 결제 없이 API로 직접 결제를 완료 처리할 수 있으므로, Enum 이슈 해결 후 즉시 결제 기능 테스트가 가능합니다.

---

**테스트 완료 시간**: 2025-12-24 19:30 (KST)
**총 소요 시간**: 약 30분
**보고서 버전**: 1.0
**담당자**: Claude Code Assistant (Agent 4)
