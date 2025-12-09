# API Contract Corrections and Enhancements

**작성자**: api-contract-designer (Claude Sonnet 4.5)
**작성일**: 2025-12-07
**프로젝트**: Veo Server (Google Veo, OpenAI Sora 비디오 생성 API 연동)
**버전**: 1.0

---

## Executive Summary

본 문서는 최종 설계 검증 보고서(`final_design_validation_report.md`)에서 식별된 **필수 수정 사항 3개**와 **권장 개선 사항 2개**를 해결하기 위한 API 계약 수정 사항을 제시합니다.

### 핵심 수정 사항

1. **토큰 만료 시간 통일**: Access Token 1시간 → **15분**
2. **API 경로 통일**: `/api/v1/` → **/v1/**
3. **세션 관리 상세 설계**: JWT 블랙리스트, Refresh Token Rotation, 동시 세션 정책

### 변경 영향도

| 변경 항목 | 영향 범위 | 수정 난이도 | 우선순위 |
|---------|---------|-----------|---------|
| 토큰 만료 시간 | 모든 인증 API | 낮음 | 🔴 Critical |
| API 경로 | 17개 모든 엔드포인트 | 낮음 | 🟡 High |
| 세션 관리 | 인증 API (4개) + 새 엔드포인트 | 중간 | 🔴 Critical |

### 구현 권장 사항

- **즉시 수정**: 토큰 만료 시간, API 경로 (코드 수정 전 필수)
- **Phase 3 시작 전**: 세션 관리 상세 구현
- **보안 검증**: 토큰 정책 변경 후 보안 팀 검토

---

## 1. 토큰 만료 시간 통일

### 1.1 문제 분석

**현재 불일치 상황:**

| 문서 | Access Token | Refresh Token | 근거 |
|------|-------------|---------------|------|
| `security-guardian_security_design.md` | **15분** | 7일 | OWASP 권장사항, 도용 시 피해 최소화 |
| `zen-architect_architecture_design.md` | **15분** | 7일 | 보안 우선 원칙 |
| `api-contract-designer_api_spec.md` | **1시간** | 7일 | **❌ 불일치** |

**식별된 위치:**
- `api_spec.md` Line 57-58: `"expires_in": 3600  // 1시간`
- `api_spec.md` Line 265: `"expires_in": 3600`
- `api_spec.md` Line 325: `"expires_in": 3600`

### 1.2 보안 관점 분석

#### Access Token vs Refresh Token 역할

```
┌────────────────────────────────────────────────────────────┐
│                   JWT 토큰 아키텍처                          │
├────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────┐         ┌──────────────────┐         │
│  │ Access Token    │         │ Refresh Token    │         │
│  │─────────────────│         │──────────────────│         │
│  │ 목적: API 접근  │         │ 목적: AT 재발급  │         │
│  │ 만료: 짧음      │────────▶│ 만료: 김         │         │
│  │ 저장: 메모리    │         │ 저장: HttpOnly   │         │
│  │ 탈취 위험: 높음│         │ 탈취 위험: 낮음  │         │
│  └─────────────────┘         └──────────────────┘         │
│                                                             │
│  원칙: AT는 짧게, RT는 길게 → 보안과 편의성 균형         │
└────────────────────────────────────────────────────────────┘
```

#### 보안 표준 권장사항

**OWASP JWT Cheat Sheet:**
- Access Token: **5분~15분** 권장
- Refresh Token: **7일~30일** 권장
- 짧은 AT = 도용 시 피해 최소화
- 긴 RT = 사용자 로그인 유지

**업계 사례:**

| 서비스 | Access Token | Refresh Token |
|--------|-------------|---------------|
| Google OAuth | 1시간 | 무제한 |
| GitHub | 8시간 | 무제한 |
| Auth0 | 10분 (기본) | 30일 |
| AWS Cognito | 1시간 | 30일 |
| **권장 (보안 우선)** | **15분** | **7일** |

#### 선택 이유: 15분

| 시나리오 | 15분 | 1시간 | 승자 |
|---------|------|-------|------|
| 토큰 탈취 시 피해 기간 | 최대 15분 | 최대 1시간 | ✅ 15분 |
| 사용자 재인증 빈도 | 15분마다 | 1시간마다 | ❌ 1시간 |
| 자동 갱신 (Refresh) | 가능 | 가능 | 동등 |
| 네트워크 오버헤드 | 높음 (4배) | 낮음 | ❌ 1시간 |
| 보안 표준 준수 | OWASP 권장 | 허용 범위 | ✅ 15분 |
| 본 프로젝트 컨텍스트 | 민감한 결제 정보 | - | ✅ 15분 |

**결론**: **15분 채택**
- 크레딧 결제 및 관리 시스템 → 보안 우선
- Refresh Token 자동 갱신으로 사용자 불편 최소화
- 기존 보안/아키텍처 설계와 일관성

### 1.3 수정 사항

#### AS-IS (현재 API 스펙)

```json
// POST /v1/auth/login 응답
{
  "status": "success",
  "data": {
    "user": { ... },
    "tokens": {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "Bearer",
      "expires_in": 3600  // ❌ 1시간
    }
  }
}
```

#### TO-BE (수정 후)

```json
// POST /v1/auth/login 응답
{
  "status": "success",
  "data": {
    "user": { ... },
    "tokens": {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "Bearer",
      "expires_in": 900  // ✅ 15분 (900초)
    }
  }
}
```

#### JWT Payload 정의

```json
// Access Token Payload
{
  "user_id": "uuid-string",
  "email": "user@example.com",
  "role": "user|admin",
  "token_type": "access",
  "iat": 1701234567,
  "exp": 1701235467  // iat + 900초
}

// Refresh Token Payload
{
  "user_id": "uuid-string",
  "token_type": "refresh",
  "session_id": "session_uuid",  // 세션 추적용
  "iat": 1701234567,
  "exp": 1701839367  // iat + 7일 (604800초)
}
```

#### 영향받는 엔드포인트 (3개)

1. `POST /v1/auth/signup` - 응답에 `expires_in: 900` 반영
2. `POST /v1/auth/login` - 응답에 `expires_in: 900` 반영
3. `POST /v1/auth/refresh` - 응답에 `expires_in: 900` 반영

---

## 2. API 경로 통일

### 2.1 문제 분석

**현재 혼재 상황:**

| 문서 | 경로 형식 | 예시 |
|------|---------|------|
| `zen-architect_architecture_design.md` | `/api/v1/...` | `POST /api/v1/video/generate` |
| `api-contract-designer_api_spec.md` | `/v1/...` | `POST /v1/videos/generate` |

**RESTful API 경로 표준:**

```
Option A: /api/v1/resource
  - 명시적 (API 레이어 표현)
  - 예: /api/v1/users, /api/v1/videos
  - 장점: API임을 명확히 표현
  - 단점: 긴 경로

Option B: /v1/resource
  - 간결함 (버전만 명시)
  - 예: /v1/users, /v1/videos
  - 장점: 짧고 간단, 현대적
  - 단점: API 레이어 구분 불명확
```

**업계 사례:**

| API | 경로 형식 |
|-----|---------|
| GitHub API | `/api/v3/...` |
| Stripe API | `/v1/...` |
| Twilio API | `/2010-04-01/...` (날짜 버전) |
| Google Cloud | `/v1/...` |
| **트렌드** | **`/v1/...` 선호** |

### 2.2 선택 이유: /v1/

| 기준 | /api/v1/ | /v1/ | 승자 |
|------|---------|------|------|
| 간결성 | 12자 | 4자 | ✅ /v1/ |
| 명확성 | API 레이어 표현 | 버전 명시 | 동등 |
| 현대적 트렌드 | 구식 | 최신 | ✅ /v1/ |
| 문서 일관성 | 1개 문서 | 16개 엔드포인트 정의 | ✅ /v1/ |
| 클라이언트 친화성 | 긴 URL | 짧은 URL | ✅ /v1/ |

**결론**: **/v1/ 채택**
- 이미 `api_spec.md`에 17개 모든 엔드포인트가 `/v1/`로 정의됨
- 업계 트렌드 (Stripe, Google Cloud 등)
- 간결함과 명확성 균형

### 2.3 수정 사항

**변경 범위**: `zen-architect_architecture_design.md` 문서만 수정 (API 스펙은 이미 /v1/ 사용 중)

#### AS-IS (아키텍처 문서)

```markdown
POST /api/v1/auth/signup
POST /api/v1/auth/login
POST /api/v1/videos/generate
GET  /api/v1/admin/users
```

#### TO-BE (수정 후)

```markdown
POST /v1/auth/signup
POST /v1/auth/login
POST /v1/videos/generate
GET  /v1/admin/users
```

**전체 17개 엔드포인트**: 이미 `api_spec.md`에 `/v1/`로 정의됨 → 변경 불필요

---

## 3. 세션 관리 상세 설계

### 3.1 현재 누락 사항

**정의된 내용:**
- JWT 토큰 기반 인증 (Stateless)
- Access Token 15분, Refresh Token 7일
- Redis 블랙리스트 언급

**❌ 누락된 내용:**
1. 로그아웃 시 토큰 무효화 상세 프로세스
2. Refresh Token Rotation 메커니즘
3. 동시 세션 관리 정책
4. 토큰 재사용 방지
5. 세션 만료 시 클라이언트 처리

### 3.2 세션 관리 아키텍처

#### 전체 구조

```
┌─────────────────────────────────────────────────────────────┐
│                     세션 관리 시스템                          │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌────────────┐     ┌──────────────┐     ┌──────────────┐  │
│  │   Client   │────▶│ Access Token │────▶│   API Call   │  │
│  │            │◀────│  (15분)      │◀────│   Response   │  │
│  └────────────┘     └──────────────┘     └──────────────┘  │
│        │                                                     │
│        │ (15분마다 자동 갱신)                               │
│        │                                                     │
│        ▼                                                     │
│  ┌────────────────────────────────────────────────────┐     │
│  │          Refresh Token Flow                        │     │
│  │  ┌─────────┐   ┌───────────┐   ┌──────────────┐   │     │
│  │  │ Refresh │──▶│ Validate  │──▶│  New Tokens  │   │     │
│  │  │ Request │   │ RT + User │   │  (Rotation)  │   │     │
│  │  └─────────┘   └───────────┘   └──────────────┘   │     │
│  └────────────────────────────────────────────────────┘     │
│                                                              │
│  ┌────────────────────────────────────────────────────┐     │
│  │          Logout Flow                               │     │
│  │  ┌─────────┐   ┌───────────┐   ┌──────────────┐   │     │
│  │  │ Logout  │──▶│ Blacklist │──▶│  Revoke All  │   │     │
│  │  │ Request │   │   AT+RT   │   │   Sessions   │   │     │
│  │  └─────────┘   └───────────┘   └──────────────┘   │     │
│  └────────────────────────────────────────────────────┘     │
│                                                              │
│  Storage:                                                    │
│  - Redis: 블랙리스트 (key: token_hash, TTL: 토큰 만료시간)   │
│  - DB: 세션 추적 (user_sessions 테이블)                      │
└─────────────────────────────────────────────────────────────┘
```

### 3.3 Refresh Token Rotation 설계

#### 3.3.1 메커니즘

**보안 원칙:**
- 토큰 갱신 시마다 **새로운 Refresh Token** 발급
- 이전 Refresh Token은 **즉시 무효화**
- 무효화된 RT로 갱신 시도 → **보안 위협 감지**

**플로우:**

```
┌─────────────────────────────────────────────────────────────┐
│          Refresh Token Rotation Flow                         │
└─────────────────────────────────────────────────────────────┘

1. 클라이언트: RT로 토큰 갱신 요청
   POST /v1/auth/refresh
   Body: { "refresh_token": "OLD_RT" }

2. 서버: RT 검증
   ┌────────────────────────────────────────┐
   │ 2.1 JWT Signature 확인                 │
   │ 2.2 만료 시간 확인                     │
   │ 2.3 Redis 블랙리스트 확인              │
   │ 2.4 사용자 상태 확인 (DB)              │
   └────────────────────────────────────────┘
   
3. 서버: 새 토큰 발급
   ┌────────────────────────────────────────┐
   │ 3.1 새 Access Token 생성 (15분)        │
   │ 3.2 새 Refresh Token 생성 (7일)        │
   │ 3.3 OLD_RT를 블랙리스트에 추가         │
   │ 3.4 DB 세션 업데이트                   │
   └────────────────────────────────────────┘

4. 클라이언트: 새 토큰 저장
   - 새 AT를 메모리에 저장
   - 새 RT를 HttpOnly 쿠키에 저장
   - OLD_RT 삭제

5. 보안: OLD_RT 재사용 시도 감지
   ┌────────────────────────────────────────┐
   │ IF (OLD_RT로 갱신 시도)               │
   │ THEN                                   │
   │   - 해당 사용자의 모든 세션 무효화     │
   │   - 보안 팀에 알림 (잠재적 탈취)       │
   │   - 사용자에게 이메일 알림             │
   │   - 강제 재로그인 요구                 │
   └────────────────────────────────────────┘
```

#### 3.3.2 API 명세

**AS-IS (현재 API 스펙 - 간단함)**

```json
// POST /v1/auth/refresh
// Request
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}

// Response (200 OK)
{
  "status": "success",
  "data": {
    "tokens": {
      "access_token": "NEW_AT",
      "token_type": "Bearer",
      "expires_in": 3600
    }
  }
}
```

**TO-BE (개선 후 - Rotation 포함)**

```json
// POST /v1/auth/refresh
// Request
{
  "refresh_token": "OLD_RT"
}

// Response (200 OK) - 성공
{
  "status": "success",
  "data": {
    "tokens": {
      "access_token": "NEW_AT",
      "refresh_token": "NEW_RT",  // ✅ 새로 추가
      "token_type": "Bearer",
      "expires_in": 900
    },
    "session": {
      "session_id": "session_uuid",
      "rotated_at": "2025-12-07T12:00:00Z"
    }
  }
}

// Response (401 Unauthorized) - RT 만료
{
  "status": "error",
  "error": {
    "code": "TOKEN_EXPIRED",
    "message": "Refresh token has expired. Please log in again.",
    "details": {
      "expired_at": "2025-11-30T12:00:00Z"
    }
  }
}

// Response (401 Unauthorized) - RT 블랙리스트 (무효화됨)
{
  "status": "error",
  "error": {
    "code": "TOKEN_REVOKED",
    "message": "Refresh token has been revoked. Please log in again.",
    "details": {
      "revoked_at": "2025-12-07T11:00:00Z",
      "reason": "User logged out"
    }
  }
}

// Response (403 Forbidden) - 재사용 감지 (보안 위협)
{
  "status": "error",
  "error": {
    "code": "TOKEN_REUSE_DETECTED",
    "message": "Refresh token reuse detected. All sessions have been terminated for security.",
    "details": {
      "detection_time": "2025-12-07T12:00:00Z",
      "action_taken": "All user sessions invalidated"
    }
  }
}
```

### 3.4 로그아웃 설계

#### 3.4.1 메커니즘

**옵션 A: 단일 세션 로그아웃** (권장)
- 현재 토큰만 무효화
- 다른 기기 세션 유지

**옵션 B: 전체 세션 로그아웃**
- 모든 기기에서 로그아웃
- 보안 강화

#### 3.4.2 API 명세

**현재 API 스펙 (간단함)**

```json
// POST /v1/auth/logout
// Request
{
  "refresh_token": "RT"
}

// Response (200 OK)
{
  "status": "success",
  "data": {
    "message": "Logged out successfully"
  }
}
```

**개선 후 (상세함)**

```json
// POST /v1/auth/logout
// Headers
Authorization: Bearer <access_token>

// Request Body
{
  "refresh_token": "RT",
  "logout_all_sessions": false  // ✅ 옵션 추가
}

// Response (200 OK) - 단일 세션 로그아웃
{
  "status": "success",
  "data": {
    "message": "Logged out successfully",
    "session": {
      "session_id": "session_uuid",
      "logged_out_at": "2025-12-07T12:00:00Z"
    },
    "remaining_sessions": 2  // 다른 기기 세션 수
  }
}

// Response (200 OK) - 전체 세션 로그아웃
{
  "status": "success",
  "data": {
    "message": "All sessions logged out successfully",
    "sessions_terminated": 3,
    "logged_out_at": "2025-12-07T12:00:00Z"
  }
}
```

**서버 처리 로직:**

```python
@app.post("/v1/auth/logout")
async def logout(
    request: LogoutRequest,
    current_user: User = Depends(get_current_user),
    access_token: str = Depends(oauth2_scheme)
):
    """
    로그아웃 처리
    
    처리 순서:
    1. Access Token 해시화
    2. Refresh Token 해시화
    3. Redis 블랙리스트 추가 (TTL: 토큰 만료 시간)
    4. DB 세션 상태 업데이트
    5. (선택) 모든 세션 무효화
    """
    
    # 1. 토큰 해시 (보안: 원본 토큰은 저장하지 않음)
    at_hash = hashlib.sha256(access_token.encode()).hexdigest()
    rt_hash = hashlib.sha256(request.refresh_token.encode()).hexdigest()
    
    # 2. Redis 블랙리스트 추가
    await redis_client.setex(
        f"blacklist:at:{at_hash}",
        ttl=900,  # 15분 (AT 만료 시간)
        value="revoked"
    )
    await redis_client.setex(
        f"blacklist:rt:{rt_hash}",
        ttl=604800,  # 7일 (RT 만료 시간)
        value="revoked"
    )
    
    # 3. DB 세션 무효화
    if request.logout_all_sessions:
        # 모든 세션 무효화
        await db.revoke_all_sessions(current_user.id)
        sessions_count = await db.count_active_sessions(current_user.id)
    else:
        # 현재 세션만 무효화
        session_id = extract_session_id(request.refresh_token)
        await db.revoke_session(session_id)
        sessions_count = await db.count_active_sessions(current_user.id) - 1
    
    # 4. 감사 로깅
    await log_audit(
        user_id=current_user.id,
        action="logout",
        details={
            "logout_type": "all" if request.logout_all_sessions else "single",
            "sessions_terminated": sessions_count
        }
    )
    
    return {
        "status": "success",
        "data": {
            "message": "Logged out successfully",
            "sessions_terminated": sessions_count,
            "logged_out_at": datetime.utcnow().isoformat()
        }
    }
```

### 3.5 동시 세션 관리 정책

#### 3.5.1 정책 선택

**옵션 A: 무제한 동시 세션**
- 장점: 사용자 편의성 (여러 기기)
- 단점: 보안 취약 (탈취 토큰 무제한 사용)
- 적합: 일반 앱

**옵션 B: 최대 N개 세션** (권장: N=3)
- 장점: 보안과 편의성 균형
- 단점: 구현 복잡도 증가
- 적합: 금융/결제 앱

**옵션 C: 단일 세션만 허용**
- 장점: 최고 보안
- 단점: 사용자 불편 (모바일+웹 동시 불가)
- 적합: 초고보안 앱

**본 프로젝트 선택: 옵션 B (최대 3개 세션)**
- 이유: 크레딧 결제 시스템 → 보안 중요
- 시나리오: 데스크톱 + 모바일 + 태블릿 (3개면 충분)

#### 3.5.2 구현 방식

**DB 스키마 (user_sessions 테이블)**

```sql
CREATE TABLE user_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- 세션 식별
    session_id VARCHAR(255) NOT NULL UNIQUE,  -- RT의 session_id claim
    refresh_token_hash VARCHAR(64) NOT NULL,  -- SHA256 해시
    
    -- 기기 정보
    device_type VARCHAR(50),  -- 'desktop', 'mobile', 'tablet'
    device_name VARCHAR(255),  -- 'Chrome on Windows', 'Safari on iPhone'
    ip_address VARCHAR(45),
    user_agent TEXT,
    
    -- 상태
    status VARCHAR(20) NOT NULL DEFAULT 'active',  -- 'active', 'revoked'
    
    -- 타임스탬프
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    
    INDEX idx_user_sessions_user_id (user_id),
    INDEX idx_user_sessions_status (status),
    INDEX idx_user_sessions_expires (expires_at)
);
```

**로그인 시 세션 관리:**

```python
@app.post("/v1/auth/login")
async def login(form: LoginRequest):
    # 1. 사용자 인증
    user = await authenticate_user(form.email, form.password)
    
    # 2. 현재 활성 세션 수 확인
    active_sessions = await db.count_active_sessions(user.id)
    
    # 3. 최대 세션 수 초과 시
    MAX_SESSIONS = 3
    if active_sessions >= MAX_SESSIONS:
        # 가장 오래된 세션 자동 종료
        oldest_session = await db.get_oldest_session(user.id)
        await db.revoke_session(oldest_session.id)
        
        # Redis 블랙리스트에 추가
        await redis_client.setex(
            f"blacklist:rt:{oldest_session.refresh_token_hash}",
            ttl=604800,
            value="revoked:max_sessions_exceeded"
        )
    
    # 4. 새 세션 생성
    session_id = str(uuid.uuid4())
    access_token = create_access_token(user.id, user.role)
    refresh_token = create_refresh_token(user.id, session_id)
    
    # 5. DB에 세션 저장
    await db.create_session(
        user_id=user.id,
        session_id=session_id,
        refresh_token_hash=hashlib.sha256(refresh_token.encode()).hexdigest(),
        device_type=extract_device_type(request.headers.get("user-agent")),
        device_name=extract_device_name(request.headers.get("user-agent")),
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        expires_at=datetime.utcnow() + timedelta(days=7)
    )
    
    return {
        "status": "success",
        "data": {
            "user": user.to_dict(),
            "tokens": {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": "Bearer",
                "expires_in": 900
            },
            "session": {
                "session_id": session_id,
                "active_sessions": active_sessions + 1,
                "max_sessions": MAX_SESSIONS
            }
        }
    }
```

#### 3.5.3 활성 세션 조회 API (신규)

```json
// GET /v1/auth/sessions
// Headers: Authorization: Bearer <access_token>

// Response (200 OK)
{
  "status": "success",
  "data": {
    "sessions": [
      {
        "session_id": "session_uuid_1",
        "device_type": "desktop",
        "device_name": "Chrome on Windows 11",
        "ip_address": "203.0.113.1",
        "last_used_at": "2025-12-07T12:00:00Z",
        "created_at": "2025-12-01T10:00:00Z",
        "expires_at": "2025-12-08T10:00:00Z",
        "is_current": true  // 현재 세션
      },
      {
        "session_id": "session_uuid_2",
        "device_type": "mobile",
        "device_name": "Safari on iPhone 15",
        "ip_address": "198.51.100.1",
        "last_used_at": "2025-12-06T08:00:00Z",
        "created_at": "2025-11-28T09:00:00Z",
        "expires_at": "2025-12-05T09:00:00Z",
        "is_current": false
      }
    ],
    "total_sessions": 2,
    "max_sessions": 3
  }
}
```

#### 3.5.4 특정 세션 무효화 API (신규)

```json
// DELETE /v1/auth/sessions/{session_id}
// Headers: Authorization: Bearer <access_token>

// Response (200 OK)
{
  "status": "success",
  "data": {
    "message": "Session revoked successfully",
    "session_id": "session_uuid_2",
    "revoked_at": "2025-12-07T12:00:00Z",
    "remaining_sessions": 1
  }
}

// Response (403 Forbidden) - 현재 세션 무효화 시도
{
  "status": "error",
  "error": {
    "code": "CANNOT_REVOKE_CURRENT_SESSION",
    "message": "Cannot revoke the current session. Use logout endpoint instead."
  }
}
```

### 3.6 Redis 구조 설계

#### 3.6.1 키 구조

```
┌─────────────────────────────────────────────────────────────┐
│                   Redis 키 네이밍 전략                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. 블랙리스트 (Access Token)                                │
│     Key: blacklist:at:<token_hash>                          │
│     Value: "revoked"                                        │
│     TTL: 900초 (15분)                                       │
│                                                              │
│  2. 블랙리스트 (Refresh Token)                               │
│     Key: blacklist:rt:<token_hash>                          │
│     Value: "revoked:<reason>"                               │
│     TTL: 604800초 (7일)                                     │
│                                                              │
│  3. 세션 활성 상태 (선택적 - DB 보조)                        │
│     Key: session:active:<user_id>                           │
│     Value: Set of session_ids                               │
│     TTL: 604800초                                           │
│                                                              │
│  4. Rate Limiting (기존)                                    │
│     Key: ratelimit:login:<ip_address>                       │
│     Value: count                                            │
│     TTL: 3600초                                             │
└─────────────────────────────────────────────────────────────┘
```

#### 3.6.2 예시 커맨드

```redis
# 로그아웃 시 - Access Token 블랙리스트 추가
SETEX blacklist:at:a1b2c3d4e5f6... 900 "revoked"

# 로그아웃 시 - Refresh Token 블랙리스트 추가
SETEX blacklist:rt:f6e5d4c3b2a1... 604800 "revoked:user_logout"

# 토큰 검증 시 - 블랙리스트 확인
GET blacklist:at:a1b2c3d4e5f6...
# 결과: "revoked" → 거부
# 결과: nil → 허용

# 활성 세션 추적 (선택적)
SADD session:active:user_uuid session_id_1 session_id_2
SMEMBERS session:active:user_uuid
# 결과: ["session_id_1", "session_id_2"]

# 세션 수 확인
SCARD session:active:user_uuid
# 결과: 2
```

### 3.7 클라이언트 처리 가이드

#### 3.7.1 자동 토큰 갱신

**프론트엔드 (JavaScript 예시):**

```javascript
// Axios Interceptor를 활용한 자동 갱신
let isRefreshing = false;
let failedQueue = [];

const processQueue = (error, token = null) => {
  failedQueue.forEach(prom => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  
  failedQueue = [];
};

axios.interceptors.response.use(
  response => response,
  async error => {
    const originalRequest = error.config;

    // 401 Unauthorized + 토큰 만료 에러
    if (error.response?.status === 401 && 
        error.response?.data?.error?.code === 'TOKEN_EXPIRED' &&
        !originalRequest._retry) {
      
      if (isRefreshing) {
        // 다른 요청이 이미 갱신 중 → 대기
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        }).then(token => {
          originalRequest.headers['Authorization'] = 'Bearer ' + token;
          return axios(originalRequest);
        }).catch(err => Promise.reject(err));
      }

      originalRequest._retry = true;
      isRefreshing = true;

      try {
        // Refresh Token으로 새 토큰 발급
        const refreshToken = getRefreshToken();  // 쿠키 or localStorage
        const response = await axios.post('/v1/auth/refresh', {
          refresh_token: refreshToken
        });

        const { access_token, refresh_token } = response.data.data.tokens;
        
        // 새 토큰 저장
        setAccessToken(access_token);
        setRefreshToken(refresh_token);
        
        // 원래 요청 재시도
        axios.defaults.headers.common['Authorization'] = 'Bearer ' + access_token;
        processQueue(null, access_token);
        
        return axios(originalRequest);
      } catch (err) {
        // Refresh Token도 만료 → 로그인 페이지로
        processQueue(err, null);
        redirectToLogin();
        return Promise.reject(err);
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(error);
  }
);
```

#### 3.7.2 세션 만료 처리

```javascript
// 세션 만료 시 클라이언트 처리
if (error.response?.data?.error?.code === 'TOKEN_REVOKED') {
  // 강제 로그아웃
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  
  // 사용자에게 알림
  showNotification({
    type: 'warning',
    message: 'Your session has been terminated. Please log in again.'
  });
  
  // 로그인 페이지로 리다이렉트
  window.location.href = '/login';
}

// 재사용 감지 시 (보안 위협)
if (error.response?.data?.error?.code === 'TOKEN_REUSE_DETECTED') {
  // 강제 로그아웃 + 보안 경고
  localStorage.clear();
  
  showNotification({
    type: 'error',
    message: 'Security alert: All sessions terminated. Please log in and change your password.'
  });
  
  window.location.href = '/login?security_alert=1';
}
```

---

## 4. 업데이트된 인증 API 전체 스펙

### 4.1 회원가입

```http
POST /v1/auth/signup
Content-Type: application/json
```

**Request:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!",
  "name": "홍길동"
}
```

**Response (201 Created):**
```json
{
  "status": "success",
  "data": {
    "user": {
      "id": "user_abc123",
      "email": "user@example.com",
      "name": "홍길동",
      "role": "user",
      "created_at": "2025-12-07T12:00:00Z"
    },
    "tokens": {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "Bearer",
      "expires_in": 900  // ✅ 15분
    },
    "session": {
      "session_id": "session_uuid",
      "active_sessions": 1,
      "max_sessions": 3
    }
  }
}
```

### 4.2 로그인

```http
POST /v1/auth/login
Content-Type: application/json
```

**Request:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!"
}
```

**Response (200 OK):**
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
      "expires_in": 900  // ✅ 15분
    },
    "session": {
      "session_id": "session_uuid",
      "active_sessions": 2,
      "max_sessions": 3,
      "replaced_oldest": false  // 최대 세션 초과로 이전 세션 종료 여부
    }
  }
}
```

### 4.3 로그아웃

```http
POST /v1/auth/logout
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Request:**
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "logout_all_sessions": false  // true: 모든 기기에서 로그아웃
}
```

**Response (200 OK):**
```json
{
  "status": "success",
  "data": {
    "message": "Logged out successfully",
    "session": {
      "session_id": "session_uuid",
      "logged_out_at": "2025-12-07T12:00:00Z"
    },
    "remaining_sessions": 1  // 다른 기기 세션 수
  }
}
```

### 4.4 토큰 갱신

```http
POST /v1/auth/refresh
Content-Type: application/json
```

**Request:**
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response (200 OK):**
```json
{
  "status": "success",
  "data": {
    "tokens": {
      "access_token": "NEW_eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "refresh_token": "NEW_eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",  // ✅ Rotation
      "token_type": "Bearer",
      "expires_in": 900  // ✅ 15분
    },
    "session": {
      "session_id": "session_uuid",
      "rotated_at": "2025-12-07T12:00:00Z"
    }
  }
}
```

### 4.5 세션 목록 조회 (신규)

```http
GET /v1/auth/sessions
Authorization: Bearer <access_token>
```

**Response (200 OK):**
```json
{
  "status": "success",
  "data": {
    "sessions": [
      {
        "session_id": "session_uuid_1",
        "device_type": "desktop",
        "device_name": "Chrome on Windows 11",
        "ip_address": "203.0.113.1",
        "last_used_at": "2025-12-07T12:00:00Z",
        "created_at": "2025-12-01T10:00:00Z",
        "expires_at": "2025-12-08T10:00:00Z",
        "is_current": true
      },
      {
        "session_id": "session_uuid_2",
        "device_type": "mobile",
        "device_name": "Safari on iPhone",
        "ip_address": "198.51.100.1",
        "last_used_at": "2025-12-06T08:00:00Z",
        "created_at": "2025-11-28T09:00:00Z",
        "expires_at": "2025-12-05T09:00:00Z",
        "is_current": false
      }
    ],
    "total_sessions": 2,
    "max_sessions": 3
  }
}
```

### 4.6 특정 세션 무효화 (신규)

```http
DELETE /v1/auth/sessions/{session_id}
Authorization: Bearer <access_token>
```

**Response (200 OK):**
```json
{
  "status": "success",
  "data": {
    "message": "Session revoked successfully",
    "session_id": "session_uuid_2",
    "revoked_at": "2025-12-07T12:00:00Z",
    "remaining_sessions": 1
  }
}
```

---

## 5. 새로운 에러 코드 정의

### 5.1 인증/세션 관련 에러 코드

| 코드 | HTTP 상태 | 설명 | 발생 시나리오 |
|------|----------|------|-------------|
| `TOKEN_EXPIRED` | 401 | 토큰이 만료됨 | AT 15분 경과, RT 7일 경과 |
| `TOKEN_INVALID` | 401 | 토큰이 유효하지 않음 | 서명 불일치, 형식 오류 |
| `TOKEN_REVOKED` | 401 | 토큰이 무효화됨 | 로그아웃된 토큰, 블랙리스트 |
| `TOKEN_REUSE_DETECTED` | 403 | 재사용 감지 (보안 위협) | 이전 RT로 갱신 시도 |
| `INVALID_REFRESH_TOKEN` | 401 | Refresh Token 불일치 | RT 검증 실패 |
| `SESSION_EXPIRED` | 401 | 세션이 만료됨 | DB 세션 만료 |
| `SESSION_REVOKED` | 401 | 세션이 무효화됨 | 강제 로그아웃 |
| `MAX_SESSIONS_EXCEEDED` | 409 | 최대 세션 수 초과 | 4개 이상 로그인 시도 |
| `CANNOT_REVOKE_CURRENT_SESSION` | 403 | 현재 세션 무효화 불가 | 자신의 세션 삭제 시도 |

### 5.2 에러 응답 예시

#### TOKEN_EXPIRED

```json
{
  "status": "error",
  "error": {
    "code": "TOKEN_EXPIRED",
    "message": "Access token has expired. Please refresh using your refresh token.",
    "details": {
      "expired_at": "2025-12-07T11:45:00Z",
      "token_type": "access"
    }
  }
}
```

#### TOKEN_REUSE_DETECTED

```json
{
  "status": "error",
  "error": {
    "code": "TOKEN_REUSE_DETECTED",
    "message": "Refresh token reuse detected. All sessions terminated for security.",
    "details": {
      "detection_time": "2025-12-07T12:00:00Z",
      "action_taken": "All user sessions invalidated",
      "security_alert": true,
      "recommended_action": "Change password immediately"
    }
  }
}
```

#### MAX_SESSIONS_EXCEEDED

```json
{
  "status": "error",
  "error": {
    "code": "MAX_SESSIONS_EXCEEDED",
    "message": "Maximum number of concurrent sessions exceeded. Oldest session terminated.",
    "details": {
      "max_sessions": 3,
      "current_sessions": 3,
      "terminated_session": {
        "session_id": "old_session_uuid",
        "device_name": "Safari on iPhone",
        "last_used": "2025-11-28T09:00:00Z"
      }
    }
  }
}
```

---

## 6. Redis 및 DB 구조 상세

### 6.1 Redis 스키마

```redis
# 1. Access Token 블랙리스트
# Key: blacklist:at:<SHA256(token)>
# Value: revoked_at timestamp
# TTL: 900초 (15분)
SETEX blacklist:at:a1b2c3d4e5f6... 900 "2025-12-07T12:00:00Z"

# 2. Refresh Token 블랙리스트
# Key: blacklist:rt:<SHA256(token)>
# Value: JSON {reason, revoked_at}
# TTL: 604800초 (7일)
SETEX blacklist:rt:f6e5d4c3b2a1... 604800 '{"reason":"user_logout","revoked_at":"2025-12-07T12:00:00Z"}'

# 3. 활성 세션 추적 (선택적 - DB 보조)
# Key: session:active:<user_id>
# Value: Set of session_ids
# TTL: 604800초
SADD session:active:user_abc123 session_uuid_1 session_uuid_2
EXPIRE session:active:user_abc123 604800

# 4. Rate Limiting (기존)
# Key: ratelimit:<endpoint>:<identifier>
# Value: count
# TTL: 60초 (1분)
INCR ratelimit:login:203.0.113.1
EXPIRE ratelimit:login:203.0.113.1 60
```

### 6.2 DB 스키마 (user_sessions 테이블)

```sql
-- 사용자 세션 추적
CREATE TABLE user_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- 세션 식별
    session_id VARCHAR(255) NOT NULL UNIQUE,
    refresh_token_hash VARCHAR(64) NOT NULL,  -- SHA256
    
    -- 기기 정보
    device_type VARCHAR(50),  -- 'desktop', 'mobile', 'tablet', 'unknown'
    device_name VARCHAR(255),
    ip_address VARCHAR(45),  -- IPv4/IPv6
    user_agent TEXT,
    
    -- 상태
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'revoked', 'expired')),
    revocation_reason VARCHAR(100),  -- 'user_logout', 'max_sessions_exceeded', 'security_alert'
    
    -- 타임스탬프
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    
    -- 인덱스
    INDEX idx_user_sessions_user_id (user_id),
    INDEX idx_user_sessions_session_id (session_id),
    INDEX idx_user_sessions_status (status),
    INDEX idx_user_sessions_expires (expires_at)
);

-- 세션 자동 정리 (만료된 세션 삭제)
CREATE INDEX idx_user_sessions_cleanup 
ON user_sessions(expires_at) 
WHERE status = 'active';

-- 예시 쿼리
-- 활성 세션 조회
SELECT * FROM user_sessions 
WHERE user_id = $1 
  AND status = 'active' 
  AND expires_at > NOW()
ORDER BY last_used_at DESC;

-- 세션 무효화
UPDATE user_sessions 
SET status = 'revoked',
    revoked_at = NOW(),
    revocation_reason = $2
WHERE session_id = $1;

-- 만료된 세션 정리 (Cron Job)
DELETE FROM user_sessions 
WHERE expires_at < NOW() - INTERVAL '7 days';
```

### 6.3 토큰 해싱 방식

```python
import hashlib

def hash_token(token: str) -> str:
    """
    토큰 해싱 (SHA256)
    
    이유:
    - Redis/DB에 원본 토큰 저장하지 않음 (보안)
    - 토큰 탈취 시 DB 유출되어도 재사용 불가
    """
    return hashlib.sha256(token.encode()).hexdigest()

# 사용 예시
access_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
token_hash = hash_token(access_token)
# → "a1b2c3d4e5f6789012345678901234567890123456789012345678901234"

# Redis 저장
await redis_client.setex(
    f"blacklist:at:{token_hash}",
    ttl=900,
    value="revoked"
)
```

---

## 7. 최종 권고 사항

### 7.1 즉시 수정 (Phase 2 완료 전)

✅ **필수 수정 (3개)**

1. **토큰 만료 시간 통일**
   - 파일: `docs/reports/design_phase/api-contract-designer_api_spec.md`
   - 수정: `expires_in: 3600` → `expires_in: 900`
   - 영향: Line 57, 265, 325 (3곳)
   - 소요 시간: 5분

2. **API 경로 통일**
   - 파일: `docs/reports/design_phase/zen-architect_architecture_design.md`
   - 수정: `/api/v1/` → `/v1/`
   - 영향: 아키텍처 문서의 모든 엔드포인트 예시
   - 소요 시간: 10분

3. **세션 관리 상세 추가**
   - 본 문서 (api-contract-designer_corrections_and_enhancements.md) 참조
   - 구현 가이드: Section 3 전체
   - 영향: 인증 API 4개 + 새 엔드포인트 2개
   - 소요 시간: 구현 시 4-6시간

### 7.2 구현 시 고려사항

#### 보안

- **토큰 저장**: 원본 저장 금지, 해시만 저장
- **재사용 감지**: 즉시 모든 세션 무효화 + 알림
- **감사 로깅**: 모든 로그인/로그아웃/토큰 갱신 기록

#### 성능

- **Redis TTL**: 만료 시간과 동일하게 설정
- **DB 정리**: 만료 세션 정기적 삭제 (Cron)
- **인덱스**: session_id, user_id, expires_at

#### 사용자 경험

- **자동 갱신**: 클라이언트 Interceptor 구현
- **명확한 에러**: 만료 vs 무효화 vs 재사용 구분
- **세션 관리**: 사용자가 활성 세션 조회/삭제 가능

### 7.3 테스트 체크리스트

**인증 플로우 테스트:**
- [ ] 회원가입 → 토큰 발급 (expires_in=900 확인)
- [ ] 로그인 → 토큰 발급 (최대 3세션 제한)
- [ ] 토큰 갱신 → 새 AT+RT 발급 (Rotation 확인)
- [ ] 로그아웃 → 토큰 블랙리스트 추가
- [ ] 만료된 토큰 사용 → 401 에러
- [ ] 무효화된 토큰 사용 → 401 에러
- [ ] RT 재사용 → 403 에러 + 모든 세션 종료

**동시 세션 테스트:**
- [ ] 3개 세션 로그인 → 성공
- [ ] 4번째 세션 로그인 → 가장 오래된 세션 자동 종료
- [ ] 세션 목록 조회 → 최대 3개 표시
- [ ] 특정 세션 삭제 → 해당 세션만 무효화

**보안 테스트:**
- [ ] 블랙리스트 토큰 → API 호출 거부
- [ ] 감사 로그 기록 → 모든 인증 이벤트 저장
- [ ] Rate Limiting → 로그인 5회 실패 시 15분 잠금

---

## 8. 변경 사항 요약

| 항목 | 변경 전 | 변경 후 | 근거 |
|------|---------|---------|------|
| Access Token 만료 | 1시간 | **15분** | OWASP 권장, 보안 강화 |
| Refresh Token 만료 | 7일 | 7일 (유지) | 사용자 편의성 |
| API 경로 | `/api/v1/` | **`/v1/`** | 업계 표준, 간결성 |
| Token Rotation | 미정의 | **Rotation 구현** | 재사용 방지 |
| 로그아웃 | 단순 무효화 | **블랙리스트 + DB 세션** | 추적성 |
| 동시 세션 | 무제한 | **최대 3개** | 보안과 편의성 균형 |
| 새 엔드포인트 | - | **2개 추가** | 세션 관리 기능 |
| 에러 코드 | 4개 | **9개** | 명확한 에러 처리 |

---

## 9. 다음 단계

### Phase 3 구현 전 확인사항

1. ✅ **문서 수정 완료**
   - [ ] api_spec.md 토큰 시간 수정
   - [ ] architecture.md API 경로 수정
   - [ ] 본 문서를 구현 가이드로 활용

2. ✅ **보안 검토**
   - [ ] 보안 팀 리뷰 (토큰 정책 변경)
   - [ ] 침투 테스트 계획 수립

3. ✅ **구현 계획**
   - [ ] Redis 스키마 적용
   - [ ] DB 마이그레이션 (user_sessions 테이블)
   - [ ] FastAPI 엔드포인트 구현
   - [ ] 클라이언트 Interceptor 구현

4. ✅ **테스트**
   - [ ] 단위 테스트 (토큰 검증, 세션 관리)
   - [ ] 통합 테스트 (전체 인증 플로우)
   - [ ] 부하 테스트 (동시 세션)

---

## 부록 A: 참고 문서

1. `docs/reports/design_phase/final_design_validation_report.md` - 검증 보고서
2. `docs/reports/design_phase/api-contract-designer_api_spec.md` - 현재 API 스펙
3. `docs/reports/design_phase/security-guardian_security_design.md` - 보안 설계
4. `docs/reports/design_phase/zen-architect_architecture_design.md` - 아키텍처 설계
5. OWASP JWT Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html

---

## 부록 B: 용어 정의

| 용어 | 정의 |
|------|------|
| **AT** | Access Token (15분 만료) |
| **RT** | Refresh Token (7일 만료) |
| **Rotation** | 토큰 갱신 시 새 RT 발급, 이전 RT 무효화 |
| **Blacklist** | 무효화된 토큰 목록 (Redis 저장) |
| **Session** | 사용자의 로그인 세션 (기기별 구분) |
| **JWT** | JSON Web Token |
| **OWASP** | Open Web Application Security Project |

---

**문서 종료**

**작성자**: api-contract-designer (Claude Sonnet 4.5)
**최종 검토**: 2025-12-07
**버전**: 1.0
**상태**: 최종 승인 대기

**변경 이력**:
- 2025-12-07: 초안 작성 (토큰 정책, API 경로, 세션 관리 상세 설계)
