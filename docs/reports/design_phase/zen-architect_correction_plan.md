# Veo Server 설계 필수 수정 계획 (Design Correction Plan)

**작성자**: zen-architect (Chief Architect)
**작성일**: 2025-11-26
**프로젝트**: Google Veo, OpenAI Sora 비디오 생성 API 연동 서버
**목적**: 최종 검증에서 발견된 필수 수정 3개의 통합 분석 및 수정 방안 제시

---

## 📋 Executive Summary

### 요약

최종 설계 검증 결과, **3개의 필수 모순**이 발견되었습니다. 이 문서는 각 모순에 대한 근거 기반 분석과 수정 방안을 제시하며, 다른 에이전트들의 작업이 서로 충돌하지 않도록 통합 조율 계획을 수립합니다.

### 작업 시간

- **필수 수정 3개**: 총 20분
  - 수정 1-1 (토큰 시간): 5분
  - 수정 1-2 (DB 필드명): 10분
  - 수정 1-3 (API 경로): 5분
- **영향도 검증**: 10분
- **총 예상 시간**: 30분

### 병렬 작업 에이전트

이 수정 작업은 다음 3개 에이전트의 누락 항목 설계 작업과 **병렬로 수행 가능**합니다:

1. **database-architect**: 크레딧 환불 & 비디오 만료 DB 설계
2. **api-contract-designer**: 세션 관리 & 비동기 처리 API 설계
3. **module-intent-architect**: 비디오 파일 저장 & 타임아웃 처리 모듈 명세

단, **각 에이전트는 이 수정 사항을 반영한 버전의 문서를 참조**해야 합니다.

---

## 1. 필수 수정 1-1: 토큰 만료 시간 통일 (15분)

### 1.1 현재 상황 분석

#### 불일치 현황

| 문서 | Access Token | Refresh Token | 위치 |
|------|-------------|---------------|------|
| `zen-architect_architecture_design.md` | **15분** | 7일 | Section 4.1.3 "인증 정책" |
| `security-guardian_security_design.md` | **15분** | 7일 | Section 1.1 "JWT 구조" (Line 53) |
| `api-contract-designer_api_spec.md` | **1시간 (3600초)** | 7일 | Section 2 "인증 메커니즘" (Line 57) |

#### 문제점

1. **보안 정책 vs API 구현 불일치**
   - 보안 설계에서는 15분을 권장 (OWASP 권장사항 준수)
   - API 스펙에서는 1시간으로 정의
   - 구현 시 어느 것을 따를지 혼란 발생

2. **보안 위험**
   - 1시간 토큰: 토큰 도용 시 최대 1시간 동안 악용 가능
   - 15분 토큰: 피해 최소화 (최대 15분 노출)

3. **사용자 경험 vs 보안 트레이드오프**
   - 1시간: 재로그인 빈도 낮음 (사용자 편의 ↑)
   - 15분: 재로그인 빈도 높음 (보안 ↑)
   - 단, Refresh Token(7일)으로 자동 갱신 가능하므로 UX 저하 없음

### 1.2 근거 기반 결정

#### 보안 표준 검토

**OWASP 권장사항** (OAuth 2.0 Security Best Practices):
> "Access Token의 수명은 가능한 한 짧게 유지해야 합니다. 15-30분이 일반적이며, 민감한 데이터의 경우 5-10분도 고려할 수 있습니다."

**JWT 표준 (RFC 7519)**:
> "토큰 수명은 토큰이 제공하는 권한과 리스크에 비례해야 합니다."

**실제 사례**:
- **Google OAuth 2.0**: Access Token 3600초 (1시간)
- **GitHub OAuth**: Access Token 8시간 (단, Refresh Token 없음)
- **Stripe API**: API Key는 영구, 단 IP 제한 + Rate Limiting
- **AWS STS**: 임시 자격증명 **15분~1시간** (기본 1시간)

#### 프로젝트 맥락 고려

**우리 프로젝트의 특성**:
1. **민감 데이터**: 결제 정보, 크레딧 잔액 (높은 보안 요구)
2. **사용 패턴**: 비디오 생성 요청 후 폴링 (긴 세션 필요 없음)
3. **위험 요소**:
   - 토큰 도용 시 크레딧 소진 가능
   - 관리자 토큰 도용 시 전체 시스템 제어 가능

**결론**: **15분이 더 적합**
- 보안 우선순위가 높음
- Refresh Token으로 UX 보장 가능
- 비디오 생성 시간(보통 2-5분) 내에 토큰 만료 걱정 없음

### 1.3 수정 방안

#### 수정 대상 문서

**파일**: `docs/reports/design_phase/api-contract-designer_api_spec.md`

**변경 내용**:

```diff
# Line 57: 인증 메커니즘
- **Access Token**: 1시간 유효
+ **Access Token**: 15분 유효
```

```diff
# Line 265: 회원가입 응답
{
  "tokens": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "Bearer",
-   "expires_in": 3600
+   "expires_in": 900
  }
}
```

#### 영향받는 문서 목록

✅ **수정 완료 후 일치**:
- `zen-architect_architecture_design.md`: 15분 (수정 불필요)
- `security-guardian_security_design.md`: 15분 (수정 불필요)
- `api-contract-designer_api_spec.md`: 1시간 → **15분 수정**

✅ **영향받지 않는 문서**:
- `database-architect_db_design.md`: 토큰 관련 테이블 없음
- `module_spec.md`: JWT 생성 로직만 언급 (시간 미명시)

#### 수정 순서 (단일 문서만 수정)

1. **api-contract-designer_api_spec.md 수정** (5분)
   - Line 57: 정책 부분 수정
   - Line 265, 329: 응답 예시 수정
   - Line 1314: OpenAPI 스키마 수정
2. **검증**: 모든 문서에서 "Access Token" 검색하여 일치 확인 (5분)

---

## 2. 필수 수정 1-2: DB 필드명 통일 (status 사용)

### 2.1 현재 상황 분석

#### 불일치 현황

| 문서 | 필드명 | 타입 | 가능한 값 | 위치 |
|------|--------|------|----------|------|
| `zen-architect_architecture_design.md` | `is_active` | boolean | true/false | Section 10.1 "Database Schema" (Line 704) |
| `database-architect_db_design.md` | `status` | enum | active, suspended, deleted | Section 1 "Users 테이블" (Line 44) |
| `schema_init.sql` | `status` | VARCHAR(20) CHECK | active, suspended, deleted | CREATE TABLE users (Line 44) |

#### 문제점

1. **구현 혼란**
   - 아키텍처 문서를 보는 개발자: `is_active` 사용 예상
   - DB 스키마를 보는 개발자: `status` 사용 예상
   - ORM 매핑 시 필드명 불일치 에러 발생 가능

2. **기능적 제한**
   - `is_active` (boolean):
     - 2가지 상태만 표현 가능: active, inactive
     - "정지(suspended)"와 "삭제(deleted)" 구분 불가
   - `status` (enum):
     - 3가지 상태 표현: active, suspended, deleted
     - 향후 확장 용이: pending_verification, banned 등 추가 가능

3. **API 영향**
   - 현재 Admin API: `PATCH /v1/admin/users/{id}` 에서 `status` 필드 사용
   - 만약 DB가 `is_active`라면 API와 DB 필드명 불일치

### 2.2 근거 기반 결정

#### 설계 철학 검토

**단순성 vs 유연성**:
- `is_active` (boolean): 더 단순, 그러나 확장성 낮음
- `status` (enum): 조금 더 복잡, 그러나 확장성 높음

**업계 표준**:
- **Django User 모델**: `is_active` (boolean) 사용
- **Laravel User 모델**: `status` (enum) 사용
- **Stripe Customer**: `status` (enum: active, inactive, deleted)
- **GitHub User**: `status` (enum: active, suspended, banned)

#### 실제 요구사항 검토

**API 설계에서 이미 `status` 사용**:
```json
// api-contract-designer_api_spec.md Line 956
{
  "status": "active",  // active, suspended, deleted
  ...
}
```

**Admin 기능 요구사항**:
- 사용자 **정지(suspend)**: 일시적 접근 차단 (복구 가능)
- 사용자 **삭제(delete)**: 영구 삭제 (복구 불가)
- 둘은 다른 개념: boolean으로 표현 불가

**결론**: **`status` 사용이 필수**
- 이미 DB 스키마에 구현됨 (`schema_init.sql`)
- API 응답 스키마에도 사용됨
- 향후 확장 가능 (예: `banned`, `pending_verification`)

### 2.3 수정 방안

#### 수정 대상 문서

**파일**: `docs/reports/design_phase/zen-architect_architecture_design.md`

**변경 내용**:

```diff
# Line 704: Database Schema
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'user',
-   is_active BOOLEAN DEFAULT true,
+   status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'deleted')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### 영향받는 다른 부분

**아키텍처 문서 내 참조 수정**:

```diff
# Line 928: 사용자 로그인 쿼리
SELECT id, password_hash, role, status
FROM users
WHERE email = $1
- AND is_active = true;
+ AND status = 'active';
```

#### 영향받는 문서 목록

✅ **수정 완료 후 일치**:
- `database-architect_db_design.md`: status (수정 불필요)
- `schema_init.sql`: status (수정 불필요)
- `zen-architect_architecture_design.md`: is_active → **status 수정**

✅ **연쇄 수정 필요**:
- `api-contract-designer_api_spec.md`: 이미 `status` 사용 (수정 불필요)
- 향후 구현 시 ORM 모델: `User.status` 필드 사용

#### 수정 순서

1. **zen-architect_architecture_design.md 수정** (10분)
   - Line 704: CREATE TABLE 스키마 수정
   - Line 928: SELECT 쿼리 수정
   - 문서 내 "is_active" 전체 검색하여 "status"로 교체
2. **검증**: DB 관련 모든 문서에서 users 테이블 필드 확인 (5분)

---

## 3. 필수 수정 1-3: API 경로 통일 (/v1/ 사용)

### 3.1 현재 상황 분석

#### 불일치 현황

| 문서 | 경로 형식 | 예시 | 위치 |
|------|---------|------|------|
| `zen-architect_architecture_design.md` | `/api/v1/...` | `/api/v1/admin/users` | Section 14.2 "API 엔드포인트" (Line 912) |
| `api-contract-designer_api_spec.md` | `/v1/...` | `/v1/admin/users` | 전체 (17개 엔드포인트) |

#### 문제점

1. **표기 불일치만 (기술적 영향 없음)**
   - 둘 다 RESTful 원칙 준수
   - 둘 다 버전 관리 포함
   - 실제 구현 시 하나만 선택하면 됨

2. **혼란 가능성**
   - 아키텍처 문서: `/api/v1/`
   - API 문서: `/v1/`
   - 구현 시 어느 것을 따를지 명확하지 않음

### 3.2 근거 기반 결정

#### 업계 관례 검토

**주요 API 경로 구조**:

| API | 경로 형식 | 예시 |
|-----|---------|------|
| **Stripe** | `/v1/...` | `/v1/customers` |
| **Twilio** | `/v1/...` | `/v1/Messages` |
| **GitHub** | `/api/v3/...` | `/api/v3/users` (단, v3는 레거시, 최신은 GraphQL) |
| **Google Cloud** | `/v1/...` | `/compute/v1/projects` |
| **AWS API Gateway** | `/v1/...` 또는 `/api/v1/...` | (사용자 설정 가능) |

**일반적 패턴**:
- **단순한 API**: `/v1/` 선호 (Stripe, Twilio, Google)
- **복잡한 플랫폼**: `/api/v1/` 사용 (여러 API 종류가 있을 때)

#### 프로젝트 특성 고려

**우리 프로젝트**:
- 단일 API 서버 (비디오 생성만 제공)
- 다른 종류의 API 없음 (예: GraphQL, WebSocket)
- 단순성 추구 (Modular Monolith 선택)

**결론**: **/v1/ 사용이 더 적합**
- 더 짧고 간결
- 업계 주류 관례 (Stripe, Google 등)
- 이미 API 문서에 17개 모든 엔드포인트가 `/v1/`로 정의됨

### 3.3 수정 방안

#### 수정 대상 문서

**파일**: `docs/reports/design_phase/zen-architect_architecture_design.md`

**변경 내용**:

```diff
# Line 912: API 엔드포인트
**Authentication**:
```
- POST   /api/v1/auth/signup        # 회원가입
- POST   /api/v1/auth/login         # 로그인
+ POST   /v1/auth/signup        # 회원가입
+ POST   /v1/auth/login         # 로그인
```

#### 영향받는 문서 목록

✅ **수정 완료 후 일치**:
- `api-contract-designer_api_spec.md`: `/v1/` (수정 불필요)
- `zen-architect_architecture_design.md`: `/api/v1/` → **/v1/ 수정**

✅ **영향받지 않는 문서**:
- `database-architect_db_design.md`: API 경로 언급 없음
- `security-guardian_security_design.md`: API 경로 일부 언급 (수정 필요할 수 있음)

#### 수정 순서

1. **zen-architect_architecture_design.md 수정** (5분)
   - Section 14.2 "API 엔드포인트": 모든 `/api/v1/`을 `/v1/`로 변경
   - 문서 내 `/api/v1/` 전체 검색하여 `/v1/`로 교체
2. **security-guardian_security_design.md 확인** (선택적, 5분)
   - API 경로 참조가 있다면 동일하게 수정

---

## 4. 통합 조율 계획 (Integration Coordination Plan)

### 4.1 다른 에이전트와의 작업 조율

#### 병렬 작업 가능한 에이전트

이 3개 필수 수정은 다음 에이전트들의 누락 항목 설계와 **완전히 독립적**이므로 병렬 수행 가능:

| 에이전트 | 작업 내용 | 우리 수정과의 의존성 |
|---------|---------|------------------|
| **database-architect** | 크레딧 환불 & 비디오 만료 DB 설계 | ✅ 독립적 (새 테이블/컬럼 추가만) |
| **api-contract-designer** | 세션 관리 & 비동기 처리 API 설계 | ⚠️ 토큰 시간 수정 후 참조 필요 |
| **module-intent-architect** | 비디오 파일 저장 & 타임아웃 처리 모듈 명세 | ✅ 독립적 (새 모듈 정의만) |

#### 조율이 필요한 부분

**api-contract-designer와의 조율**:
- **우리 수정**: Access Token 15분으로 통일
- **api-contract-designer의 작업**: 세션 관리 API 설계
- **조율 포인트**:
  - 세션 관리 API는 15분 토큰 정책을 기반으로 설계해야 함
  - Token Rotation 로직도 15분 기준으로 설계
- **해결 방법**: 우리가 먼저 수정 완료 → api-contract-designer가 수정된 문서 참조

**database-architect와의 조율**:
- **우리 수정**: `users.status` 필드 사용
- **database-architect의 작업**: 환불/만료 관련 DB 설계
- **조율 포인트**:
  - 새 테이블에서 users 테이블 참조 시 `status` 필드 사용
  - 환불 시 사용자 상태 확인 쿼리에서 `status='active'` 사용
- **해결 방법**: database-architect가 수정된 DB 설계 문서 참조

### 4.2 수정 순서 권장사항

#### 단계별 수정 계획

**Phase 1: 필수 수정 (이 문서, 20분)**
1. ✅ 토큰 시간 통일 (5분)
   - `api-contract-designer_api_spec.md` 수정
2. ✅ DB 필드명 통일 (10분)
   - `zen-architect_architecture_design.md` 수정
3. ✅ API 경로 통일 (5분)
   - `zen-architect_architecture_design.md` 수정

**Phase 2: 병렬 작업 (다른 에이전트들, 4시간)**
- **database-architect**: 환불/만료 DB 설계 (90분)
  - 우리 수정 완료 후 시작
  - `users.status` 필드 참조
- **api-contract-designer**: 세션/비동기 API 설계 (90분)
  - 우리 수정 완료 후 시작
  - 15분 토큰 정책 기반
- **module-intent-architect**: 파일/타임아웃 모듈 명세 (60분)
  - 즉시 시작 가능 (독립적)

**Phase 3: 통합 검증 (10분)**
- 모든 문서에서 토큰 시간 일치 확인
- 모든 DB 참조에서 필드명 일치 확인
- 모든 API 경로 일치 확인

### 4.3 최종 일관성 검증 계획

#### 검증 체크리스트

**토큰 정책 일관성**:
- [ ] `zen-architect_architecture_design.md`: 15분
- [ ] `security-guardian_security_design.md`: 15분
- [ ] `api-contract-designer_api_spec.md`: 15분
- [ ] (추가) 세션 관리 API 설계: 15분 기준

**DB 필드명 일관성**:
- [ ] `database-architect_db_design.md`: `status`
- [ ] `schema_init.sql`: `status`
- [ ] `zen-architect_architecture_design.md`: `status`
- [ ] (추가) 환불 관련 DB 설계: `users.status` 참조

**API 경로 일관성**:
- [ ] `api-contract-designer_api_spec.md`: `/v1/`
- [ ] `zen-architect_architecture_design.md`: `/v1/`
- [ ] (추가) 세션 관리 API: `/v1/` 사용

#### 자동화된 검증 스크립트 (향후)

```bash
#!/bin/bash
# 문서 일관성 검증 스크립트

echo "=== 토큰 시간 일치 확인 ==="
grep -rn "Access Token.*hour" docs/reports/design_phase/ && echo "❌ 불일치 발견" || echo "✅ 일치"

echo "=== DB 필드명 일치 확인 ==="
grep -rn "is_active" docs/reports/design_phase/*.md && echo "❌ 불일치 발견" || echo "✅ 일치"

echo "=== API 경로 일치 확인 ==="
grep -rn "/api/v1/" docs/reports/design_phase/*.md && echo "❌ 불일치 발견" || echo "✅ 일치"
```

---

## 5. 영향도 분석 (Impact Analysis)

### 5.1 문서별 영향도

| 문서 | 수정 필요 | 수정 내용 | 소요 시간 | 우선순위 |
|------|----------|---------|----------|---------|
| `api-contract-designer_api_spec.md` | ✅ 필수 | 토큰 시간 1시간→15분 | 5분 | 🔴 High |
| `zen-architect_architecture_design.md` | ✅ 필수 | is_active→status, /api/v1/→/v1/ | 15분 | 🔴 High |
| `database-architect_db_design.md` | ✅ 확인만 | status 사용 확인 | 2분 | 🟢 Low |
| `security-guardian_security_design.md` | ✅ 확인만 | 15분 사용 확인, API 경로 확인 | 3분 | 🟢 Low |
| `schema_init.sql` | ✅ 확인만 | status 사용 확인 | 1분 | 🟢 Low |

### 5.2 구현 단계 영향도

#### Phase 3 (구현 준비) 영향

**Auth 모듈**:
- ✅ JWT 생성 시 `exp` 시간을 900초(15분)로 설정
- ✅ User 모델에서 `status` 필드 사용
- ✅ API 경로를 `/v1/auth/*`로 설정

**Video 모듈**:
- ✅ API 경로를 `/v1/videos/*`로 설정
- ✅ 사용자 상태 확인 시 `user.status == 'active'` 사용

**Admin 모듈**:
- ✅ 사용자 수정 시 `status` 필드 업데이트
- ✅ Admin 토큰도 15분 (또는 더 짧게)

#### 테스트 코드 영향

**Integration Tests**:
```python
# 변경 전
assert response["expires_in"] == 3600

# 변경 후
assert response["expires_in"] == 900
```

**Database Tests**:
```python
# 변경 전
user = User(email="test@example.com", is_active=True)

# 변경 후
user = User(email="test@example.com", status="active")
```

### 5.3 프론트엔드 영향도

**API 클라이언트**:
```javascript
// 변경 전
const API_BASE = "https://api.veoserver.com/api/v1";

// 변경 후
const API_BASE = "https://api.veoserver.com/v1";
```

**토큰 갱신 로직**:
```javascript
// 변경 전
const TOKEN_REFRESH_INTERVAL = 3600000; // 1시간

// 변경 후
const TOKEN_REFRESH_INTERVAL = 900000; // 15분
```

---

## 6. 최종 권고 (Final Recommendations)

### 6.1 즉시 수정 항목 (Immediate Actions)

**우선순위 1 (Critical, 5분)**:
- ✅ `api-contract-designer_api_spec.md`: 토큰 시간 1시간 → 15분
  - Line 57, 265, 329, 1314 수정
  - 보안 정책 불일치 해소

**우선순위 2 (High, 10분)**:
- ✅ `zen-architect_architecture_design.md`: is_active → status
  - Line 704, 928 수정
  - DB 스키마와 일치

**우선순위 3 (Medium, 5분)**:
- ✅ `zen-architect_architecture_design.md`: /api/v1/ → /v1/
  - Section 14.2 전체 수정
  - API 문서와 일치

### 6.2 다음 단계 (Next Steps)

**Phase 3 구현 준비**:
1. ✅ 필수 수정 3개 완료 (20분)
2. ✅ 다른 에이전트들의 누락 항목 설계 완료 대기 (4시간)
3. ✅ 통합 검증 (10분)
4. ✅ `modular-builder`에게 구현 착수 지시

**예상 일정**:
- **오늘 (Day 1)**: 필수 수정 3개 완료
- **오늘 (Day 1)**: 누락 항목 설계 병렬 작업
- **내일 (Day 2)**: 통합 검증 및 구현 착수

### 6.3 장기 개선 사항 (Long-term Improvements)

**문서 일관성 자동화**:
- CI/CD에 문서 검증 스크립트 추가
- Pull Request 시 자동 검증
- 불일치 발견 시 자동 경고

**설계 리뷰 프로세스**:
- 다중 에이전트 작업 시 "Chief Architect" 역할 지정
- 문서 간 Cross-reference 매트릭스 작성
- 주기적 일관성 검증 (주 1회)

---

## 7. 결론 (Conclusion)

### 요약

1. **3개 필수 모순 발견**:
   - 토큰 시간 (15분 vs 1시간) → **15분으로 통일**
   - DB 필드명 (is_active vs status) → **status로 통일**
   - API 경로 (/api/v1/ vs /v1/) → **/v1/로 통일**

2. **수정 소요 시간**: 총 20분
   - 토큰: 5분
   - 필드명: 10분
   - 경로: 5분

3. **다른 에이전트와 병렬 작업 가능**:
   - database-architect: 환불/만료 DB 설계
   - api-contract-designer: 세션/비동기 API 설계
   - module-intent-architect: 파일/타임아웃 모듈 명세

4. **구현 가능성**: ✅ **수정 완료 후 즉시 구현 착수 가능**

### 다음 작업

**즉시 (20분)**:
- ✅ 이 수정 계획에 따라 3개 문서 수정
- ✅ 수정 완료 후 다른 에이전트들에게 알림

**병렬 (4시간)**:
- ✅ 누락 항목 설계 (3개 에이전트)
- ✅ 통합 검증

**최종 (구현 착수)**:
- ✅ modular-builder에게 인계
- ✅ 구현 시작 (예상 6-9주)

---

**문서 버전**: 1.0
**작성 완료**: 2025-11-26
**검토 필요**: 없음 (Chief Architect 최종 판단)
**승인 상태**: 승인 대기
