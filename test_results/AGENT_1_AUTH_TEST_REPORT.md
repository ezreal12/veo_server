# VEO Server - 인증 기능 테스트 보고서

**테스트 에이전트**: Agent 1
**테스트 일시**: 2025-12-24 19:14 (KST)
**테스트 대상 서버**: http://localhost:8001
**테스트 방법**: curl 명령어 및 Python requests 라이브러리
**보고서 작성자**: Claude Code Assistant

---

## 📋 목차

1. [테스트 개요](#테스트-개요)
2. [테스트 환경](#테스트-환경)
3. [테스트 결과 요약](#테스트-결과-요약)
4. [상세 테스트 기록](#상세-테스트-기록)
5. [발견된 이슈](#발견된-이슈)
6. [권장 조치사항](#권장-조치사항)
7. [참고 자료](#참고-자료)

---

## 테스트 개요

### 목표
VEO Server의 인증(Authentication) 관련 API 엔드포인트 5개에 대한 기능 테스트를 수행하고 결과를 문서화합니다.

### 테스트 범위
다음 5개의 인증 API 엔드포인트:
1. **POST /auth/register** - 회원가입
2. **POST /auth/login** - 로그인
3. **GET /auth/me** - 내 프로필 조회
4. **POST /auth/refresh** - 토큰 갱신
5. **POST /auth/logout** - 로그아웃

### 방법론
- **도구**: curl, Python requests 라이브러리
- **접근 방식**: BROWSER_TEST_GUIDE.md 문서 기반 순차 테스트
- **로그 수집**: 서버 로그 실시간 모니터링

---

## 테스트 환경

### 서버 정보
| 항목 | 값 |
|------|-----|
| **서버 URL** | http://localhost:8001 |
| **API Base Path** | /api/v1 |
| **서버 상태** | ✅ 실행 중 (프로세스 ID: 201041, 201051) |
| **서버 버전** | 1.0.0 |
| **헬스체크** | ✅ 정상 (`{"status": "healthy", "version": "1.0.0"}`) |

### 데이터베이스
| 항목 | 값 |
|------|-----|
| **DB 종류** | PostgreSQL |
| **연결 방식** | asyncpg (SQLAlchemy 비동기) |
| **데이터베이스명** | veo_db |
| **호스트** | localhost:5432 |

### 테스트 계정
| 항목 | 값 |
|------|-----|
| **이메일** | agent1_test_1766571289@example.com |
| **사용자명** | agent1test1766571289 |
| **비밀번호** | SecurePass123! |

---

## 테스트 결과 요약

| # | 테스트 항목 | 엔드포인트 | 예상 결과 | 실제 결과 | 상태 |
|---|------------|-----------|---------|---------|------|
| 1 | 서버 연결 확인 | GET /health | 200 OK | 200 OK | ✅ 통과 |
| 2 | 회원가입 | POST /auth/register | 201 Created | 500 Internal Server Error | ❌ 실패 |
| 3 | 로그인 | POST /auth/login | 200 OK | 테스트 미실행 | ⏭️ 건너뜀 |
| 4 | 프로필 조회 | GET /auth/me | 200 OK | 테스트 미실행 | ⏭️ 건너뜀 |
| 5 | 토큰 갱신 | POST /auth/refresh | 200 OK | 테스트 미실행 | ⏭️ 건너뜀 |
| 6 | 로그아웃 | POST /auth/logout | 200 OK | 테스트 미실행 | ⏭️ 건너뜀 |

**전체 결과**: ❌ **실패** - 회원가입 단계에서 데이터베이스 스키마 오류로 인해 후속 테스트 진행 불가

---

## 상세 테스트 기록

### 1️⃣ 서버 연결 확인 (헬스체크)

#### 목적
서버가 정상적으로 실행 중이고 요청을 받을 수 있는 상태인지 확인합니다.

#### 테스트 명령어
```bash
curl -X GET http://localhost:8001/health -s -w "\nHTTP: %{http_code}\n"
```

#### 요청 정보
- **메서드**: GET
- **URL**: http://localhost:8001/health
- **헤더**: (없음)
- **바디**: (없음)

#### 실제 응답
```json
{
  "status": "healthy",
  "version": "1.0.0"
}
```

#### HTTP 상태 코드
**200 OK**

#### 테스트 결과
✅ **성공** - 서버가 정상적으로 응답하고 있습니다.

#### 타임스탬프
2025-12-24 19:08:42 (KST)

---

### 2️⃣ 회원가입 (POST /auth/register)

#### 목적
새로운 사용자 계정을 생성합니다.

#### 테스트 명령어
```bash
curl -X POST http://localhost:8001/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "agent1_test_1766571289@example.com",
    "password": "SecurePass123!",
    "username": "agent1test1766571289"
  }' \
  -s -w "\nHTTP: %{http_code}\n"
```

#### 요청 정보
- **메서드**: POST
- **URL**: http://localhost:8001/auth/register
- **헤더**:
  - `Content-Type: application/json`

#### 요청 바디
```json
{
  "email": "agent1_test_1766571289@example.com",
  "password": "SecurePass123!",
  "username": "agent1test1766571289"
}
```

#### 실제 응답
```json
{
  "error": {
    "code": "INTERNAL_ERROR",
    "message": "Internal server error",
    "details": {}
  },
  "timestamp": "2025-12-24T10:14:49.295015+00:00",
  "request_id": "req_54a6991a5337"
}
```

#### HTTP 상태 코드
**500 Internal Server Error**

#### 서버 로그 (에러 상세)
```
sqlalchemy.exc.ProgrammingError: (sqlalchemy.dialects.postgresql.asyncpg.ProgrammingError)
<class 'asyncpg.exceptions.UndefinedColumnError'>: column users.password_hash does not exist

[SQL: SELECT users.email, users.username, users.password_hash, users.first_name,
users.last_name, users.avatar_url, users.role, users.status, users.is_email_verified,
users.current_credits, users.last_login_at, users.id, users.created_at, users.updated_at
FROM users
WHERE users.email = $1::VARCHAR]

[parameters: ('agent1_test_1766571289@example.com',)]
```

#### 테스트 결과
❌ **실패** - 데이터베이스 스키마 오류

#### 실패 원인
데이터베이스 `users` 테이블에 `password_hash` 컬럼이 존재하지 않습니다.

#### 타임스탬프
2025-12-24 19:14:49 (KST)

---

### 3️⃣ 로그인 (POST /auth/login)

#### 테스트 상태
⏭️ **건너뜀** - 회원가입 단계 실패로 인해 테스트 계정이 생성되지 않아 로그인 테스트를 진행할 수 없습니다.

#### 예상 테스트 명령어
```bash
curl -X POST http://localhost:8001/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "agent1_test_1766571289@example.com",
    "password": "SecurePass123!"
  }'
```

---

### 4️⃣ 내 프로필 조회 (GET /auth/me)

#### 테스트 상태
⏭️ **건너뜀** - 로그인 단계가 실행되지 않아 access_token을 획득할 수 없어 프로필 조회 테스트를 진행할 수 없습니다.

#### 예상 테스트 명령어
```bash
curl -X GET http://localhost:8001/auth/me \
  -H "Authorization: Bearer {access_token}" \
  -H "Content-Type: application/json"
```

---

### 5️⃣ 토큰 갱신 (POST /auth/refresh)

#### 테스트 상태
⏭️ **건너뜀** - 로그인 단계가 실행되지 않아 refresh_token을 획득할 수 없어 토큰 갱신 테스트를 진행할 수 없습니다.

#### 예상 테스트 명령어
```bash
curl -X POST http://localhost:8001/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "{refresh_token}"
  }'
```

---

### 6️⃣ 로그아웃 (POST /auth/logout)

#### 테스트 상태
⏭️ **건너뜀** - 로그인 단계가 실행되지 않아 access_token을 획득할 수 없어 로그아웃 테스트를 진행할 수 없습니다.

#### 예상 테스트 명령어
```bash
curl -X POST http://localhost:8001/auth/logout \
  -H "Authorization: Bearer {access_token}"
```

---

## 발견된 이슈

### 🔴 Critical Issue #1: 데이터베이스 스키마 불일치

#### 이슈 요약
User 모델(SQLAlchemy)에는 `password_hash` 컬럼이 정의되어 있으나, 실제 PostgreSQL 데이터베이스의 `users` 테이블에는 해당 컬럼이 존재하지 않습니다.

#### 영향도
**매우 높음** - 모든 인증 기능(회원가입, 로그인)이 작동하지 않습니다.

#### 상세 설명

**1. 모델 정의** (`/home/ubuntu/veo_server/app/models/user.py`):
```python
class User(BaseModel):
    __tablename__ = "users"

    email = Column(String(254), unique=True, nullable=False)
    username = Column(String(32), unique=True, nullable=False)
    password_hash = Column(String(128), nullable=False)  # ← 모델에 정의됨
    first_name = Column(String(128), nullable=True)
    # ... 나머지 필드
```

**2. 데이터베이스 실제 상태**:
- `password_hash` 컬럼이 `users` 테이블에 존재하지 않음
- SQLAlchemy가 SELECT 쿼리 실행 시 해당 컬럼을 조회하려 하지만 에러 발생

**3. 에러 메시지**:
```
asyncpg.exceptions.UndefinedColumnError: column users.password_hash does not exist
```

#### 근본 원인
Git 커밋 히스토리에 따르면 최근에 "migration: add password_hash column to users table" 마이그레이션이 커밋되었으나, **Alembic 마이그레이션이 데이터베이스에 적용되지 않은 상태**로 추정됩니다.

**Git 커밋 기록**:
```
e64041e migration: add password_hash column to users table
b58622c fix: resolve GUID TypeDecorator infinite recursion error
2133e0c fix(payments): 결제 히스토리 JSON 직렬화 수정
```

#### 재현 경로
1. POST /auth/register 엔드포인트 호출
2. AuthService.register() 메서드 실행
3. `await self.db.execute(select(User).where(User.email == req.email))` 쿼리 실행
4. SQLAlchemy가 `users.password_hash` 컬럼을 SELECT 절에 포함
5. PostgreSQL이 컬럼 미존재 에러 반환
6. 500 Internal Server Error 응답

#### 영향받는 엔드포인트
- ❌ POST /auth/register (회원가입)
- ❌ POST /auth/login (로그인) - User 조회 시 동일 에러 예상
- ❌ GET /auth/me (프로필 조회) - User 조회 시 동일 에러 예상
- ❌ POST /auth/refresh (토큰 갱신) - User 조회 시 동일 에러 예상

---

## 권장 조치사항

### 1️⃣ 즉시 조치 (Critical)

**Alembic 마이그레이션 적용**

데이터베이스 스키마를 코드와 동기화해야 합니다.

#### 방법 A: 최신 마이그레이션 적용
```bash
cd /home/ubuntu/veo_server
source venv/bin/activate
alembic upgrade head
```

#### 방법 B: 특정 마이그레이션 확인 및 적용
```bash
# 1. 현재 마이그레이션 상태 확인
alembic current

# 2. 대기 중인 마이그레이션 확인
alembic history

# 3. password_hash 추가 마이그레이션 적용
alembic upgrade +1
```

#### 방법 C: 수동으로 컬럼 추가 (긴급 임시 조치)
```sql
-- PostgreSQL 콘솔에서 직접 실행
ALTER TABLE users ADD COLUMN password_hash VARCHAR(128) NOT NULL DEFAULT '';

-- 또는 기본값 없이 (기존 데이터가 없는 경우)
ALTER TABLE users ADD COLUMN password_hash VARCHAR(128);
```

### 2️⃣ 검증 절차

마이그레이션 적용 후 다음 명령어로 검증:

```bash
# 1. 데이터베이스 컬럼 확인
psql -h localhost -U postgres -d veo_db -c "\d users"

# 2. 서버 재시작
pkill -f "uvicorn.*8001"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload

# 3. 회원가입 재테스트
curl -X POST http://localhost:8001/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test_verification@example.com",
    "password": "SecurePass123!",
    "username": "testuser123"
  }'

# 예상 결과: 201 Created
```

### 3️⃣ 장기 조치 (프로세스 개선)

1. **CI/CD 파이프라인 구축**
   - 배포 전 자동으로 마이그레이션 실행
   - 스키마 검증 테스트 추가

2. **개발 환경 동기화**
   - 코드 변경 시 마이그레이션 스크립트 자동 생성
   - `alembic revision --autogenerate` 활용

3. **프로덕션 배포 체크리스트**
   ```
   [ ] 코드 리뷰 완료
   [ ] 마이그레이션 스크립트 확인
   [ ] 테스트 환경에서 마이그레이션 테스트
   [ ] 프로덕션 DB 백업
   [ ] 마이그레이션 적용
   [ ] 헬스체크 및 스모크 테스트
   ```

---

## 참고 자료

### 테스트 관련 파일

| 파일 경로 | 설명 |
|----------|------|
| `/home/ubuntu/veo_server/docs/BROWSER_TEST_GUIDE.md` | 원본 테스트 가이드 문서 |
| `/home/ubuntu/veo_server/app/routers/auth.py` | 인증 라우터 구현 |
| `/home/ubuntu/veo_server/app/services/auth.py` | 인증 서비스 로직 |
| `/home/ubuntu/veo_server/app/models/user.py` | User 모델 정의 |
| `/home/ubuntu/veo_server/app/schemas/auth.py` | 인증 요청/응답 스키마 |
| `/tmp/veo_server_payment.log` | 서버 로그 파일 |

### 마이그레이션 파일 위치
```
/home/ubuntu/veo_server/alembic/
├── env.py
└── versions/
    └── (마이그레이션 파일들)
```

### 관련 Git 커밋
```
e64041e - migration: add password_hash column to users table
b58622c - fix: resolve GUID TypeDecorator infinite recursion error
2133e0c - fix(payments): 결제 히스토리 JSON 직렬화 수정
```

---

## 테스트 환경 스냅샷

### 서버 프로세스 정보
```bash
$ lsof -i :8001
COMMAND    PID   USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
python  201041 ubuntu    3u  IPv4 1090915      0t0  TCP *:8001 (LISTEN)
python  201051 ubuntu    3u  IPv4 1090915      0t0  TCP *:8001 (LISTEN)
```

### 데이터베이스 연결 설정
```ini
DATABASE_URL=postgresql+asyncpg://postgres:test_password@localhost:5432/veo_db
```

### Python/패키지 버전
- Python: 3.11
- FastAPI: 최신
- SQLAlchemy: 최신 (비동기 지원)
- asyncpg: 최신
- Alembic: 최신

---

## 결론

### 테스트 결과
VEO Server의 인증 기능 테스트는 **데이터베이스 스키마 불일치 이슈**로 인해 **전체적으로 실패**했습니다.

### 핵심 발견사항
1. ✅ 서버는 정상적으로 실행되고 있습니다
2. ✅ 코드 구조는 올바르게 작성되어 있습니다
3. ❌ 데이터베이스 마이그레이션이 적용되지 않았습니다
4. ❌ `users.password_hash` 컬럼이 데이터베이스에 존재하지 않습니다

### 다음 단계
1. **즉시**: Alembic 마이그레이션 적용 (`alembic upgrade head`)
2. **검증**: 회원가입 API 재테스트
3. **완료**: 전체 인증 플로우 테스트 (회원가입 → 로그인 → 프로필 조회 → 토큰 갱신 → 로그아웃)

### 예상 소요 시간
- 마이그레이션 적용: 1분
- 검증 테스트: 5분
- 전체 테스트 재실행: 10분
- **총 예상 시간**: 15-20분

---

**보고서 작성 완료**: 2025-12-24 19:15 (KST)
**작성자**: Claude Code Assistant (Agent 1)
**보고서 버전**: 1.0
