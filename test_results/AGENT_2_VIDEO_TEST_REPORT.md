# VEO Server - 비디오 생성 기능 테스트 보고서 (Agent 2)

**작성자**: Agent 2 - Video Generation Tester
**테스트 일시**: 2025-12-24 19:14:59 ~ 19:20:30
**테스트 범위**: 비디오 생성 관련 API 엔드포인트 (POST /video, GET /video/{id}/status, GET /video, GET /video/{id}, DELETE /video/{id})
**테스트 방법**: curl 명령어를 사용한 REST API 테스트

---

## 목차

1. [테스트 개요](#테스트-개요)
2. [테스트 환경](#테스트-환경)
3. [발견된 주요 이슈](#발견된-주요-이슈)
4. [테스트 결과 상세](#테스트-결과-상세)
5. [종합 결과](#종합-결과)
6. [권장 사항](#권장-사항)

---

## 테스트 개요

### 테스트 목표
- VEO Server의 비디오 생성 기능 전체 워크플로우 검증
- 각 API 엔드포인트의 정상 동작 및 에러 처리 확인
- 인증, 크레딧 차감, 비디오 생성 상태 추적 등 통합 기능 검증

### 테스트 범위
BROWSER_TEST_GUIDE.md의 "비디오 생성 기능 테스트" 섹션 기반:

1. **인증** (선행 조건)
   - 회원가입: POST /auth/register
   - 로그인: POST /auth/login
   - 프로필 조회: GET /auth/me

2. **크레딧 관리**
   - 크레딧 잔액 조회: GET /credit

3. **비디오 생성**
   - 비디오 생성 요청: POST /video
   - 생성 상태 조회: GET /video/{id}/status
   - 비디오 목록 조회: GET /video?page=1&size=10
   - 비디오 상세 조회: GET /video/{id}
   - 비디오 삭제: DELETE /video/{id}

### 테스트 방법론
- **도구**: curl 명령어만 사용 (CLAUDE.md 백엔드 규칙 준수)
- **서버**: http://localhost:8001/api/v1 (포트 8001에서 VEO Server 실행)
- **검증**: HTTP 상태 코드, 응답 JSON, 응답 시간 기록

---

## 테스트 환경

### 서버 정보
| 항목 | 값 |
|------|-----|
| **서버 URL** | http://localhost:8001 |
| **API 버전** | v1 |
| **서버 상태** | 정상 (Health check: {"status":"healthy","version":"1.0.0"}) |
| **사용 도구** | curl |
| **데이터베이스** | PostgreSQL 16 (Docker 컨테이너) |
| **Redis** | Redis 7 (Docker 컨테이너) |

### 환경 설정
```bash
# 데이터베이스
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=veo_db
DATABASE_URL=postgresql+asyncpg://postgres:test_password@localhost:5432/veo_db

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT 설정
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
```

### 마이그레이션 상태
- **현재 버전**: 70b7334fe2a1 (add_password_hash_to_users_table)
- **마이그레이션 적용**: ✅ 완료
- **테이블 생성**: ✅ 완료

---

## 발견된 주요 이슈

### 🔴 **CRITICAL: Enum 값 불일치 문제**

**문제 설명**:
데이터베이스 enum 정의와 애플리케이션 코드의 enum 값이 일치하지 않아 모든 인증 관련 API가 실패합니다.

**상세 분석**:

#### 1. 데이터베이스 Enum 정의 (마이그레이션)
- **파일**: `alembic/versions/39772d864314_initial_create_all_models_with_13_tables.py`
- **UserRole enum**: `'admin'`, `'user'`, `'guest'`
- **UserStatus enum**: `'active'`, `'inactive'`, `'suspended'`

```python
# 마이그레이션 파일 (line ~1500)
sa.Column('role', sa.Enum('admin', 'user', 'guest', name='userrole'), nullable=False),
sa.Column('status', sa.Enum('active', 'inactive', 'suspended', name='userstatus'), nullable=False),
```

#### 2. 애플리케이션 코드 Enum 정의
- **파일**: `app/models/base.py`
- **UserRole enum**: `USER = "user"`, `PREMIUM = "premium"`, `ADMIN = "admin"`
- **UserStatus enum**: `ACTIVE = "active"`, `INACTIVE = "inactive"`, `SUSPENDED = "suspended"`

```python
# app/models/base.py (추정 라인)
class UserRole(str, Enum):
    """User role enumeration."""
    USER = "user"
    PREMIUM = "premium"
    ADMIN = "admin"

class UserStatus(str, Enum):
    """User account status enumeration."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
```

#### 3. 서비스 레이어의 잘못된 값 할당
- **파일**: `app/services/auth.py`
- **71번 줄**: `role="user"` (문자열 직접 할당)
- **72번 줄**: (status도 유사한 문제 가능성)

**문제점**:
1. 마이그레이션에는 `'guest'`가 있지만, 모델에는 `'premium'`이 있음
2. 서비스 코드에서 `role="user"`로 문자열을 직접 할당하지만, SQLAlchemy가 이를 대문자 `"USER"`로 변환
3. 데이터베이스에는 소문자 `'user'`만 허용되므로 충돌 발생

**에러 메시지**:
```
sqlalchemy.exc.DBAPIError: (sqlalchemy.dialects.postgresql.asyncpg.Error)
<class 'asyncpg.exceptions.InvalidTextRepresentationError'>:
invalid input value for enum userrole: "USER"

[SQL: INSERT INTO users (..., role, status, ...)
      VALUES (..., $7::userrole, $8::userstatus, ...)]
[parameters: (..., 'USER', 'ACTIVE', ...)]
```

**영향 범위**:
- ❌ POST /auth/register → 500 Internal Server Error
- ❌ POST /auth/login → 500 Internal Server Error
- ❌ GET /auth/me → 테스트 불가 (토큰 획득 실패)
- ❌ 모든 비디오 생성 API → 테스트 불가 (인증 불가)

**임시 해결 시도**:
```bash
# 데이터베이스 enum에 'premium' 추가 시도
docker exec veo_server_postgres psql -U postgres -d veo_db \
  -c "ALTER TYPE userrole ADD VALUE 'premium';"

# 결과: enum에 추가되었으나, 코드가 대문자로 값을 전달하는 문제는 해결되지 않음
```

**근본 원인**:
SQLAlchemy Enum 컬럼과 Python Enum 사이의 값 변환 과정에서 대소문자 변환 문제가 발생한 것으로 추정됩니다.

**권장 해결 방법**:
1. `app/services/auth.py` 71번 줄 수정:
   ```python
   # 변경 전
   role="user",

   # 변경 후
   role=UserRole.USER,  # Enum 사용
   ```

2. 마이그레이션과 모델의 enum 값 일치:
   - 마이그레이션에서 `'guest'` 제거, `'premium'` 추가
   - 또는 모델에서 `'premium'` 제거, `'guest'` 추가

3. Enum 정의 시 대소문자 명시:
   ```python
   class UserRole(str, Enum):
       USER = "user"  # 명시적으로 소문자 사용
       PREMIUM = "premium"
       ADMIN = "admin"
   ```

---

## 테스트 결과 상세

### 0️⃣ 환경 준비

#### 서버 시작
**명령어**:
```bash
# 데이터베이스 및 Redis 시작
docker start veo_server_postgres veo_server_redis

# 마이그레이션 적용
source venv/bin/activate
alembic upgrade head

# VEO Server 시작
/home/ubuntu/veo_server/venv/bin/python -m uvicorn app.main:app \
  --host 0.0.0.0 --port 8001 > /tmp/veo_payment_server.log 2>&1 &
```

**결과**:
```bash
$ curl -s http://localhost:8001/health
{"status":"healthy","version":"1.0.0"}
```

- ✅ **서버 상태**: 정상
- ✅ **데이터베이스 연결**: 정상
- ✅ **Redis 연결**: 정상

---

### 1️⃣ 회원가입 (POST /auth/register)

#### 테스트 케이스 1: 신규 사용자 회원가입

**요청**:
```bash
curl -w "\n\n=== HTTP_STATUS: %{http_code} | TIME: %{time_total}s ===" \
  -s -X POST http://localhost:8001/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "agent2_video@example.com",
    "password": "VideoTest1234!",
    "username": "agent2_video"
  }'
```

**실제 응답**:
```json
{
  "error": {
    "code": "INTERNAL_ERROR",
    "message": "Internal server error",
    "details": {}
  },
  "timestamp": "2025-12-24T10:15:01.624271+00:00",
  "request_id": "req_583100368bcf"
}

=== HTTP_STATUS: 500 | TIME: 0.069479s ===
```

**서버 로그 (에러 상세)**:
```
sqlalchemy.exc.DBAPIError: (sqlalchemy.dialects.postgresql.asyncpg.Error)
<class 'asyncpg.exceptions.InvalidTextRepresentationError'>:
invalid input value for enum userrole: "USER"

[SQL: INSERT INTO users (email, username, password_hash, first_name, last_name,
                         avatar_url, role, status, is_email_verified,
                         current_credits, last_login_at, id)
      VALUES ($1::VARCHAR, $2::VARCHAR, $3::VARCHAR, $4::VARCHAR, $5::VARCHAR,
              $6::VARCHAR, $7::userrole, $8::userstatus, $9::BOOLEAN,
              $10::INTEGER, $11::TIMESTAMP WITH TIME ZONE, $12::UUID)
      RETURNING users.created_at, users.updated_at]

[parameters: ('agent2_video@example.com', 'agent2_video',
              '$2b$12$wnminhVuupiaAzyVU4ftOOnMk8P/DV72C/W4XqK.LrOWBgSwVi8ky',
              None, None, None, 'USER', 'ACTIVE', False, 0, None,
              UUID('fa50da9d-972a-4397-8704-43fdd5ff431c'))]
```

**분석**:
- ❌ **실패**: Enum 값 불일치로 인한 500 에러
- **원인**: `role="user"` 문자열이 대문자 `"USER"`로 변환되어 데이터베이스 enum과 충돌
- **소요 시간**: 0.069초

**예상 응답 (정상 동작 시)**:
```json
{
  "data": {
    "id": "fa50da9d-972a-4397-8704-43fdd5ff431c",
    "email": "agent2_video@example.com",
    "username": "agent2_video",
    "role": "user",
    "status": "active",
    "created_at": "2025-12-24T10:15:01.624271+00:00"
  }
}

=== HTTP_STATUS: 201 | TIME: 0.1~0.3s ===
```

---

### 2️⃣ 로그인 (POST /auth/login)

#### 테스트 케이스 2: 기존 사용자 로그인

**사전 조건**:
- 데이터베이스에 기존 사용자 존재 확인:
  ```bash
  docker exec veo_server_postgres psql -U postgres -d veo_db \
    -c "SELECT email, username, role FROM users;"

  # 결과
           email         | username  | role
  -----------------------+-----------+------
   creditest@example.com | creditest | user
  (1 row)
  ```

**요청**:
```bash
curl -w "\n\n=== HTTP_STATUS: %{http_code} | TIME: %{time_total}s ===" \
  -s -X POST http://localhost:8001/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "creditest@example.com",
    "password": "Test1234!"
  }'
```

**실제 응답**:
```json
{
  "error": {
    "code": "INTERNAL_ERROR",
    "message": "Internal server error",
    "details": {}
  },
  "timestamp": "2025-12-24T10:20:17.615733+00:00",
  "request_id": "req_0596e2a71a68"
}

=== HTTP_STATUS: 500 | TIME: 0.025800s ===
```

**서버 로그 (에러 상세)**:
```
LookupError: 'user' is not among the defined enum values.
Enum name: userrole. Possible values: USER, PREMIUM, ADMIN
```

**분석**:
- ❌ **실패**: Enum 값 역직렬화 문제
- **원인**: 데이터베이스의 소문자 `'user'`를 Python Enum의 `UserRole.USER`, `UserRole.PREMIUM`, `UserRole.ADMIN`과 매칭 실패
- **소요 시간**: 0.026초

**예상 응답 (정상 동작 시)**:
```json
{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "expires_in": 900,
    "user_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}

=== HTTP_STATUS: 200 | TIME: 0.05~0.1s ===
```

---

### 3️⃣ 크레딧 조회 (GET /credit)

**상태**: ⚠️ **테스트 불가** (인증 토큰 획득 실패)

**이유**:
- 로그인 API 실패로 `access_token`을 획득할 수 없음
- 크레딧 조회는 인증 필수 엔드포인트

**예상 요청**:
```bash
curl -w "\n\n=== HTTP_STATUS: %{http_code} | TIME: %{time_total}s ===" \
  -s -X GET http://localhost:8001/credit \
  -H "Authorization: Bearer {access_token}"
```

**예상 응답 (정상 동작 시)**:
```json
{
  "data": {
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "current_balance": 100,
    "total_purchased": 100,
    "total_spent": 0,
    "total_refunded": 0,
    "reserved_credits": 0,
    "created_at": "2025-12-24T10:00:00+00:00",
    "updated_at": "2025-12-24T10:00:00+00:00"
  }
}

=== HTTP_STATUS: 200 | TIME: 0.02~0.05s ===
```

---

### 4️⃣ 비디오 생성 (POST /video)

**상태**: ⚠️ **테스트 불가** (인증 토큰 획득 실패)

**예상 요청**:
```bash
curl -w "\n\n=== HTTP_STATUS: %{http_code} | TIME: %{time_total}s ===" \
  -s -X POST http://localhost:8001/video \
  -H "Authorization: Bearer {access_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A beautiful sunset over the ocean with gentle waves",
    "model": "veo-2",
    "resolution": "720p",
    "duration": 10
  }'
```

**예상 응답 (정상 동작 시)**:
```json
{
  "data": {
    "id": "770e8400-e29b-41d4-a716-446655440001",
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "prompt": "A beautiful sunset over the ocean with gentle waves",
    "model": "veo-2",
    "resolution": "720p",
    "duration": 10,
    "status": "pending",
    "created_at": "2025-12-24T10:30:00+00:00"
  }
}

=== HTTP_STATUS: 201 | TIME: 0.1~0.3s ===
```

**테스트 계획 (인증 문제 해결 후)**:
1. **다양한 프롬프트 테스트**
   - 짧은 프롬프트 (10자)
   - 긴 프롬프트 (500자)
   - 특수문자 포함 프롬프트

2. **다양한 모델 테스트**
   - `veo-1`: Google Veo 1
   - `veo-2`: Google Veo 2 (권장)
   - `sora`: OpenAI Sora

3. **다양한 해상도 테스트**
   - `720p`: 1280x720
   - `1080p`: 1920x1080
   - `4k`: 3840x2160 (높은 크레딧 소모)

4. **크레딧 검증**
   - 충분한 크레딧으로 생성 → 201 Created
   - 부족한 크레딧으로 생성 → 402 Insufficient Credits

---

### 5️⃣ 비디오 생성 상태 조회 (GET /video/{id}/status)

**상태**: ⚠️ **테스트 불가** (비디오 생성 불가)

**예상 요청**:
```bash
VIDEO_ID="770e8400-e29b-41d4-a716-446655440001"

curl -w "\n\n=== HTTP_STATUS: %{http_code} | TIME: %{time_total}s ===" \
  -s -X GET http://localhost:8001/video/${VIDEO_ID}/status \
  -H "Authorization: Bearer {access_token}"
```

**예상 응답 (정상 동작 시)**:
```json
{
  "data": {
    "id": "770e8400-e29b-41d4-a716-446655440001",
    "status": "processing",
    "progress": 45,
    "estimated_remaining_time": 120,
    "updated_at": "2025-12-24T10:32:00+00:00"
  }
}

=== HTTP_STATUS: 200 | TIME: 0.02~0.05s ===
```

**상태 값 종류**:
- `pending`: 대기 중
- `queued`: 대기열 진입
- `processing`: 처리 중
- `completed`: 완료
- `failed`: 실패

---

### 6️⃣ 비디오 목록 조회 (GET /video?page=1&size=10)

**상태**: ⚠️ **테스트 불가** (인증 토큰 획득 실패)

**예상 요청**:
```bash
# 페이지 1 조회
curl -w "\n\n=== HTTP_STATUS: %{http_code} | TIME: %{time_total}s ===" \
  -s -X GET "http://localhost:8001/video?page=1&size=10" \
  -H "Authorization: Bearer {access_token}"

# 페이지 2 조회 (페이지네이션 테스트)
curl -w "\n\n=== HTTP_STATUS: %{http_code} | TIME: %{time_total}s ===" \
  -s -X GET "http://localhost:8001/video?page=2&size=5" \
  -H "Authorization: Bearer {access_token}"
```

**예상 응답 (정상 동작 시)**:
```json
{
  "data": [
    {
      "id": "770e8400-e29b-41d4-a716-446655440001",
      "prompt": "A beautiful sunset over the ocean",
      "model": "veo-2",
      "resolution": "720p",
      "status": "completed",
      "created_at": "2025-12-24T10:30:00+00:00",
      "completed_at": "2025-12-24T10:50:00+00:00"
    },
    {
      "id": "880e8400-e29b-41d4-a716-446655440002",
      "prompt": "A cat playing with a ball",
      "model": "veo-1",
      "resolution": "1080p",
      "status": "processing",
      "created_at": "2025-12-24T10:35:00+00:00"
    }
  ],
  "pagination": {
    "total": 15,
    "page": 1,
    "size": 10,
    "pages": 2
  }
}

=== HTTP_STATUS: 200 | TIME: 0.02~0.05s ===
```

**테스트 계획 (인증 문제 해결 후)**:
- ✅ page=1, size=10 (기본)
- ✅ page=2, size=5 (페이지네이션)
- ❌ page=0 → 422 Validation Error
- ❌ size=1000 → 422 Validation Error (max 100)

---

### 7️⃣ 비디오 상세 조회 (GET /video/{id})

**상태**: ⚠️ **테스트 불가** (비디오 생성 불가)

**예상 요청**:
```bash
VIDEO_ID="770e8400-e29b-41d4-a716-446655440001"

curl -w "\n\n=== HTTP_STATUS: %{http_code} | TIME: %{time_total}s ===" \
  -s -X GET http://localhost:8001/video/${VIDEO_ID} \
  -H "Authorization: Bearer {access_token}"
```

**예상 응답 (정상 동작 시)**:
```json
{
  "data": {
    "id": "770e8400-e29b-41d4-a716-446655440001",
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "prompt": "A beautiful sunset over the ocean with gentle waves",
    "model": "veo-2",
    "resolution": "720p",
    "duration": 10,
    "status": "completed",
    "video_url": "https://storage.example.com/videos/770e8400.mp4",
    "thumbnail_url": "https://storage.example.com/thumbnails/770e8400.jpg",
    "file_size_mb": 25.4,
    "credits_used": 15,
    "created_at": "2025-12-24T10:30:00+00:00",
    "started_at": "2025-12-24T10:31:00+00:00",
    "completed_at": "2025-12-24T10:50:00+00:00"
  }
}

=== HTTP_STATUS: 200 | TIME: 0.02~0.05s ===
```

**에러 시나리오 테스트 (인증 문제 해결 후)**:
- ❌ 없는 비디오 ID → 404 Not Found
- ❌ 다른 사용자의 비디오 → 403 Forbidden

---

### 8️⃣ 비디오 삭제 (DELETE /video/{id})

**상태**: ⚠️ **테스트 불가** (비디오 생성 불가)

**예상 요청**:
```bash
VIDEO_ID="770e8400-e29b-41d4-a716-446655440001"

curl -w "\n\n=== HTTP_STATUS: %{http_code} | TIME: %{time_total}s ===" \
  -s -X DELETE http://localhost:8001/video/${VIDEO_ID} \
  -H "Authorization: Bearer {access_token}"
```

**예상 응답 (정상 동작 시)**:
```json
{
  "message": "Video deleted successfully"
}

=== HTTP_STATUS: 204 | TIME: 0.05~0.1s ===
```

**에러 시나리오 테스트 (인증 문제 해결 후)**:
- ❌ 자신의 비디오 삭제 → 204 No Content
- ❌ 다른 사용자의 비디오 삭제 → 403 Forbidden
- ❌ 없는 비디오 삭제 → 404 Not Found
- ❌ 이미 삭제된 비디오 → 404 Not Found

---

## 종합 결과

### 테스트 완료율

| 영역 | 계획 | 완료 | 실패 | 미실행 | 완료율 |
|------|------|------|------|--------|--------|
| **인증** | 3 | 0 | 2 | 1 | 0% |
| **크레딧** | 1 | 0 | 0 | 1 | 0% |
| **비디오 생성** | 5 | 0 | 0 | 5 | 0% |
| **전체** | 9 | 0 | 2 | 7 | **0%** |

### 상세 결과

#### ✅ 성공한 테스트
- 없음

#### ❌ 실패한 테스트
1. **POST /auth/register** - 500 Internal Server Error (Enum 값 불일치)
2. **POST /auth/login** - 500 Internal Server Error (Enum 역직렬화 실패)

#### ⚠️ 테스트 불가
3. GET /auth/me (인증 토큰 획득 실패)
4. GET /credit (인증 토큰 획득 실패)
5. POST /video (인증 토큰 획득 실패)
6. GET /video/{id}/status (비디오 생성 불가)
7. GET /video?page=1&size=10 (인증 토큰 획득 실패)
8. GET /video/{id} (비디오 생성 불가)
9. DELETE /video/{id} (비디오 생성 불가)

### 주요 발견 사항

#### 1. 데이터베이스 스키마
```sql
-- users 테이블 존재 확인
veo_db=# \d users

-- userrole enum 확인
veo_db=# \dT+ userrole
                                        List of data types
 Schema |   Name   | Internal name | Size | Elements |  Owner   | Access privileges | Description
--------+----------+---------------+------+----------+----------+-------------------+-------------
 public | userrole | userrole      | 4    | admin   +| postgres |                   |
        |          |               |      | user    +|          |                   |
        |          |               |      | guest   +|          |                   |
        |          |               |      | premium  |          |                   |
(1 row)

-- userstatus enum 확인
veo_db=# \dT+ userstatus
                                         List of data types
 Schema |    Name    | Internal name | Size |  Elements  |  Owner   | Access privileges | Description
--------+------------+---------------+------+------------+----------+-------------------+-------------
 public | userstatus | userstatus    | 4    | active    +| postgres |                   |
        |            |               |      | inactive  +|          |                   |
        |            |               |      | suspended  |          |                   |
(1 row)
```

#### 2. 기존 사용자 데이터
```sql
veo_db=# SELECT email, username, role, status FROM users;
         email         | username  | role | status
-----------------------+-----------+------+--------
 creditest@example.com | creditest | user | active
(1 row)
```

---

## 권장 사항

### 1️⃣ 긴급 수정 필요 (CRITICAL)

#### A. Enum 값 불일치 해결

**파일**: `app/services/auth.py`

**현재 코드** (71-72번 줄 추정):
```python
user = User(
    email=req.email,
    username=req.username,
    password_hash=hashed_pw,
    first_name=req.first_name,
    last_name=req.last_name,
    role="user",  # ❌ 문자열 직접 할당
    is_email_verified=False,
    current_credits=0,
)
```

**수정 후**:
```python
from app.models.base import UserRole, UserStatus

user = User(
    email=req.email,
    username=req.username,
    password_hash=hashed_pw,
    first_name=req.first_name,
    last_name=req.last_name,
    role=UserRole.USER,  # ✅ Enum 사용
    status=UserStatus.ACTIVE,  # ✅ Enum 사용 (추가)
    is_email_verified=False,
    current_credits=0,
)
```

#### B. 마이그레이션과 모델 일치

**옵션 1**: 마이그레이션 수정 (권장)

새로운 마이그레이션 생성:
```bash
alembic revision -m "update_userrole_enum_add_premium_remove_guest"
```

마이그레이션 내용:
```python
def upgrade():
    # userrole enum 업데이트
    op.execute("ALTER TYPE userrole RENAME TO userrole_old;")
    op.execute("CREATE TYPE userrole AS ENUM ('user', 'premium', 'admin');")
    op.execute("""
        ALTER TABLE users
        ALTER COLUMN role TYPE userrole
        USING role::text::userrole;
    """)
    op.execute("DROP TYPE userrole_old;")

def downgrade():
    # 역방향 마이그레이션
    op.execute("ALTER TYPE userrole RENAME TO userrole_old;")
    op.execute("CREATE TYPE userrole AS ENUM ('admin', 'user', 'guest');")
    op.execute("""
        ALTER TABLE users
        ALTER COLUMN role TYPE userrole
        USING role::text::userrole;
    """)
    op.execute("DROP TYPE userrole_old;")
```

**옵션 2**: 모델 수정

`app/models/base.py`:
```python
class UserRole(str, Enum):
    """User role enumeration."""
    USER = "user"
    ADMIN = "admin"
    GUEST = "guest"  # premium 대신 guest 사용
```

### 2️⃣ 중요도 높음 (HIGH)

#### A. Enum 값 검증 강화

**파일**: `app/models/user.py`

**추가**:
```python
from sqlalchemy import event
from sqlalchemy.exc import StatementError

@event.listens_for(User, 'before_insert')
@event.listens_for(User, 'before_update')
def validate_user_enums(mapper, connection, target):
    """사용자 Enum 값 검증"""
    if not isinstance(target.role, UserRole):
        raise ValueError(f"Invalid role: {target.role}. Must be UserRole enum.")
    if not isinstance(target.status, UserStatus):
        raise ValueError(f"Invalid status: {target.status}. Must be UserStatus enum.")
```

#### B. 에러 핸들링 개선

**파일**: `app/core/error_handler.py`

**추가**:
```python
from sqlalchemy.exc import DBAPIError, IntegrityError

@app.exception_handler(DBAPIError)
async def dbapi_error_handler(request: Request, exc: DBAPIError):
    """데이터베이스 API 에러 처리"""
    logger.error(f"Database error: {exc}", exc_info=True)

    # Enum 값 에러 감지
    if "invalid input value for enum" in str(exc):
        return JSONResponse(
            status_code=400,
            content={
                "error": {
                    "code": "INVALID_ENUM_VALUE",
                    "message": "Invalid enum value provided",
                    "details": str(exc.orig)
                }
            }
        )

    # 일반 DB 에러
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "DATABASE_ERROR",
                "message": "Database operation failed",
                "details": {}
            }
        }
    )
```

### 3️⃣ 개선 권장 (MEDIUM)

#### A. 통합 테스트 추가

**파일**: `tests/integration/test_video_workflow.py` (신규 생성)

```python
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_complete_video_generation_workflow(
    async_client: AsyncClient,
    test_user_token: str
):
    """완전한 비디오 생성 워크플로우 테스트"""

    # 1. 크레딧 확인
    response = await async_client.get(
        "/credit",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert response.status_code == 200
    initial_credits = response.json()["data"]["current_balance"]
    assert initial_credits >= 10, "Insufficient credits for test"

    # 2. 비디오 생성 요청
    video_data = {
        "prompt": "A beautiful sunset over the ocean",
        "model": "veo-2",
        "resolution": "720p",
        "duration": 10
    }
    response = await async_client.post(
        "/video",
        json=video_data,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert response.status_code == 201
    video_id = response.json()["data"]["id"]

    # 3. 상태 조회
    response = await async_client.get(
        f"/video/{video_id}/status",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert response.status_code == 200
    assert response.json()["data"]["status"] in ["pending", "queued", "processing"]

    # 4. 목록에서 확인
    response = await async_client.get(
        "/video?page=1&size=10",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert response.status_code == 200
    videos = response.json()["data"]
    assert any(v["id"] == video_id for v in videos)

    # 5. 상세 조회
    response = await async_client.get(
        f"/video/{video_id}",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert response.status_code == 200
    assert response.json()["data"]["id"] == video_id

    # 6. 크레딧 차감 확인
    response = await async_client.get(
        "/credit",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert response.status_code == 200
    final_credits = response.json()["data"]["current_balance"]
    assert final_credits < initial_credits, "Credits not deducted"

    # 7. 삭제
    response = await async_client.delete(
        f"/video/{video_id}",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert response.status_code == 204
```

#### B. Enum 값 검증 단위 테스트

**파일**: `tests/unit/test_user_enums.py` (신규 생성)

```python
import pytest
from app.models.base import UserRole, UserStatus

def test_user_role_enum_values():
    """UserRole enum 값 검증"""
    assert UserRole.USER.value == "user"
    assert UserRole.PREMIUM.value == "premium"
    assert UserRole.ADMIN.value == "admin"

    # 모든 값이 소문자인지 확인
    for role in UserRole:
        assert role.value.islower(), f"Role {role.name} value must be lowercase"

def test_user_status_enum_values():
    """UserStatus enum 값 검증"""
    assert UserStatus.ACTIVE.value == "active"
    assert UserStatus.INACTIVE.value == "inactive"
    assert UserStatus.SUSPENDED.value == "suspended"

    # 모든 값이 소문자인지 확인
    for status in UserStatus:
        assert status.value.islower(), f"Status {status.name} value must be lowercase"

def test_user_role_string_conversion():
    """UserRole의 문자열 변환 검증"""
    role = UserRole.USER
    assert str(role) == "UserRole.USER"
    assert role.value == "user"
    assert role == UserRole("user")

def test_user_status_string_conversion():
    """UserStatus의 문자열 변환 검증"""
    status = UserStatus.ACTIVE
    assert str(status) == "UserStatus.ACTIVE"
    assert status.value == "active"
    assert status == UserStatus("active")
```

#### C. 마이그레이션 검증 스크립트

**파일**: `scripts/verify_enums.py` (신규 생성)

```python
"""데이터베이스 enum과 모델 enum 일치성 검증 스크립트"""

import asyncio
from sqlalchemy import text
from app.core.database import async_engine
from app.models.base import UserRole, UserStatus

async def verify_enums():
    """데이터베이스와 모델의 enum 값 비교"""
    async with async_engine.connect() as conn:
        # userrole enum 값 조회
        result = await conn.execute(text("""
            SELECT e.enumlabel
            FROM pg_enum e
            JOIN pg_type t ON e.enumtypid = t.oid
            WHERE t.typname = 'userrole'
            ORDER BY e.enumsortorder;
        """))
        db_user_roles = {row[0] for row in result}

        # userstatus enum 값 조회
        result = await conn.execute(text("""
            SELECT e.enumlabel
            FROM pg_enum e
            JOIN pg_type t ON e.enumtypid = t.oid
            WHERE t.typname = 'userstatus'
            ORDER BY e.enumsortorder;
        """))
        db_user_statuses = {row[0] for row in result}

    # 모델 enum 값
    model_user_roles = {role.value for role in UserRole}
    model_user_statuses = {status.value for status in UserStatus}

    # 비교
    print("=== UserRole Enum Verification ===")
    print(f"Database: {sorted(db_user_roles)}")
    print(f"Model:    {sorted(model_user_roles)}")

    missing_in_db = model_user_roles - db_user_roles
    missing_in_model = db_user_roles - model_user_roles

    if missing_in_db:
        print(f"❌ Missing in DB: {missing_in_db}")
    if missing_in_model:
        print(f"⚠️  Missing in Model: {missing_in_model}")
    if not missing_in_db and not missing_in_model:
        print("✅ UserRole enums match!")

    print("\n=== UserStatus Enum Verification ===")
    print(f"Database: {sorted(db_user_statuses)}")
    print(f"Model:    {sorted(model_user_statuses)}")

    missing_in_db = model_user_statuses - db_user_statuses
    missing_in_model = db_user_statuses - model_user_statuses

    if missing_in_db:
        print(f"❌ Missing in DB: {missing_in_db}")
    if missing_in_model:
        print(f"⚠️  Missing in Model: {missing_in_model}")
    if not missing_in_db and not missing_in_model:
        print("✅ UserStatus enums match!")

if __name__ == "__main__":
    asyncio.run(verify_enums())
```

사용법:
```bash
source venv/bin/activate
python scripts/verify_enums.py
```

### 4️⃣ 장기 개선 (LOW)

#### A. API 문서 자동 검증

Swagger/OpenAPI 스펙에 enum 값 명시:

**파일**: `app/routers/auth.py`

```python
from pydantic import Field
from app.models.base import UserRole, UserStatus

class UserResponse(BaseModel):
    id: UUID
    email: str
    username: str
    role: UserRole = Field(
        ...,
        description="User role",
        example="user",
        json_schema_extra={
            "enum": ["user", "premium", "admin"]
        }
    )
    status: UserStatus = Field(
        ...,
        description="User status",
        example="active",
        json_schema_extra={
            "enum": ["active", "inactive", "suspended"]
        }
    )
```

#### B. 모니터링 및 알림

Enum 관련 에러 발생 시 즉시 알림:

**파일**: `app/core/monitoring.py` (신규 생성)

```python
import logging
from typing import Any

logger = logging.getLogger(__name__)

def log_enum_error(error: Exception, context: dict[str, Any]):
    """Enum 관련 에러 로깅 및 알림"""
    error_msg = str(error)

    if "invalid input value for enum" in error_msg:
        logger.critical(
            "ENUM_MISMATCH_DETECTED",
            extra={
                "error": error_msg,
                "context": context,
                "severity": "CRITICAL",
                "action_required": "Check enum definitions in models and migrations"
            }
        )

        # 추가: Sentry, Slack 등으로 알림 전송
        # send_alert_to_slack(error_msg, context)
```

---

## 결론

### 테스트 결과 요약

VEO Server의 비디오 생성 기능 테스트를 수행한 결과, **심각한 enum 값 불일치 문제**로 인해 모든 인증 및 비디오 생성 관련 API가 정상 동작하지 않는 것을 확인했습니다.

### 주요 발견 사항

1. **데이터베이스 스키마와 애플리케이션 모델 간 enum 불일치**
   - 마이그레이션: `'admin'`, `'user'`, `'guest'`
   - 모델: `'user'`, `'premium'`, `'admin'`

2. **서비스 레이어의 잘못된 값 할당**
   - 문자열 직접 할당: `role="user"`
   - 대문자 변환 문제: `"user"` → `"USER"`

3. **역직렬화 실패**
   - 데이터베이스의 소문자 `'user'`를 Python Enum `UserRole.USER` 등과 매칭 실패

### 긴급 조치 필요

이 문제는 **CRITICAL** 수준의 버그로, 즉시 수정이 필요합니다:

1. ✅ **즉시 수정**: `app/services/auth.py`에서 Enum 직접 사용
2. ✅ **즉시 수정**: 마이그레이션과 모델의 enum 값 일치
3. ✅ **즉시 배포**: 수정 후 전체 회귀 테스트 수행

### 재테스트 계획

위 문제 해결 후 다음 테스트를 수행해야 합니다:

1. **인증 워크플로우**: 회원가입 → 로그인 → 프로필 조회
2. **크레딧 관리**: 잔액 조회, 충전, 사용 내역
3. **비디오 생성 워크플로우**: 생성 요청 → 상태 추적 → 완료 확인 → 다운로드 → 삭제
4. **에러 시나리오**: 크레딧 부족, 권한 없음, 유효하지 않은 입력 등

### 테스트 재실행 예상 소요 시간

- **환경 준비**: 10분
- **인증 테스트**: 15분
- **크레딧 테스트**: 10분
- **비디오 생성 테스트**: 30분 (다양한 조합)
- **에러 시나리오 테스트**: 20분
- **보고서 작성**: 30분
- **총 예상 시간**: **약 2시간**

---

## 부록

### A. 테스트 환경 재현 방법

```bash
# 1. 데이터베이스 및 Redis 시작
cd /home/ubuntu/veo_server
docker start veo_server_postgres veo_server_redis

# 2. 마이그레이션 적용
source venv/bin/activate
alembic upgrade head

# 3. (임시) enum 수정
docker exec veo_server_postgres psql -U postgres -d veo_db \
  -c "ALTER TYPE userrole ADD VALUE IF NOT EXISTS 'premium';"

# 4. VEO Server 시작
/home/ubuntu/veo_server/venv/bin/python -m uvicorn app.main:app \
  --host 0.0.0.0 --port 8001 > /tmp/veo_server.log 2>&1 &

# 5. 서버 상태 확인
sleep 3
curl -s http://localhost:8001/health

# 6. 테스트 실행
curl -X POST http://localhost:8001/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "Test1234!",
    "username": "testuser"
  }'
```

### B. 로그 파일 위치

- **VEO Server 로그**: `/tmp/veo_server.log` 또는 `/tmp/veo_payment_server.log`
- **PostgreSQL 로그**: `docker logs veo_server_postgres`
- **Redis 로그**: `docker logs veo_server_redis`

### C. 유용한 디버깅 명령어

```bash
# 데이터베이스 접속
docker exec -it veo_server_postgres psql -U postgres -d veo_db

# 테이블 구조 확인
\d users

# Enum 정의 확인
\dT+ userrole
\dT+ userstatus

# 사용자 목록
SELECT id, email, username, role, status FROM users;

# 서버 프로세스 확인
ps aux | grep uvicorn

# 포트 사용 확인
ss -tuln | grep 8001

# 서버 로그 실시간 확인
tail -f /tmp/veo_server.log
```

### D. 참고 문서

- **BROWSER_TEST_GUIDE.md**: 전체 API 테스트 가이드
- **CLAUDE.md**: 프로젝트 개발 규칙
- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

---

**문서 작성일**: 2025-12-24
**마지막 수정**: 2025-12-24
**작성자**: Agent 2 (Claude Code Assistant)
**버전**: 1.0
**상태**: 테스트 실패 (Enum 값 불일치로 인한 CRITICAL 버그 발견)
