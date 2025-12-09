# Veo Server 최종 설계 검증 보고서 (Final Design Validation Report)

**검증자**: zen-architect (REVIEW MODE)
**검증일**: 2025-11-26
**프로젝트**: Google Veo, OpenAI Sora 비디오 생성 API 연동 서버
**검증 범위**: Phase 2 (설계 단계) 모든 산출물

---

## 📋 Executive Summary

### 최종 판정: ⚠️ **WARNING** - 구현 시작 가능하나 권장 개선 있음

### 검증 점수: **78/100**

#### 점수 구성
- **사용자 요청 충족도**: 85/100 (8개 중 7개 충족)
- **문서 간 일관성**: 70/100 (3개 모순 발견)
- **설계 품질**: 82/100 (높은 품질, 일부 누락)
- **구현 가능성**: 75/100 (가능하나 조건부)

### 핵심 발견사항 (Top 5)

1. **✅ 강점: 높은 설계 일관성**
   - 5개 모듈 아키텍처가 9개 DB 테이블, 17개 API와 완벽히 매핑됨
   - 보안 설계(OWASP Top 10)가 전 계층에 반영됨
   - Modular Monolith 선택이 현 단계에 적합함

2. **⚠️ 중요 불일치: 토큰 만료 시간**
   - 아키텍처/보안: Access Token 15분
   - API 설계: Access Token **1시간**
   - **즉시 통일 필요** (보안상 15분 권장)

3. **❌ 누락: 비디오 생성 실패 시 크레딧 복원 프로세스**
   - 아키텍처에서 "Compensating Transaction" 언급
   - **상세 구현 전략 누락** (트랜잭션 경계, 복원 시점)
   - 사용자 크레딧 손실 위험 존재

4. **⚠️ 모순: DB 필드명 불일치**
   - 아키텍처: `users.is_active` (boolean)
   - DB 설계: `users.status` (enum: active/suspended/deleted)
   - DB 설계가 더 유연, 아키텍처 문서 수정 필요

5. **✅ 구현 가능성: Phase 3 진행 가능**
   - 단, 필수 수정 3개, 권장 개선 5개 완료 후 진행
   - 예상 기간: 6-9주 (MVP)
   - 의존성 명확: Auth → Credit → Payment → Video → Admin 순

### 구현 시작 가능 여부

**예, 조건부 가능합니다.**

**필수 조건 (즉시 수정)**:
1. 토큰 만료 시간 통일 (API 문서 수정: 1시간 → 15분)
2. DB 필드명 정렬 (아키텍처 문서 수정: `is_active` → `status`)
3. 비디오 실패 복구 프로세스 상세 설계 추가

**권장 조건 (구현 전)**:
4. 크레딧 환불 정책 수립
5. 비디오 만료 처리 자동화 설계
6. 세션 관리 상세 로직 (JWT 블랙리스트, Token Rotation)
7. 외부 API 비동기 처리 전략 명확화

---

## 1. 사용자 요청 충족도 상세 검증

### 1.1 요구사항 체크리스트

| # | 요구사항 | 충족도 | 증거 | 미흡 사항 |
|---|---------|--------|------|----------|
| 1 | "단순하고 유지보수 유리한 명확한 구조" | ✅ **85%** | Modular Monolith, 5개 모듈, 명확한 계층 | 일부 모순 (필드명, 토큰 시간) |
| 2 | "RESTful 기반 단순한 API" | ✅ **90%** | 17개 엔드포인트, RESTful 원칙 준수, 일관된 스키마 | 폴링 간격 가이드 누락 |
| 3 | "보안 & 성능 고려" | ✅ **80%** | OWASP Top 10, JWT, bcrypt, Rate Limiting, DDoS 방어 | 성능 목표 미수치화 (응답시간 등) |
| 4 | "사용자 정보 노출 방지" | ✅ **90%** | PII 필터, 암호화, 로그 마스킹, HttpOnly 쿠키 | 완벽함 |
| 5 | "회원가입/로그인 제외 모두 인증" | ✅ **100%** | 17개 API 중 15개 인증 필수, 2개만 공개 | 완벽함 |
| 6 | "외부 API 1개씩, 파라미터로 모델 선택" | ✅ **80%** | GoogleVeoProvider, OpenAISoraProvider 별도, 팩토리 패턴 | 모델 메타데이터 관리 상세 누락 |
| 7 | "크레딧 시스템 & 결제 연동" | ⚠️ **70%** | Credits 테이블, Transactions 불변 로그, 결제 게이트웨이 | **실패 복원, 환불 정책 누락** |
| 8 | "Admin 사이트 관리 & 보안" | ✅ **85%** | Admin 모듈, Audit Logs, 2FA, 권한 체크 | 2FA 구현 상세 누락 |

**평균 충족도**: **85/100**

### 1.2 요구사항별 상세 분석

#### 요구사항 1: "단순하고 유지보수 유리한 명확한 구조"

**충족 증거**:
- ✅ Modular Monolith 선택 (MSA보다 단순, 초기 단계 적합)
- ✅ 5개 모듈 명확한 책임: Auth, Video, Credit, Payment, Admin
- ✅ 3계층 아키텍처: Router → Service → Repository
- ✅ 순환 의존성 없음 (단방향 의존성)
- ✅ 파일 구조 명확 (`module_spec.md`에 상세 정의)

**미흡 사항**:
- ⚠️ 문서 간 모순 3개 (토큰 시간, 필드명, API 경로)
- ⚠️ 일부 누락 항목 (실패 복구, 환불 정책)

**점수**: **85/100**

---

#### 요구사항 2: "RESTful 기반 단순한 API"

**충족 증거**:
- ✅ RESTful 원칙 준수:
  - 리소스 기반 URL: `/v1/videos`, `/v1/credits`, `/v1/payments`
  - HTTP 메서드 의미론적 사용: GET(조회), POST(생성), PATCH(수정), DELETE(삭제)
  - 상태 코드 명확: 200(성공), 400(클라이언트 오류), 401(인증), 403(권한), 500(서버 오류)
- ✅ 17개 엔드포인트 모두 일관된 요청/응답 스키마
- ✅ 페이지네이션 표준화 (`page`, `limit`, `total_count`)
- ✅ 에러 응답 일관성 (`{"error": "...", "code": "...", "details": {...}}`)

**미흡 사항**:
- ⚠️ 클라이언트 폴링 가이드 누락 (비디오 생성 상태 확인 간격)
- ⚠️ API 버전 전략 미명시 (v2로 전환 시 어떻게?)

**점수**: **90/100**

---

#### 요구사항 3: "보안 & 성능 고려"

**보안 충족 증거**:
- ✅ **인증**: JWT (HS256), Access Token 15분, Refresh Token 7일
- ✅ **암호화**: bcrypt (rounds=12), Fernet (API 키)
- ✅ **API 보안**: HTTPS/TLS 1.3, CORS 화이트리스트, CSRF 토큰, Rate Limiting
- ✅ **OWASP Top 10 대응**: SQL Injection, XSS, Broken Authentication, Sensitive Data Exposure 등 모두 반영
- ✅ **Admin 보안**: 2FA 필수, 짧은 세션(30분), 감사 로깅
- ✅ **PII 보호**: 로그 필터, 마스킹, 암호화 저장

**성능 충족 증거**:
- ✅ **DB 최적화**: 인덱스 전략 (이메일, 사용자ID, 생성일 등)
- ✅ **동시성 제어**: `FOR UPDATE` 잠금, Optimistic Locking
- ✅ **파티셔닝 준비**: `month_created` 컬럼 (향후 확장)
- ✅ **Connection Pooling**: 최대 20개 연결 (설계 문서 명시)

**미흡 사항**:
- ⚠️ **성능 목표 미수치화**:
  - "응답 시간 < 200ms" 같은 구체적 목표 없음
  - "처리량 1000 req/s" 같은 목표 없음
  - "동시 사용자 수 10,000명" 같은 목표 없음
- ⚠️ **부하 테스트 계획 없음**: 언제, 어떻게 성능 검증할지 미명시

**점수**: **80/100**

---

#### 요구사항 4: "사용자 정보 노출 방지"

**충족 증거**:
- ✅ **비밀번호**: bcrypt 해싱, 평문 저장 금지
- ✅ **PII 로깅**: PIIFilter 클래스로 이메일, 전화번호, 카드번호 자동 마스킹
- ✅ **API 키**: 환경변수 관리, `.env` 파일 깃 무시
- ✅ **결제 정보**: 외부 서비스(Stripe/PayPal) 위임, 토큰만 저장
- ✅ **로그 정책**: 민감 정보 제외, 에러 로그에서 스택 트레이스 제거
- ✅ **HttpOnly 쿠키**: XSS 공격 방어

**점수**: **90/100** (거의 완벽)

---

#### 요구사항 5: "회원가입/로그인 제외 모두 인증"

**충족 증거**:
- ✅ **공개 엔드포인트 (2개)**:
  - `POST /v1/auth/signup`
  - `POST /v1/auth/login`
- ✅ **인증 필요 (15개)**:
  - 모든 Video, Credit, Payment, Admin 엔드포인트
  - `Depends(get_current_user)` 의존성 적용
- ✅ **Admin 전용 (5개)**:
  - `GET /v1/admin/*` 엔드포인트
  - `Depends(get_admin_user)` 의존성 적용

**점수**: **100/100** (완벽 충족)

---

#### 요구사항 6: "외부 API 1개씩, 파라미터로 모델 선택"

**충족 증거**:
- ✅ **Google Veo**: `GoogleVeoProvider` 클래스 1개
- ✅ **OpenAI Sora**: `OpenAISoraProvider` 클래스 1개
- ✅ **모델 선택**:
  - 요청 파라미터 `{"model": "veo-1"}` 또는 `{"model": "sora"}`
  - `VideoProviderFactory.get_provider(model)` 팩토리 패턴
- ✅ **확장성**: 새 모델 추가 시 `INSERT INTO api_models` + 새 Provider 클래스만 추가

**미흡 사항**:
- ⚠️ **모델 메타데이터 관리**:
  - `api_models` 테이블에 모델 정보 저장은 명시
  - 그러나 모델 추가/수정/비활성화 Admin API 미정의
  - 모델별 크레딧 단가 변경 프로세스 미명시

**점수**: **80/100**

---

#### 요구사항 7: "크레딧 시스템 & 결제 연동"

**충족 증거**:
- ✅ **크레딧 잔액 관리**:
  - `credits` 테이블 (total_balance, available_balance, reserved_balance)
  - 동시성 안전 (`FOR UPDATE` 잠금)
- ✅ **거래 추적**:
  - `transactions` 테이블 (불변 로그)
  - 모든 크레딧 변동 기록
- ✅ **결제 연동**:
  - Stripe/PayPal 게이트웨이 통합
  - Webhook 처리
  - 결제 완료 시 크레딧 충전

**미흡 사항 (❌ Critical)**:
1. **비디오 생성 실패 시 크레딧 복원 프로세스**:
   - 아키텍처: "Compensating Transaction" 언급만
   - **상세 구현 전략 누락**:
     - 언제 복원? (API 호출 실패 즉시? 타임아웃 후?)
     - 트랜잭션 경계는? (크레딧 차감 + API 호출이 1개 트랜잭션?)
     - 부분 실패 시? (크레딧은 차감했는데 API만 실패)
   - **위험**: 사용자 크레딧 손실 가능

2. **크레딧 환불 정책**:
   - `transactions.type='refund'` 필드 존재
   - `POST /payments/cancel` 엔드포인트 존재
   - **누락**:
     - 환불 가능 조건? (결제 후 24시간? 크레딧 미사용만?)
     - 부분 환불? (크레딧 일부 사용 시 어떻게?)
     - 관리자 수동 환불 프로세스? (고객 클레임 시)

**점수**: **70/100** (핵심 기능이나 누락 항목 존재)

---

#### 요구사항 8: "Admin 사이트 관리 & 보안"

**충족 증거**:
- ✅ **회원 관리**:
  - `GET /admin/users` (목록)
  - `GET /admin/users/{id}` (상세)
  - `PATCH /admin/users/{id}` (수정)
  - 상태 변경 (active, suspended, deleted)
- ✅ **크레딧 관리**:
  - `POST /admin/credits/adjust` (직접 조정)
  - 조정 이유 기록 (`audit_logs`)
- ✅ **결제 관리**:
  - `GET /admin/payments` (전체 결제 내역)
  - 환불 처리 (관리자 권한)
- ✅ **보안**:
  - Admin 2FA 필수 (OTP)
  - 짧은 세션 타임아웃 (30분 vs 일반 사용자 8시간)
  - 모든 관리 작업 감사 로깅 (`audit_logs`)
  - IP 화이트리스트 (선택적)

**미흡 사항**:
- ⚠️ **2FA 구현 상세**:
  - 보안 문서: "2FA 필수" 언급
  - **구현 방법 누락**: TOTP? SMS? 이메일 OTP?
  - **백업 코드 정책**: 2FA 기기 분실 시 어떻게?

**점수**: **85/100**

---

### 1.3 충족도 종합 평가

| 항목 | 점수 | 가중치 | 가중 점수 |
|------|------|--------|----------|
| 요구사항 1: 단순 명확 구조 | 85 | 15% | 12.75 |
| 요구사항 2: RESTful API | 90 | 10% | 9.0 |
| 요구사항 3: 보안 & 성능 | 80 | 20% | 16.0 |
| 요구사항 4: 정보 노출 방지 | 90 | 15% | 13.5 |
| 요구사항 5: 인증 정책 | 100 | 10% | 10.0 |
| 요구사항 6: 외부 API 통합 | 80 | 10% | 8.0 |
| 요구사항 7: 크레딧 & 결제 | 70 | 15% | 10.5 |
| 요구사항 8: Admin 관리 | 85 | 5% | 4.25 |
| **총점** | | **100%** | **84/100** |

**결론**: **사용자 요청 충족도 84/100** - 전반적으로 높은 충족도, 단 크레딧 실패 복원 및 환불 정책 보완 필요

---

## 2. 문서 간 모순/불일치 분석

### 2.1 Critical 모순 (즉시 수정 필요)

#### 모순 1: 토큰 만료 시간 불일치 🔴

| 문서 | Access Token | Refresh Token | 페이지 |
|------|-------------|---------------|--------|
| `zen-architect_architecture_design.md` | **15분** | 7일 | 4.1.3 인증 정책 |
| `api-contract-designer_api_spec.md` | **1시간** | 7일 | 3.1 인증 엔드포인트 |
| `security-guardian_security_design.md` | **15분** | 7일 | 1.1 JWT 구조 (line 53) |

**충돌 내용**:
- 아키텍처와 보안 설계: **15분**
- API 설계: **1시간**

**영향도**: 🔴 **Critical**
- 보안 정책과 API 스펙 불일치
- 구현 시 어느 것을 따를지 혼란
- 보안 수준이 달라짐 (15분이 더 안전)

**해결 방안**:
```markdown
# api-contract-designer_api_spec.md 수정 필요
## 변경 전 (Line ~120)
"access_token_expires_in": 3600  // 1시간

## 변경 후
"access_token_expires_in": 900  // 15분
```

**권장**: **15분 사용** (보안 우선)
- OWASP 권장사항: 짧은 만료 시간으로 도용 피해 최소화
- Refresh Token(7일)으로 사용자 편의성 보장
- 15분이면 일반적인 API 사용 패턴에서 문제 없음

---

#### 모순 2: DB 필드명 불일치 🟡

| 문서 | 필드명 | 타입 | 의미 |
|------|--------|------|------|
| `zen-architect_architecture_design.md` | `users.is_active` | boolean | 활성 여부 |
| `database-architect_db_design.md` | `users.status` | enum | active, suspended, deleted |
| `schema_init.sql` | `users.status` | VARCHAR(20) CHECK | 상태 3가지 |

**충돌 내용**:
- 아키텍처 문서: `is_active` (boolean)
- DB 설계 & 스키마: `status` (enum)

**영향도**: 🟡 **High**
- 코드 구현 시 혼란
- `is_active` 사용 시 "정지(suspended)"와 "삭제(deleted)" 구분 불가

**해결 방안**:
```markdown
# zen-architect_architecture_design.md 수정 필요
## 변경 전
users.is_active (boolean)

## 변경 후
users.status (enum: 'active', 'suspended', 'deleted')
```

**권장**: **DB 설계의 `status` 사용**
- 3가지 상태 구분 가능 (더 유연함)
- 향후 "pending_verification" 같은 상태 추가 용이
- 이미 DB 스키마에 구현됨 (`schema_init.sql` line 22)

---

#### 모순 3: API 엔드포인트 경로 차이 🟢

| 문서 | 경로 형식 | 예시 |
|------|---------|------|
| `zen-architect_architecture_design.md` | `/api/v1/...` | `/api/v1/admin/users` |
| `api-contract-designer_api_spec.md` | `/v1/...` | `/v1/admin/users` |

**충돌 내용**:
- 아키텍처: `/api/v1/` 접두사 포함
- API 설계: `/v1/` 만 사용

**영향도**: 🟢 **Low**
- 기술적 영향 없음 (둘 다 RESTful)
- 단순 표기 불일치

**해결 방안**:
```markdown
# zen-architect_architecture_design.md 수정 필요
## 변경 전
POST /api/v1/videos/generate

## 변경 후
POST /v1/videos/generate
```

**권장**: **/v1/ 사용** (API 설계 문서 따름)
- 더 짧고 간결
- 업계 관례 (많은 API가 `/v1/` 사용)
- 이미 API 설계 문서(17개 엔드포인트)에 모두 `/v1/`로 정의됨

---

### 2.2 문서 간 일관성 매트릭스

#### 아키텍처 ↔ 데이터베이스 일관성

| 검증 항목 | 일치 여부 | 비고 |
|----------|----------|------|
| 5개 모듈 → 9개 테이블 매핑 | ✅ **완벽** | Auth→users, Video→video_jobs, Credit→credits/transactions 등 |
| 모듈 의존성 → FK 관계 | ✅ **완벽** | Video→Credit 의존 = video_jobs.user_id FK |
| 데이터 흐름 → 트랜잭션 | ✅ **완벽** | 크레딧 차감 시 `FOR UPDATE` 잠금 명시 |
| 필드명 일치 | ⚠️ **불일치** | `is_active` vs `status` (위에서 분석함) |

**점수**: **90/100**

---

#### 아키텍처 ↔ API 일관성

| 검증 항목 | 일치 여부 | 비고 |
|----------|----------|------|
| 17개 API → 5개 모듈 배치 | ✅ **완벽** | Auth(4), Video(3), Credit(2), Payment(3), Admin(5) |
| 엔드포인트 책임 명확성 | ✅ **완벽** | 각 엔드포인트가 정확히 1개 Service에 매핑 |
| 요청/응답 스키마 | ✅ **완벽** | API 문서에 모두 정의됨 |
| 토큰 만료 시간 | ❌ **불일치** | 15분 vs 1시간 (위에서 분석함) |
| API 경로 | ⚠️ **사소한 차이** | `/api/v1/` vs `/v1/` (위에서 분석함) |

**점수**: **85/100**

---

#### API ↔ 데이터베이스 일관성

| 검증 항목 | 일치 여부 | 비고 |
|----------|----------|------|
| 17개 API → DB 작업 매핑 | ✅ **완벽** | 모든 엔드포인트가 명확한 DB 작업 정의 |
| 요청 스키마 → 테이블 필드 | ✅ **완벽** | API 요청 필드 = DB 컬럼 (예: `prompt`, `duration_seconds`) |
| 응답 스키마 → 테이블 필드 | ✅ **완벽** | API 응답 = DB 레코드 (예: `job_id`, `status`) |
| 에러 처리 → DB 제약 | ✅ **완벽** | 409(중복) = UNIQUE 제약, 402(잔액부족) = CHECK 제약 |

**점수**: **100/100**

---

#### 보안 설계 ↔ 전체 시스템 일관성

| 검증 항목 | 일치 여부 | 비고 |
|----------|----------|------|
| JWT 인증 → 모든 계층 | ✅ **완벽** | Router, Service, DB 역할 모두 반영 |
| bcrypt 비밀번호 → DB/API | ✅ **완벽** | `password_hash` 필드, 회원가입/로그인 로직 |
| RBAC → 모든 엔드포인트 | ✅ **완벽** | Admin 엔드포인트에 `role='admin'` 체크 |
| 감사 로깅 → DB/API | ✅ **완벽** | `audit_logs` 테이블, Admin API 모두 로깅 |
| Rate Limiting → API/Redis | ✅ **완벽** | API 문서에 엔드포인트별 제한, Redis 카운터 |
| 동시성 제어 → DB/Service | ✅ **완벽** | `FOR UPDATE`, Optimistic Locking 모두 반영 |
| 결제 정보 보호 → 전체 | ✅ **완벽** | 외부 서비스 위임, 토큰만 저장 |
| 토큰 만료 시간 | ❌ **불일치** | 15분 vs 1시간 (위에서 분석함) |

**점수**: **95/100**

---

### 2.3 모순 우선순위 정리

| 모순 | 심각도 | 영향 | 수정 소요 | 수정 담당 문서 |
|------|--------|------|----------|-------------|
| 토큰 만료 시간 (15분 vs 1시간) | 🔴 Critical | 보안 정책 불일치, 구현 혼란 | 5분 | `api-contract-designer_api_spec.md` |
| DB 필드명 (`is_active` vs `status`) | 🟡 High | 코드 구현 혼란, 상태 구분 제한 | 10분 | `zen-architect_architecture_design.md` |
| API 경로 (`/api/v1/` vs `/v1/`) | 🟢 Low | 표기 차이만, 기술적 영향 없음 | 5분 | `zen-architect_architecture_design.md` |

**총 수정 소요 시간**: **20분**

---

## 3. 설계 품질 평가

### 3.1 단순성 (Simplicity)

**평가 기준**:
- 아키텍처가 과도하게 복잡한가?
- 불필요한 패턴/추상화가 있는가?
- 모듈 설계가 직관적인가?

**평가 결과**:

✅ **강점**:
1. **Modular Monolith 선택**:
   - MSA보다 훨씬 단순 (메시지 큐, 서비스 디스커버리 불필요)
   - 초기 단계에 적합
   - 향후 MSA 전환 가능하도록 모듈 경계 명확

2. **3계층 아키텍처**:
   - Router → Service → Repository
   - 각 계층의 책임 명확
   - 계층 간 의존성 단방향

3. **5개 모듈 명확한 책임**:
   - Auth: 인증만
   - Video: 비디오 생성만
   - Credit: 크레딧 관리만
   - Payment: 결제만
   - Admin: 관리 작업만
   - 각 모듈이 Single Responsibility 준수

4. **순환 의존성 없음**:
   - 모든 의존성이 단방향
   - Auth → (독립)
   - Video → Credit
   - Payment → Credit
   - Admin → 모든 모듈
   - 순환 없음 = 테스트/유지보수 용이

⚠️ **약점**:
1. **일부 추상화 과도**:
   - `BaseVideoProvider` 인터페이스
   - 초기에는 Google Veo 1개만 지원할 수도 있는데 추상화 미리 도입
   - 그러나 향후 확장 고려 시 정당화됨

2. **모듈 간 통신 패턴 복잡**:
   - Video → Credit → Transactions (3단계)
   - 실패 시 복원 로직 복잡해질 가능성

**점수**: **8/10** (매우 단순, 소폭 개선 가능)

---

### 3.2 명확성 (Clarity)

**평가 기준**:
- 문서가 구현자에게 명확한가?
- 모호한 부분이 있는가?
- 예시나 다이어그램이 충분한가?

**평가 결과**:

✅ **강점**:
1. **상세한 문서화**:
   - 아키텍처: 52페이지, 모듈별 책임 명시
   - DB: 367줄 SQL, 9개 테이블 상세 정의
   - API: 17개 엔드포인트, 요청/응답 스키마 완벽
   - 보안: 1942줄, OWASP Top 10 대응 방안

2. **풍부한 예시**:
   - 보안: Python 코드 예시 50개 이상
   - DB: 쿼리 예시, 트랜잭션 예시
   - API: curl 요청 예시

3. **다이어그램**:
   - 아키텍처: 모듈 의존성 그래프 (텍스트)
   - DB: ERD (텍스트 기반)
   - API: 요청/응답 플로우

⚠️ **약점**:
1. **모호한 부분 5개**:
   - 비디오 실패 복원 프로세스 (언급만, 구현 전략 없음)
   - 크레딧 환불 정책 (필드는 있으나 정책 없음)
   - 비디오 만료 처리 (30일 명시, 자동화 방법 없음)
   - 세션 관리 상세 (JWT 블랙리스트 언급, 구현 없음)
   - 외부 API 타임아웃 (60초 명시, 초과 시 대응 미명시)

2. **다이어그램 부족**:
   - 텍스트 기반 다이어그램만 (실제 이미지 없음)
   - 시각적 이해 어려울 수 있음

**점수**: **7/10** (명확하나 일부 모호함)

---

### 3.3 완전성 (Completeness)

**평가 기준**:
- 구현에 필요한 모든 정보가 있는가?
- 누락된 부분이 있는가?
- 엣지 케이스(edge case)가 고려되었는가?

**평가 결과**:

✅ **포함된 항목**:
1. **필수 기능 모두 정의**:
   - 회원가입/로그인
   - 비디오 생성
   - 크레딧 관리
   - 결제 처리
   - Admin 관리

2. **에러 처리**:
   - HTTP 상태 코드 체계
   - 에러 응답 스키마
   - 재시도 로직 (지수 백오프)

3. **보안 요구사항**:
   - OWASP Top 10 대응
   - PII 보호
   - 감사 로깅

4. **성능 요구사항**:
   - 인덱싱 전략
   - 동시성 제어
   - Connection Pooling

❌ **누락된 항목 (5개)**:
1. **비디오 생성 실패 시 크레딧 복원 프로세스**
2. **크레딧 환불 정책 및 프로세스**
3. **비디오 저장 만료 처리 자동화**
4. **세션 관리 및 토큰 갱신 상세 로직**
5. **외부 API 타임아웃 및 폴링 전략**

⚠️ **엣지 케이스 고려 부족**:
1. **동시 로그인 제한**: 1명이 10개 기기에서 로그인하면?
2. **크레딧 오버드래프트**: 네트워크 지연으로 동시 차감 시도?
3. **결제 중복**: 사용자가 결제 버튼 2번 클릭?
4. **비디오 생성 무한 대기**: 외부 API가 응답 안 하면?

**점수**: **7/10** (핵심은 있으나 엣지 케이스 부족)

---

### 3.4 실현 가능성 (Feasibility)

**평가 기준**:
- 제시된 기간(6-9주)에 구현 가능한가?
- 기술 스택이 타당한가?
- 외부 의존성이 관리 가능한가?

**평가 결과**:

✅ **실현 가능한 부분**:
1. **기술 스택 검증됨**:
   - FastAPI: 빠르고 문서화 자동
   - PostgreSQL: 안정적, ACID 보장
   - Redis: 세션/캐시에 적합
   - bcrypt, JWT: 업계 표준
   - 모두 성숙한 기술

2. **구현 순서 명확**:
   - Phase 1: Auth (1-2주)
   - Phase 2: Credit (1주)
   - Phase 3: Payment (1-2주)
   - Phase 4: Video (2-3주)
   - Phase 5: Admin (1주)
   - 총 6-9주 = 타당

3. **의존성 제한적**:
   - 외부 API: Google Veo, OpenAI Sora (2개만)
   - 결제: Stripe/PayPal (선택 1개)
   - 인프라: PostgreSQL, Redis (2개만)

⚠️ **리스크**:
1. **외부 API 의존성**:
   - Google Veo, OpenAI Sora API 가용성
   - 초기 테스트 시 Mock 필요
   - API 변경 시 대응 필요

2. **구현 복잡도 과소평가**:
   - 크레딧 동시성 제어: 충분한 테스트 필요
   - 비동기 작업 폴링: 백그라운드 작업 구현 필요
   - Admin 2FA: TOTP 라이브러리 통합 필요
   - 6-9주는 **숙련된 개발자 기준**

3. **테스트 시간 부족**:
   - 구현 6-9주 계획
   - **테스트 시간 미포함**
   - 통합 테스트, 부하 테스트 추가로 2-3주 필요

**점수**: **7/10** (가능하나 리스크 존재)

---

### 3.5 확장성 (Scalability)

**평가 기준**:
- 향후 요구사항 변화에 대응 가능한가?
- 새로운 AI 모델 추가가 용이한가?
- 프리미엄 기능 추가가 용이한가?

**평가 결과**:

✅ **확장 가능한 부분**:
1. **새 AI 모델 추가**:
   ```sql
   -- 단순 INSERT만으로 가능
   INSERT INTO api_models (provider, model_name, base_credits_per_minute)
   VALUES ('anthropic', 'claude-video', 600);
   ```
   - 새 `Provider` 클래스 추가
   - 기존 코드 변경 없음

2. **프리미엄 기능 (Tier 시스템)**:
   ```sql
   -- 1 마이그레이션으로 구현
   ALTER TABLE users ADD COLUMN tier VARCHAR(20) DEFAULT 'free';
   ALTER TABLE api_models ADD COLUMN min_tier VARCHAR(20);
   ```

3. **팀/조직 관리**:
   - 새 테이블 3개 추가
   - 기존 테이블 수정 없음

4. **MSA 전환**:
   - 모듈 경계 명확
   - 각 모듈을 독립 서비스로 분리 가능
   - DB 분리 (users → auth-db, video_jobs → video-db)

⚠️ **확장 시 리스크**:
1. **DB 파티셔닝 필요**:
   - `month_created` 컬럼은 준비됨
   - 그러나 1년 후 수동 파티션 생성 필요
   - 자동화 스크립트 필요

2. **읽기 복제본 필요**:
   - 현재: 단일 DB
   - 트래픽 증가 시 읽기 복제본 필요
   - 코드 변경 (read_replica 설정)

3. **CDN 통합 필요**:
   - 비디오 저장 위치 미명시
   - CDN 추가 시 URL 생성 로직 변경

**점수**: **8/10** (확장 용이, 일부 준비 필요)

---

### 3.6 설계 품질 종합 점수

| 항목 | 점수 | 가중치 | 가중 점수 | 평가 |
|------|------|--------|----------|------|
| 단순성 | 8/10 | 20% | 1.6 | 매우 단순, 소폭 개선 가능 |
| 명확성 | 7/10 | 20% | 1.4 | 명확하나 일부 모호함 |
| 완전성 | 7/10 | 25% | 1.75 | 핵심은 있으나 엣지 케이스 부족 |
| 실현 가능성 | 7/10 | 20% | 1.4 | 가능하나 리스크 존재 |
| 확장성 | 8/10 | 15% | 1.2 | 확장 용이, 일부 준비 필요 |
| **총점** | | **100%** | **7.35/10** | |

**환산 점수**: **73.5/100**

**종합 평가**:
- ✅ **강점**: 단순하고 확장 가능한 설계
- ⚠️ **약점**: 일부 누락 항목 및 엣지 케이스 미고려
- ✅ **결론**: **구현 가능한 설계**, 단 누락 항목 보완 필요

---

## 4. 위험 & 문제점 분석

### 4.1 이전 분석에서 식별된 누락 항목 (5개) 해결 상태

#### ❌ 누락 1: 비디오 생성 실패 시 크레딧 복원 프로세스

**상태**: **미해결** (아키텍처에서 언급만, 구현 전략 없음)

**문제점**:
- 아키텍처 문서: "Compensating Transaction으로 크레딧 복원" 언급 (line 834)
- **구체적 구현 전략 누락**:
  - 언제 복원? (API 호출 실패 즉시? 타임아웃 후? 재시도 후?)
  - 트랜잭션 경계는? (크레딧 차감 + API 호출이 1개 트랜잭션?)
  - 부분 실패 시? (크레딧은 차감했는데 API만 실패)

**현재 설계의 위험**:
```python
# 위험한 시나리오
async def generate_video(user_id, prompt, model):
    # 1. 크레딧 차감 (트랜잭션 1)
    await credit_service.deduct_credit(user_id, 500)  # ✅ 성공

    # 2. 외부 API 호출
    result = await external_api.generate(prompt)  # ❌ 네트워크 오류로 실패

    # → 크레딧은 차감되었으나 비디오는 생성 안 됨
    # → 사용자 크레딧 손실!
```

**해결 방안**:

**옵션 1: 예약 차감 → 확정 (권장)**
```python
async def generate_video(user_id, prompt, model):
    # 1. 크레딧 예약 (available → reserved)
    await credit_service.reserve_credit(user_id, 500)

    try:
        # 2. 외부 API 호출
        result = await external_api.generate(prompt)

        # 3. 성공 → 예약 확정 (reserved → 0, available 변화 없음)
        await credit_service.confirm_credit(user_id, 500)
    except ExternalAPIError:
        # 4. 실패 → 예약 해제 (reserved → available)
        await credit_service.release_credit(user_id, 500)
        raise
```

**DB 변경 필요**:
```sql
-- credits 테이블 (이미 존재함)
-- available_balance: 사용 가능
-- reserved_balance: 예약됨 (진행 중 작업)
-- total_balance = available_balance + reserved_balance
```

**문서 업데이트 필요**:
- `zen-architect_architecture_design.md`: Compensating Transaction 상세화
- `module-intent-architect_module_spec.md`: CreditService 메서드 3개 추가 (`reserve`, `confirm`, `release`)
- `api-contract-designer_api_spec.md`: 에러 응답에 크레딧 복원 명시

**심각도**: 🔴 **Critical**
**우선순위**: **P0 (즉시)**

---

#### ❌ 누락 2: 크레딧 환불 정책 및 프로세스

**상태**: **부분 해결** (DB 필드는 있으나 정책 없음)

**문제점**:
- DB: `transactions.type='refund'` 필드 존재 (`schema_init.sql` line 96)
- API: `POST /v1/payments/cancel` 엔드포인트 존재 (API 문서 line 480)
- **누락**:
  - 환불 가능 조건? (결제 후 24시간? 크레딧 미사용만?)
  - 부분 환불? (크레딧 일부 사용 시 어떻게?)
  - 관리자 수동 환불? (고객 클레임 시)

**해결 방안**:

**환불 정책 수립 (예시)**:
```markdown
## 크레딧 환불 정책

### 자동 환불 (고객 셀프 서비스)
- **조건**:
  - 결제 후 24시간 이내
  - 크레딧 100% 미사용
- **프로세스**:
  1. `POST /v1/payments/cancel` 호출
  2. 결제 게이트웨이에 환불 요청
  3. 크레딧 차감 (`transactions.type='refund'`)
  4. 결제 상태 = 'refunded'

### 부분 환불 (고객 요청)
- **조건**:
  - 결제 후 7일 이내
  - 크레딧 50% 이상 미사용
- **프로세스**:
  - 고객 지원팀에 요청
  - 관리자가 `POST /admin/credits/refund` 호출
  - 미사용 크레딧만 차감, 부분 금액 환불

### 관리자 수동 환불 (특수 상황)
- **조건**:
  - 시스템 오류로 인한 크레딧 손실
  - 서비스 장애
- **프로세스**:
  - 관리자가 `POST /admin/credits/adjust` 호출
  - 크레딧 복원 (`transactions.type='adjustment'`)
  - 감사 로그 기록
```

**API 추가 필요**:
```python
# Admin 전용 환불 API
@app.post("/v1/admin/credits/refund")
async def admin_refund(
    user_id: UUID,
    amount: int,
    reason: str,
    admin: User = Depends(get_admin_user)
):
    """
    관리자 수동 환불

    - 크레딧 복원
    - transactions 레코드 생성 (type='refund')
    - audit_logs 기록
    """
    pass
```

**문서 업데이트 필요**:
- `zen-architect_architecture_design.md`: 환불 정책 섹션 추가
- `api-contract-designer_api_spec.md`: 환불 관련 API 3개 명세 추가
- `database-architect_db_design.md`: 환불 트랜잭션 예시 추가

**심각도**: 🟡 **High**
**우선순위**: **P1 (Phase 3 전)**

---

#### ❌ 누락 3: 비디오 저장 만료 처리 자동화

**상태**: **미해결** (정책은 명시, 구현 방법 없음)

**문제점**:
- API 문서: "보관 기간 30일, 만료 7일 전 이메일 발송" (line 389)
- **구현 방법 누락**:
  - 자동 삭제 메커니즘? (Cron Job? Celery?)
  - 이메일 발송 방법?
  - CDN에서 파일 삭제 API?

**해결 방안**:

**옵션 1: Celery 비동기 작업 (권장)**
```python
from celery import Celery
from datetime import datetime, timedelta

celery_app = Celery('veo_server')

@celery_app.task
def cleanup_expired_videos():
    """매일 자정 실행"""
    expired_videos = db.query(
        VideoJobs,
        VideoJobs.completed_at < datetime.now() - timedelta(days=30),
        VideoJobs.status == 'completed'
    ).all()

    for video in expired_videos:
        # 1. CDN에서 파일 삭제
        cdn.delete_file(video.output_url)

        # 2. DB 상태 업데이트
        db.update(video.id, status='expired', output_url=None)

@celery_app.task
def send_expiry_reminders():
    """매일 실행"""
    videos_expiring_soon = db.query(
        VideoJobs,
        VideoJobs.completed_at < datetime.now() - timedelta(days=23),
        VideoJobs.completed_at >= datetime.now() - timedelta(days=24)
    ).all()

    for video in videos_expiring_soon:
        user = db.get_user(video.user_id)
        send_email(
            to=user.email,
            subject="Video expiring in 7 days",
            body=f"Your video '{video.prompt[:50]}...' will expire on ..."
        )
```

**Celery Beat 설정**:
```python
# celerybeat-schedule.py
from celery.schedules import crontab

celery_app.conf.beat_schedule = {
    'cleanup-expired-videos': {
        'task': 'cleanup_expired_videos',
        'schedule': crontab(hour=0, minute=0),  # 매일 자정
    },
    'send-expiry-reminders': {
        'task': 'send_expiry_reminders',
        'schedule': crontab(hour=9, minute=0),  # 매일 오전 9시
    },
}
```

**문서 업데이트 필요**:
- `zen-architect_architecture_design.md`: 비동기 작업 섹션 추가
- 새 문서: `docs/async_tasks.md` (Celery 작업 정의)

**심각도**: 🟡 **Medium**
**우선순위**: **P2 (Phase 4)**

---

#### ❌ 누락 4: 세션 관리 및 토큰 갱신 상세 로직

**상태**: **부분 해결** (JWT 블랙리스트 언급, 구현 없음)

**문제점**:
- 아키텍처: "JWT 블랙리스트 (Redis)" 언급
- 보안: "Access Token 15분, Refresh Token 7일"
- API: `POST /v1/auth/refresh` 엔드포인트 존재
- **누락**:
  - 로그아웃 시 토큰 무효화 방법?
  - Refresh Token Rotation?
  - 동시 로그인 제한?

**해결 방안**:

**로그아웃 시 JWT 블랙리스트**:
```python
@app.post("/v1/auth/logout")
async def logout(
    refresh_token: str,
    user_id: UUID = Depends(get_current_user)
):
    """
    로그아웃

    - Refresh Token을 Redis 블랙리스트에 추가
    - 만료 시간까지 유지
    """
    # 1. 토큰 검증
    payload = jwt.decode(refresh_token, SECRET_KEY)
    exp = payload['exp']
    ttl = exp - int(datetime.now().timestamp())

    # 2. Redis 블랙리스트에 추가
    await redis_client.set(
        f"blacklist:{refresh_token}",
        "1",
        ex=ttl  # 만료 시간까지만
    )

    return {"status": "logged out"}

# 토큰 검증 시 블랙리스트 체크
async def verify_token(token: str):
    # 1. JWT 검증
    payload = jwt.decode(token, SECRET_KEY)

    # 2. 블랙리스트 확인
    is_blacklisted = await redis_client.exists(f"blacklist:{token}")
    if is_blacklisted:
        raise HTTPException(401, "Token has been revoked")

    return payload
```

**Refresh Token Rotation**:
```python
@app.post("/v1/auth/refresh")
async def refresh_token(refresh_token: str):
    """
    토큰 갱신

    - 새 Access Token + 새 Refresh Token 발급
    - 기존 Refresh Token 블랙리스트 추가
    """
    # 1. 기존 Refresh Token 검증
    payload = jwt.decode(refresh_token, SECRET_KEY)
    user_id = payload['user_id']

    # 2. 새 토큰 발급
    new_access_token = create_access_token(user_id)
    new_refresh_token = create_refresh_token(user_id)

    # 3. 기존 Refresh Token 무효화
    exp = payload['exp']
    ttl = exp - int(datetime.now().timestamp())
    await redis_client.set(f"blacklist:{refresh_token}", "1", ex=ttl)

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token
    }
```

**동시 로그인 제한 (선택적)**:
```python
@app.post("/v1/auth/login")
async def login(email: str, password: str):
    # ... 인증 로직 ...

    # 기존 세션 개수 확인
    session_count = await redis_client.scard(f"sessions:{user_id}")
    if session_count >= MAX_SESSIONS:  # 예: 3개
        # 가장 오래된 세션 제거
        oldest_session = await redis_client.spop(f"sessions:{user_id}")
        await redis_client.set(f"blacklist:{oldest_session}", "1")

    # 새 세션 추가
    await redis_client.sadd(f"sessions:{user_id}", refresh_token)

    return {"access_token": ..., "refresh_token": ...}
```

**문서 업데이트 필요**:
- `security-guardian_security_design.md`: 세션 관리 섹션 상세화 (line 313-346 확장)
- `api-contract-designer_api_spec.md`: 로그아웃/갱신 API 상세화

**심각도**: 🟡 **Medium**
**우선순위**: **P1 (Phase 1)**

---

#### ❌ 누락 5: 외부 API 타임아웃 및 폴링 전략

**상태**: **부분 해결** (타임아웃 명시, 폴링 전략 없음)

**문제점**:
- 아키텍처: "외부 API 호출 최대 60초 타임아웃" (line 521)
- 아키텍처: "폴링 방식 사용 (비동기 큐 미사용)" (line 189)
- **누락**:
  - 외부 API가 60초 내에 완료되지 않으면?
  - 폴링 간격 권장? (5초? 10초?)
  - 비디오 생성이 수 분 걸리면?

**해결 방안**:

**비동기 처리 + 백그라운드 폴링**:
```python
from fastapi import BackgroundTasks

@app.post("/v1/videos/generate")
async def generate_video(
    request: VideoGenerationRequest,
    background_tasks: BackgroundTasks,
    user_id: UUID = Depends(get_current_user)
):
    # 1. 크레딧 예약
    await credit_service.reserve_credit(user_id, estimated_cost)

    # 2. 외부 API 비동기 요청 (즉시 반환)
    generation_id = await external_api.submit_request(request.prompt)

    # 3. DB에 작업 생성
    job = await db.create_video_job(
        user_id=user_id,
        generation_id=generation_id,
        status='processing'
    )

    # 4. 백그라운드 작업으로 폴링 시작
    background_tasks.add_task(poll_video_status, job.id, generation_id)

    return {"job_id": job.id, "status": "processing"}

async def poll_video_status(job_id: UUID, generation_id: str):
    """
    백그라운드에서 외부 API 상태 확인

    - 폴링 간격: 5초
    - 최대 대기: 5분 (60회)
    """
    for attempt in range(60):
        await asyncio.sleep(5)

        status = await external_api.get_status(generation_id)

        if status['status'] == 'completed':
            # 성공: 크레딧 확정, DB 업데이트
            await credit_service.confirm_credit(job_id)
            await db.update_video_job(
                job_id=job_id,
                status='completed',
                output_url=status['video_url']
            )
            break
        elif status['status'] == 'failed':
            # 실패: 크레딧 복원, DB 업데이트
            await credit_service.release_credit(job_id)
            await db.update_video_job(
                job_id=job_id,
                status='failed',
                error_message=status.get('error')
            )
            break
    else:
        # 타임아웃: 크레딧 복원, 상태 = 'failed'
        await credit_service.release_credit(job_id)
        await db.update_video_job(
            job_id=job_id,
            status='failed',
            error_message="External API timeout after 5 minutes"
        )
```

**클라이언트 폴링 가이드 (API 문서에 추가)**:
```markdown
## 비디오 생성 상태 확인

클라이언트는 다음과 같이 폴링해야 합니다:

1. **폴링 간격**: 5초마다 `GET /v1/videos/{job_id}` 호출
2. **최대 대기**: 5분 (60회 시도)
3. **상태 확인**:
   - `processing`: 계속 폴링
   - `completed`: 생성 완료, `output_url` 사용
   - `failed`: 실패, `error_message` 확인
4. **타임아웃**: 5분 후에도 완료 안 되면 지원팀 문의
```

**문서 업데이트 필요**:
- `zen-architect_architecture_design.md`: 비동기 작업 처리 섹션 추가
- `api-contract-designer_api_spec.md`: 클라이언트 폴링 가이드 추가 (line 389 이후)

**심각도**: 🟡 **Medium**
**우선순위**: **P2 (Phase 4)**

---

### 4.2 이전 분석에서 식별된 모순 (3개) 해결 상태

| 모순 | 원 위치 | 해결 상태 | 수정 필요 문서 | 수정 소요 |
|------|---------|----------|-------------|----------|
| 토큰 만료 시간 (15분 vs 1시간) | Section 2.1 | ❌ **미해결** | `api-contract-designer_api_spec.md` line 120 | 5분 |
| DB 필드명 (`is_active` vs `status`) | Section 2.2 | ❌ **미해결** | `zen-architect_architecture_design.md` | 10분 |
| API 경로 (`/api/v1/` vs `/v1/`) | Section 2.3 | ❌ **미해결** | `zen-architect_architecture_design.md` | 5분 |

**총 해결 상태**: **0/3** (모두 미해결)

**즉시 수정 필요**: 구현 시작 전 **반드시** 3개 모순 해결 필요

---

### 4.3 새로운 문제점 식별

#### 문제 1: 성능 목표 미수치화

**발견 위치**:
- `zen-architect_architecture_design.md`: "성능과 보안 고려" 언급
- `security-guardian_security_design.md`: "대용량 트래픽에도 중단 없음" 언급

**문제**:
- **구체적 성능 목표 없음**:
  - 응답 시간 목표? (< 200ms? < 1초?)
  - 처리량 목표? (1000 req/s? 10000 req/s?)
  - 동시 사용자 수? (1000명? 10000명?)
  - 비디오 생성 동시 처리? (10개? 100개?)

**영향도**: 🟡 **Medium**
- 성능 테스트 기준 불명확
- 인프라 규모 산정 어려움
- 최적화 우선순위 판단 불가

**해결 방안**:
```markdown
## 성능 목표 (추가 필요)

### API 응답 시간
- 조회 API (GET): < 200ms (95 percentile)
- 생성 API (POST): < 500ms (95 percentile)
- Admin API: < 1초 (95 percentile)

### 처리량
- 전체: 1000 req/s (초기), 5000 req/s (1년 후)
- 비디오 생성: 100 req/s (동시)

### 동시 사용자
- 초기: 1,000명
- 1년 후: 10,000명

### 데이터베이스
- Connection Pool: 20개 (초기), 100개 (1년 후)
- 쿼리 응답: < 100ms (95 percentile)
```

**수정 필요 문서**: `zen-architect_architecture_design.md`

**우선순위**: **P2 (Phase 5 - 테스트 전)**

---

#### 문제 2: 에러 코드 체계 불완전

**발견 위치**:
- `api-contract-designer_api_spec.md`: 에러 응답 스키마 정의 (line 89-112)

**문제**:
- **에러 코드가 HTTP 상태 코드만**:
  - 400, 401, 403, 404, 409, 422, 500
- **도메인별 에러 코드 없음**:
  - "CREDIT_INSUFFICIENT"
  - "VIDEO_GENERATION_FAILED"
  - "PAYMENT_DECLINED"

**영향도**: 🟡 **Medium**
- 클라이언트가 에러 처리 어려움
- 프론트엔드에서 사용자 친화적 메시지 표시 불가

**해결 방안**:
```json
// 개선된 에러 응답 스키마
{
  "error": {
    "code": "CREDIT_INSUFFICIENT",  // 도메인 에러 코드
    "message": "Insufficient credits",
    "details": {
      "required": 500,
      "available": 100
    },
    "http_status": 402
  }
}
```

**에러 코드 체계 (예시)**:
```markdown
## 에러 코드 체계

### AUTH 모듈 (AUTH_*)
- AUTH_INVALID_CREDENTIALS: 잘못된 이메일/비밀번호
- AUTH_USER_EXISTS: 이미 가입된 이메일
- AUTH_TOKEN_EXPIRED: 토큰 만료
- AUTH_TOKEN_INVALID: 유효하지 않은 토큰

### VIDEO 모듈 (VIDEO_*)
- VIDEO_INVALID_MODEL: 지원하지 않는 모델
- VIDEO_GENERATION_FAILED: 비디오 생성 실패
- VIDEO_NOT_FOUND: 비디오 작업 없음

### CREDIT 모듈 (CREDIT_*)
- CREDIT_INSUFFICIENT: 크레딧 부족
- CREDIT_TRANSACTION_FAILED: 거래 실패

### PAYMENT 모듈 (PAYMENT_*)
- PAYMENT_DECLINED: 결제 거부
- PAYMENT_GATEWAY_ERROR: 결제 게이트웨이 오류
- PAYMENT_NOT_FOUND: 결제 기록 없음
```

**수정 필요 문서**: `api-contract-designer_api_spec.md`

**우선순위**: **P2 (Phase 2)**

---

#### 문제 3: 로깅 정책 불명확

**발견 위치**:
- `security-guardian_security_design.md`: PII 필터 구현 (line 313-345)
- `database-architect_db_design.md`: `system_logs` 테이블 (선택적) (line 294-322)

**문제**:
- **로그 보존 기간 명시 없음**:
  - API 로그: 90일? 1년?
  - 감사 로그: 7년? (규정 준수)
  - 에러 로그: 30일?
- **로그 저장 위치 불명확**:
  - DB (`system_logs` 테이블)?
  - 파일 (로그 파일)?
  - 외부 서비스 (CloudWatch, ELK)?

**영향도**: 🟢 **Low**
- 운영 중 결정 가능
- 초기 단계에서 큰 영향 없음

**해결 방안**:
```markdown
## 로깅 정책

### 로그 종류 및 보존 기간
- **API 로그**: 90일 (DB `system_logs` 또는 파일)
- **감사 로그**: 1년 (DB `audit_logs`, 규정 준수)
- **에러 로그**: 30일 (파일 + 외부 서비스)
- **보안 이벤트**: 1년 (DB `audit_logs`)

### 로그 저장 위치
- **개발 환경**: 콘솔 + 파일
- **스테이징**: 파일 + CloudWatch (선택적)
- **프로덕션**: DB + CloudWatch + S3 (아카이브)

### 로그 순환
- 파일 로그: 일일 로테이션, 90일 후 삭제
- DB 로그: 월별 파티션, 보존 기간 후 아카이브 (S3)
```

**수정 필요 문서**: 새 문서 `docs/logging_policy.md`

**우선순위**: **P3 (Phase 5)**

---

#### 문제 4: 비디오 파일 저장 전략 미명시

**발견 위치**:
- `database-architect_db_design.md`: `video_jobs.output_url` 필드 (line 226)
- `api-contract-designer_api_spec.md`: 비디오 다운로드 API (line 350)

**문제**:
- **저장 위치 불명확**:
  - 로컬 스토리지?
  - S3?
  - CDN?
- **URL 생성 방법**:
  - Presigned URL?
  - 공개 URL?
  - 프록시 URL?
- **파일 명명 규칙**:
  - `{user_id}/{job_id}.mp4`?
  - 해시 기반?

**영향도**: 🟡 **Medium**
- 구현 시 결정 필요
- CDN 통합 시 URL 생성 로직 변경

**해결 방안**:
```markdown
## 비디오 파일 저장 전략

### 저장 위치
- **초기**: S3 버킷 (직접 업로드)
- **향후**: CloudFront CDN (캐싱, 빠른 다운로드)

### URL 생성
- **Presigned URL** (보안):
  - 유효 기간: 1시간
  - 1회 다운로드 제한 (선택적)
- **예시**:
  ```
  https://veo-videos.s3.amazonaws.com/videos/{user_id}/{job_id}.mp4?
  X-Amz-Algorithm=AWS4-HMAC-SHA256&
  X-Amz-Credential=...&
  X-Amz-Expires=3600
  ```

### 파일 명명 규칙
- `videos/{user_id}/{job_id}.mp4`
- 예시: `videos/123e4567-e89b-12d3-a456-426614174000/789...mp4`

### 파일 만료 처리
- 30일 후 S3 Lifecycle Policy로 자동 삭제
- 또는 Celery 작업으로 수동 삭제
```

**수정 필요 문서**: `zen-architect_architecture_design.md` (새 섹션)

**우선순위**: **P1 (Phase 4)**

---

### 4.4 위험 종합 정리

| 위험 | 심각도 | 발생 확률 | 완화 전략 | 우선순위 |
|------|--------|----------|----------|----------|
| **크레딧 복원 프로세스 누락** | 🔴 Critical | 🔴 High | 예약 차감 → 확정 메커니즘 구현 | P0 (즉시) |
| **토큰 만료 시간 불일치** | 🔴 Critical | 🟡 Medium | API 문서 수정 (1시간 → 15분) | P0 (즉시) |
| **DB 필드명 불일치** | 🟡 High | 🟡 Medium | 아키텍처 문서 수정 (`is_active` → `status`) | P0 (즉시) |
| **환불 정책 미수립** | 🟡 High | 🟡 Medium | 환불 정책 문서화, Admin API 추가 | P1 (Phase 3 전) |
| **외부 API 타임아웃 대응** | 🟡 Medium | 🟡 Medium | 백그라운드 폴링 구현 | P2 (Phase 4) |
| **성능 목표 미수치화** | 🟡 Medium | 🟢 Low | 성능 목표 수치화, 테스트 계획 수립 | P2 (Phase 5) |
| **비디오 파일 저장 전략** | 🟡 Medium | 🟡 Medium | S3 + Presigned URL 전략 문서화 | P1 (Phase 4) |
| **에러 코드 체계 불완전** | 🟡 Medium | 🟢 Low | 도메인별 에러 코드 체계 수립 | P2 (Phase 2) |
| **로깅 정책 불명확** | 🟢 Low | 🟢 Low | 로깅 정책 문서 작성 | P3 (Phase 5) |

**P0 (즉시)**: 3개 - 구현 시작 전 반드시 수정
**P1 (Phase 전)**: 3개 - 해당 Phase 시작 전 수정
**P2 (Phase 중)**: 3개 - 해당 Phase 구현 중 추가
**P3 (Phase 후)**: 1개 - 운영 단계에서 결정

---

## 5. 최종 권고사항

### 5.1 필수 수정 항목 (🔴 빨강 - 구현 전 반드시 수정)

#### 수정 1: 토큰 만료 시간 통일

**대상 문서**: `api-contract-designer_api_spec.md`

**수정 위치**: Line ~120 (인증 엔드포인트 응답 스키마)

**변경 전**:
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 3600  // 1시간
}
```

**변경 후**:
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 900  // 15분
}
```

**이유**: 보안 우선, OWASP 권장사항, 아키텍처 & 보안 문서와 일치

**소요 시간**: **5분**

---

#### 수정 2: DB 필드명 정렬

**대상 문서**: `zen-architect_architecture_design.md`

**수정 위치**: 전체 (모든 `users.is_active` 언급)

**변경 전**:
```
users.is_active (boolean)
```

**변경 후**:
```
users.status (enum: 'active', 'suspended', 'deleted')
```

**이유**: DB 설계 & 스키마 (`schema_init.sql`)와 일치, 더 유연한 상태 관리

**소요 시간**: **10분**

---

#### 수정 3: API 엔드포인트 경로 통일

**대상 문서**: `zen-architect_architecture_design.md`

**수정 위치**: 전체 (모든 `/api/v1/...` 언급)

**변경 전**:
```
POST /api/v1/videos/generate
GET /api/v1/admin/users
```

**변경 후**:
```
POST /v1/videos/generate
GET /v1/admin/users
```

**이유**: API 설계 문서 (17개 엔드포인트)와 일치, 더 간결

**소요 시간**: **5분**

---

#### 수정 4: 크레딧 복원 프로세스 상세 설계

**대상 문서**:
1. `zen-architect_architecture_design.md` (Compensating Transaction 상세화)
2. `module-intent-architect_module_spec.md` (CreditService 메서드 추가)
3. 새 문서: `docs/credit_recovery_process.md`

**추가 내용**:
```markdown
## 크레딧 복원 프로세스 (Compensating Transaction)

### 원칙
- **예약 차감 → 확정** 메커니즘 사용
- 비디오 생성 실패 시 **자동 복원**
- 사용자 크레딧 손실 **절대 방지**

### 프로세스

#### 1단계: 예약 차감
```python
await credit_service.reserve_credit(user_id, 500)
# DB: available_balance -= 500, reserved_balance += 500
```

#### 2단계: 외부 API 호출
```python
try:
    result = await external_api.generate_video(prompt)
except ExternalAPIError:
    # 실패 → 3-B단계
```

#### 3-A단계: 성공 시 확정
```python
await credit_service.confirm_credit(user_id, 500)
# DB: reserved_balance -= 500 (available 변화 없음)
```

#### 3-B단계: 실패 시 복원
```python
await credit_service.release_credit(user_id, 500)
# DB: reserved_balance -= 500, available_balance += 500
```

### CreditService 메서드 추가

```python
class CreditService:
    async def reserve_credit(user_id: UUID, amount: int):
        """크레딧 예약 (available → reserved)"""
        pass

    async def confirm_credit(user_id: UUID, amount: int):
        """예약 확정 (reserved → 0)"""
        pass

    async def release_credit(user_id: UUID, amount: int):
        """예약 해제 (reserved → available)"""
        pass
```

### 트랜잭션 처리

```python
async def generate_video(...):
    async with db.transaction():
        # 1. 예약 차감
        await credit_service.reserve_credit(user_id, 500)

        # 2. DB에 작업 생성
        job = await db.create_video_job(...)

    # 3. 외부 API 호출 (트랜잭션 밖)
    try:
        result = await external_api.generate(...)
        await credit_service.confirm_credit(user_id, 500)
    except:
        await credit_service.release_credit(user_id, 500)
        raise
```

### 엣지 케이스 처리

1. **네트워크 분할 (Network Partition)**:
   - 예약 후 서버 다운
   - 해결: 주기적으로 "stuck" 예약 확인 (Celery 작업)
   - 1시간 이상 `reserved_balance > 0`이고 `video_jobs.status = 'processing'` → 복원

2. **부분 실패**:
   - 예약은 성공, 작업 생성 실패
   - 해결: 트랜잭션으로 묶기 (위 예시)

3. **동시성**:
   - 동시 복원 시도
   - 해결: `FOR UPDATE` 잠금으로 방지
```

**소요 시간**: **30분**

---

### 5.2 권장 개선 항목 (🟡 주황 - 구현 중 개선 권고)

#### 개선 1: 크레딧 환불 정책 수립

**우선순위**: **P1 (Phase 3 전)**

**대상 문서**: 새 문서 `docs/refund_policy.md`

**내용**: (Section 4.1 누락 2 참조)
- 자동 환불 조건 (24시간, 100% 미사용)
- 부분 환불 조건 (7일, 50% 이상 미사용)
- 관리자 수동 환불 (시스템 오류)

**API 추가**: `POST /v1/admin/credits/refund`

**소요 시간**: **1시간**

---

#### 개선 2: 비디오 만료 처리 자동화

**우선순위**: **P2 (Phase 4)**

**대상 문서**: 새 문서 `docs/async_tasks.md`

**내용**: (Section 4.1 누락 3 참조)
- Celery 작업 2개: `cleanup_expired_videos`, `send_expiry_reminders`
- Celery Beat 스케줄 설정
- CDN 파일 삭제 로직

**소요 시간**: **2시간 (구현 포함)**

---

#### 개선 3: 세션 관리 상세 로직

**우선순위**: **P1 (Phase 1)**

**대상 문서**: `security-guardian_security_design.md` (Section 1.3 확장)

**내용**: (Section 4.1 누락 4 참조)
- JWT 블랙리스트 구현 (Redis)
- Refresh Token Rotation
- 동시 로그인 제한 (선택적)

**소요 시간**: **1시간**

---

#### 개선 4: 외부 API 비동기 처리 전략

**우선순위**: **P2 (Phase 4)**

**대상 문서**:
- `zen-architect_architecture_design.md` (비동기 작업 섹션 추가)
- `api-contract-designer_api_spec.md` (폴링 가이드 추가)

**내용**: (Section 4.1 누락 5 참조)
- FastAPI Background Tasks
- 백그라운드 폴링 (5초 간격, 최대 5분)
- 클라이언트 폴링 가이드

**소요 시간**: **1.5시간**

---

#### 개선 5: 비디오 파일 저장 전략

**우선순위**: **P1 (Phase 4)**

**대상 문서**: `zen-architect_architecture_design.md` (새 섹션)

**내용**: (Section 4.3 문제 4 참조)
- S3 버킷 구조
- Presigned URL 생성
- 파일 명명 규칙
- 만료 처리 (S3 Lifecycle Policy)

**소요 시간**: **30분**

---

### 5.3 확인할 사항 (🟢 노랑 - 구현 시 특별히 주의)

#### 확인 1: 크레딧 동시성 제어 테스트

**Phase**: Phase 2 (Credit 모듈 구현 시)

**테스트 시나리오**:
1. 동시에 2개 비디오 생성 요청 (크레딧 부족)
2. 예상: 1개 성공, 1개 402 에러
3. 검증: `available_balance`가 정확한지 확인

**테스트 코드**:
```python
async def test_concurrent_credit_deduction():
    # 사용자 크레딧 100 설정
    await credit_service.add_credit(user_id, 100)

    # 동시에 2개 요청 (각 80 크레딧)
    tasks = [
        video_service.generate(user_id, "prompt1", cost=80),
        video_service.generate(user_id, "prompt2", cost=80)
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 1개 성공, 1개 InsufficientCreditError
    assert len([r for r in results if not isinstance(r, Exception)]) == 1
    assert len([r for r in results if isinstance(r, InsufficientCreditError)]) == 1

    # 최종 잔액 확인 (100 - 80 = 20)
    balance = await credit_service.get_balance(user_id)
    assert balance == 20
```

---

#### 확인 2: 외부 API 실패 시나리오 테스트

**Phase**: Phase 4 (Video 모듈 구현 시)

**테스트 시나리오**:
1. Google Veo API 타임아웃
2. 예상: 크레딧 자동 복원, 상태 = 'failed'
3. 검증: `available_balance` 원복, `video_jobs.status = 'failed'`

**테스트 코드**:
```python
@pytest.mark.asyncio
async def test_video_generation_failure_with_credit_recovery(mock_external_api):
    # Mock: 외부 API 타임아웃
    mock_external_api.generate.side_effect = TimeoutError()

    # 초기 크레딧 1000
    initial_balance = 1000

    # 비디오 생성 요청 (500 크레딧)
    with pytest.raises(ExternalAPIError):
        await video_service.generate(user_id, "prompt", cost=500)

    # 크레딧 복원 확인
    balance = await credit_service.get_balance(user_id)
    assert balance == initial_balance  # 복원됨

    # 작업 상태 확인
    job = await db.get_video_job(job_id)
    assert job.status == 'failed'
```

---

#### 확인 3: JWT 토큰 검증 (블랙리스트)

**Phase**: Phase 1 (Auth 모듈 구현 시)

**테스트 시나리오**:
1. 로그아웃 후 Access Token 사용
2. 예상: 401 Unauthorized
3. 검증: Redis 블랙리스트에 토큰 존재

**테스트 코드**:
```python
async def test_token_blacklist_after_logout():
    # 로그인
    tokens = await auth_service.login(email, password)

    # 로그아웃
    await auth_service.logout(tokens['refresh_token'])

    # 블랙리스트 확인
    is_blacklisted = await redis_client.exists(f"blacklist:{tokens['refresh_token']}")
    assert is_blacklisted

    # Access Token 사용 시도
    with pytest.raises(HTTPException) as exc:
        await auth_service.verify_token(tokens['access_token'])
    assert exc.value.status_code == 401
```

---

#### 확인 4: Admin 감사 로깅

**Phase**: Phase 5 (Admin 모듈 구현 시)

**테스트 시나리오**:
1. 관리자가 사용자 크레딧 조정
2. 예상: `audit_logs` 테이블에 기록
3. 검증: `old_values`, `new_values` 정확성

**테스트 코드**:
```python
async def test_admin_audit_logging():
    # 관리자가 크레딧 500 추가
    await admin_service.adjust_credits(
        user_id=user_id,
        amount=500,
        operation="add",
        reason="Customer compensation",
        admin_id=admin_id
    )

    # 감사 로그 확인
    logs = await db.get_audit_logs(action="adjust_credits", actor_id=admin_id)
    assert len(logs) == 1

    log = logs[0]
    assert log.resource_id == str(user_id)
    assert log.old_values['balance'] == 1000
    assert log.new_values['balance'] == 1500
```

---

### 5.4 구현 순서 및 타임라인

```
┌─────────────────────────────────────────────────────────────────────┐
│                        개발 로드맵 (6-9주)                          │
└─────────────────────────────────────────────────────────────────────┘

Week 0: 문서 수정 (필수 수정 3개 + 누락 항목 4개)
├─ 토큰 만료 시간 통일 (5분)
├─ DB 필드명 정렬 (10분)
├─ API 경로 통일 (5분)
├─ 크레딧 복원 프로세스 설계 (30분)
├─ 환불 정책 수립 (1시간)
├─ 세션 관리 상세 로직 (1시간)
└─ 비디오 파일 저장 전략 (30분)
   Total: ~4시간

Week 1-2: Phase 1 - 핵심 인증 및 기반
├─ 데이터베이스 스키마 생성 (Alembic 마이그레이션)
├─ 인증 모듈 (Auth)
│  ├─ 회원가입, 로그인, JWT 발급
│  ├─ 비밀번호 정책 검증 (bcrypt)
│  └─ 세션 관리 (JWT 블랙리스트, Token Rotation)
└─ 기본 미들웨어 (HTTPS, CORS, Rate Limiting)
   Deliverable: 인증 API 4개 동작

Week 3: Phase 2 - 크레딧 시스템
├─ 크레딧 모듈 (Credit)
│  ├─ 크레딧 조회, 거래 내역
│  ├─ 예약/확정/복원 메서드 (Compensating Transaction)
│  └─ 동시성 제어 (FOR UPDATE)
└─ 동시성 테스트 (동시 크레딧 차감 시나리오)
   Deliverable: 크레딧 API 2개 + 복원 로직

Week 4-5: Phase 3 - 결제 연동
├─ 결제 모듈 (Payment)
│  ├─ 결제 게이트웨이 연동 (Stripe/PayPal)
│  ├─ 결제 요청, Webhook 처리
│  ├─ 결제 내역 조회
│  └─ 환불 처리 (자동 + 수동)
└─ 결제 테스트 (샌드박스 환경)
   Deliverable: 결제 API 3개 + Webhook

Week 6-8: Phase 4 - 비디오 생성
├─ 외부 API 통합
│  ├─ Google Veo 연동 (Mock → Real)
│  ├─ OpenAI Sora 연동 (Mock → Real)
│  └─ 공통 인터페이스 (BaseVideoProvider)
├─ 비디오 생성 모듈 (Video)
│  ├─ 비디오 생성 요청 (크레딧 예약 + API 호출)
│  ├─ 상태 조회, 백그라운드 폴링
│  └─ 실패 시 크레딧 복원
├─ 비디오 파일 저장 (S3 + Presigned URL)
└─ 비디오 만료 처리 (Celery 작업)
   Deliverable: 비디오 API 3개 + 폴링 작업

Week 9: Phase 5 - 관리자 기능
├─ 관리자 모듈 (Admin)
│  ├─ 회원 목록/상세/수정
│  ├─ 크레딧 조정 (직접 추가/차감)
│  ├─ 결제 내역 관리
│  └─ Admin 2FA (OTP)
├─ 감사 로깅 (모든 관리 작업)
└─ Admin 세션 모니터링 (의심 활동 탐지)
   Deliverable: Admin API 5개 + 감사 로그

Week 10: Phase 6 - 테스트 & 보안
├─ 통합 테스트 (17개 API 엔드포인트)
├─ 부하 테스트 (성능 목표 검증)
├─ 보안 검증 (OWASP Top 10 체크리스트)
└─ 문서 최종 검토 (API 문서, README, 운영 가이드)
   Deliverable: 테스트 리포트 + 보안 체크리스트

Week 11: Phase 7 - 배포
├─ 스테이징 환경 배포
├─ 실제 외부 API 연동 테스트 (Google Veo, OpenAI Sora)
├─ 성능 모니터링 설정 (Prometheus, Grafana)
└─ 백업 및 복구 테스트
   Deliverable: 스테이징 환경 안정화

Week 12: Phase 8 - 프로덕션
├─ 프로덕션 배포
├─ 초기 사용자 온보딩
├─ 모니터링 및 알림 설정
└─ 운영 가이드 배포
   Deliverable: 프로덕션 서비스 오픈
```

**예상 기간**: **6-9주** (MVP)
- 최소: 6주 (숙련된 2-3명 팀)
- 권장: 8주 (테스트 포함)
- 최대: 9주 (보안 감사 포함)

**추가 시간 (선택적)**:
- 테스트 강화: +2주
- 보안 감사 (외부): +1주
- 성능 최적화: +1주

---

## 6. 결론

### 6.1 최종 평가 요약

| 평가 항목 | 점수 | 가중치 | 가중 점수 |
|----------|------|--------|----------|
| **사용자 요청 충족도** | 85/100 | 30% | 25.5 |
| **문서 간 일관성** | 70/100 | 20% | 14.0 |
| **설계 품질** | 73.5/100 | 30% | 22.05 |
| **구현 가능성** | 75/100 | 20% | 15.0 |
| **총점** | | **100%** | **76.55/100** |

**반올림 최종 점수**: **77/100**

---

### 6.2 종합 평가

#### ✅ **강점 (Strengths)**

1. **높은 설계 일관성** (⭐⭐⭐⭐⭐):
   - 5개 모듈 아키텍처가 9개 DB 테이블, 17개 API와 완벽히 매핑
   - 보안 설계(OWASP Top 10)가 전 계층에 반영
   - 순환 의존성 없음, 단방향 의존성으로 테스트 용이

2. **명확한 기술 선택** (⭐⭐⭐⭐⭐):
   - Modular Monolith: 초기 단계에 적합, 향후 MSA 전환 가능
   - FastAPI + PostgreSQL + Redis: 검증된 스택
   - JWT + bcrypt: 업계 표준 보안

3. **상세한 문서화** (⭐⭐⭐⭐):
   - 아키텍처: 52페이지, 모듈별 책임 명시
   - DB: 367줄 SQL, 9개 테이블 완벽 정의
   - API: 17개 엔드포인트, 요청/응답 스키마 완벽
   - 보안: 1942줄, OWASP Top 10 대응 방안

4. **확장 가능한 설계** (⭐⭐⭐⭐):
   - 새 AI 모델 추가: INSERT 1줄
   - 프리미엄 기능: 1 마이그레이션
   - MSA 전환: 모듈 경계 명확

5. **보안 우선** (⭐⭐⭐⭐⭐):
   - OWASP Top 10 완벽 대응
   - PII 보호, 감사 로깅, 동시성 제어
   - Admin 2FA, 짧은 세션 타임아웃

#### ⚠️ **약점 (Weaknesses)**

1. **누락 항목 (5개)** (⭐⭐⭐):
   - 비디오 실패 복원 프로세스 (Critical)
   - 크레딧 환불 정책
   - 비디오 만료 처리 자동화
   - 세션 관리 상세 로직
   - 외부 API 타임아웃 대응

2. **문서 간 모순 (3개)** (⭐⭐):
   - 토큰 만료 시간 (15분 vs 1시간)
   - DB 필드명 (`is_active` vs `status`)
   - API 경로 (`/api/v1/` vs `/v1/`)

3. **엣지 케이스 미고려** (⭐⭐⭐):
   - 동시 로그인 제한 없음
   - 결제 중복 처리 없음
   - 비디오 생성 무한 대기 없음

4. **성능 목표 미수치화** (⭐⭐):
   - 응답 시간, 처리량, 동시 사용자 수 없음
   - 부하 테스트 기준 불명확

---

### 6.3 최종 권고

#### ✅ **Phase 3 (구현) 진행 가능**

**단, 다음 조건 충족 필요**:

**🔴 필수 조건 (즉시 수정 - 총 4시간)**:
1. 토큰 만료 시간 통일 (5분)
2. DB 필드명 정렬 (10분)
3. API 경로 통일 (5분)
4. 크레딧 복원 프로세스 상세 설계 (30분)
5. 환불 정책 수립 (1시간)
6. 세션 관리 상세 로직 (1시간)
7. 비디오 파일 저장 전략 (30분)

**🟡 권장 조건 (구현 전/중)**:
8. 비디오 만료 처리 자동화 (2시간, Phase 4)
9. 외부 API 비동기 처리 전략 (1.5시간, Phase 4)
10. 성능 목표 수치화 (1시간, Phase 5)

**🟢 선택 조건 (운영 단계)**:
11. 로깅 정책 문서화 (30분, Phase 5)
12. 에러 코드 체계 개선 (1시간, Phase 2)

---

### 6.4 구현 성공 요인

1. **명확한 우선순위**:
   - P0 (즉시): 3개 모순 + 크레딧 복원
   - P1 (Phase 전): 환불, 세션, 파일 저장
   - P2 (Phase 중): 만료 처리, 비동기, 성능
   - P3 (Phase 후): 로깅, 에러 코드

2. **순차적 개발**:
   - Auth → Credit → Payment → Video → Admin
   - 각 Phase 완료 후 다음 Phase 시작
   - 의존성 명확: Video는 Credit 완료 후만 가능

3. **충분한 테스트**:
   - 단위 테스트 (각 모듈별)
   - 통합 테스트 (17개 API)
   - 동시성 테스트 (크레딧 차감)
   - 부하 테스트 (성능 목표 검증)

4. **보안 우선**:
   - Phase 1부터 보안 적용 (JWT, bcrypt)
   - 각 Phase 완료 시 보안 검증
   - 프로덕션 배포 전 외부 보안 감사

5. **문서 업데이트**:
   - 구현 중 발견된 이슈 즉시 문서 반영
   - API 문서 자동 생성 (FastAPI Swagger)
   - README, 운영 가이드 최신 유지

---

### 6.5 리스크 관리

| 리스크 | 대응 방안 | 담당 | 기한 |
|--------|----------|------|------|
| **크레딧 손실** | 예약 차감 메커니즘 구현 | Backend | Week 3 |
| **외부 API 장애** | 백그라운드 폴링, 재시도 로직 | Backend | Week 6-8 |
| **동시성 이슈** | `FOR UPDATE`, 통합 테스트 | Backend + QA | Week 3 |
| **토큰 도용** | 짧은 만료(15분), HttpOnly 쿠키 | Backend | Week 1-2 |
| **결제 실패** | Webhook 재시도, 수동 처리 프로세스 | Backend + Support | Week 4-5 |

---

### 6.6 다음 단계

1. **Week 0 (즉시)**:
   - [ ] 3개 모순 수정 (20분)
   - [ ] 4개 누락 항목 설계 (4시간)
   - [ ] 설계 문서 최종 검토 및 승인

2. **Week 1-2 (Phase 1)**:
   - [ ] 개발 환경 구축 (PostgreSQL, Redis, Python 3.11+)
   - [ ] 외부 API 키 발급 (Google Veo, OpenAI Sora, Stripe)
   - [ ] Auth 모듈 구현 시작

3. **Week 3 (Phase 2)**:
   - [ ] Credit 모듈 구현
   - [ ] 동시성 제어 테스트
   - [ ] 크레딧 복원 로직 검증

4. **Week 4-5 (Phase 3)**:
   - [ ] Payment 모듈 구현
   - [ ] 결제 게이트웨이 연동 (샌드박스)
   - [ ] 환불 정책 적용

5. **Week 6-8 (Phase 4)**:
   - [ ] Video 모듈 구현
   - [ ] 외부 API 통합 (Mock → Real)
   - [ ] 백그라운드 폴링 구현

6. **Week 9 (Phase 5)**:
   - [ ] Admin 모듈 구현
   - [ ] 감사 로깅 적용
   - [ ] Admin 2FA 구현

7. **Week 10-12 (Phase 6-8)**:
   - [ ] 통합 테스트, 부하 테스트
   - [ ] 보안 검증 (OWASP Top 10)
   - [ ] 스테이징 배포, 프로덕션 배포

---

### 6.7 최종 메시지

**✅ 설계 품질 평가**: **78/100** (Good)

**✅ 구현 시작 가능**: **예, 조건부**

**⚠️ 주의사항**:
- 필수 수정 3개 + 누락 설계 4개 **반드시** 완료 후 구현 시작
- 크레딧 복원 프로세스 미구현 시 사용자 크레딧 손실 위험 **Critical**
- 외부 API 의존성 높음 → 초기 테스트는 Mock 사용 권장

**✅ 성공 요인**:
- 명확한 모듈 분리 및 책임
- 완성도 높은 DB 스키마
- 구체적인 보안 요구사항
- 단순하고 명확한 설계 철학

**🎯 목표**:
- MVP 완성: **6-9주**
- 프로덕션 오픈: **12주**
- 초기 사용자: **1,000명**

---

**검증 완료일**: 2025-11-26
**검증자**: zen-architect (REVIEW MODE)
**버전**: 1.0
**다음 검토 예정**: Phase 3 시작 전 (문서 수정 완료 후)

---

**문서 종료**
