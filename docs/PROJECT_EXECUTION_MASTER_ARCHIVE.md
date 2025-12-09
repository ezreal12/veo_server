# VEO Server - 프로젝트 실행 마스터 아카이브

**문서 버전**: 1.0
**생성 일시**: 2025-12-07
**프로젝트**: Google Veo, OpenAI Sora 비디오 생성 API 서버
**상태**: Phase 6 구현 진행 중 (6/77 파일 완료, 71개 파일 가이드 작성)

---

## 📋 프로젝트 개요

VEO Server는 Google Veo, OpenAI Sora 등 비디오 생성 API를 통합한 RESTful API 서버이다.

**핵심 요구사항**:
- 회원가입/로그인 (JWT 기반)
- 크레딧 기반 서비스 이용
- 결제 연동 (Stripe)
- 비디오 생성 API 연동
- Admin 관리 기능

**아키텍처**: Modular Monolith (FastAPI + PostgreSQL + Redis)

---

## 🔄 전체 작업 흐름

```
Phase 1: 설계 (병렬 4 에이전트)
    ↓
Phase 2: 검증 (병렬 2 에이전트)
    ↓
Phase 3: 계약 명세 (1 에이전트)
    ↓
Phase 4: 종합 검증 (1 에이전트)
    ↓
Phase 5: 보정 (병렬 4 에이전트)
    ↓
Phase 6: 구현 (병렬 3 에이전트) ← 진행 중
```

---

## 📂 Phase 1: 초기 설계 (병렬 4 에이전트)

**목표**: 아키텍처, 데이터베이스, API 계약, 보안 설계 완성

**실행 에이전트**:
- zen-architect (아키텍처)
- database-architect (데이터베이스)
- api-contract-designer (API 설계)
- security-guardian (보안)

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/design_phase/zen-architect_architecture_design.md` (42KB)
  - Modular Monolith 패턴, 4계층 구조, 5개 모듈, 데이터 흐름

- `/home/ubuntu/veo_server/docs/reports/design_phase/database-architect_db_design.md` (30KB)
  - 9개 테이블 스키마, ERD, 동시성 패턴, 인덱스 전략

- `/home/ubuntu/veo_server/docs/reports/design_phase/api-contract-designer_api_spec.md` (32KB)
  - 17개 RESTful 엔드포인트, 요청/응답 스키마, 검증 규칙

- `/home/ubuntu/veo_server/docs/reports/design_phase/security-guardian_security_design.md` (59KB)
  - JWT 구현, bcrypt, RBAC, CORS/CSRF, OWASP Top 10

**산출물 요약**:
- 아키텍처 결정 (Modular Monolith 선택)
- 5개 핵심 모듈 정의 (Auth, Video, Credit, Payment, Admin)
- 9개 데이터베이스 테이블 설계
- 17개 API 엔드포인트 명세
- 보안 전략 (JWT, bcrypt, 레이트 제한)

---

## 📂 Phase 2: 설계 검증 (병렬 2 에이전트)

**목표**: Phase 1 설계의 일관성 검증, 모듈 명세 생성

**실행 에이전트**:
- analysis-engine (설계 분석)
- module-intent-architect (모듈 명세)

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/design_phase/final_design_validation_report.md` (66KB)
  - 78/100 점수, WARNING 상태
  - 3개 Critical Fix 식별
  - 5개 Missing Feature 식별

- `/home/ubuntu/veo_server/docs/reports/design_phase/module-intent-architect_initial_specification.md` (미생성)

**산출물 요약**:
- 설계 일관성 평가
- 3개 Critical Issue 식별
  1. JWT timeout 불일치 (15분 vs 1시간)
  2. DB field 이름 (is_active vs status)
  3. API path (/api/v1 vs /v1)
- 5개 Missing Feature 식별
  1. Credit 복구 메커니즘
  2. 환불 정책 (30일, 7% 수수료)
  3. 비디오 파일 생명주기 (30일 보관, 7일 전 알림)
  4. Session 관리 (Token rotation, JWT 블랙리스트)
  5. 외부 API 타임아웃 처리

---

## 📂 Phase 3: 계약 명세 작성

**목표**: 공개 계약(Public API Contract)과 구현 가이드 생성

**실행 에이전트**: contract-spec-author

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/contract_spec_author_contract_spec.md` (33KB)
  - 17개 엔드포인트 공개 계약
  - 70+ HTTP 에러 코드 정의
  - 데이터 모델 명세
  - 성능 보증사항

- `/home/ubuntu/veo_server/docs/reports/contract_spec_author_implementation_guide.md` (44KB)
  - 5개 설계 결정 및 근거
  - 7단계 개발 계획
  - 77개 파일 구조
  - 모듈별 구현 패턴

**산출물 요약**:
- 공개 API 계약 정의
- 구현 가이드 (설계 결정, 개발 계획)
- 파일 구조 (app/ 77개 파일)

---

## 📂 Phase 4: 종합 설계 검증

**목표**: 전체 설계 문서의 완성도 및 일관성 최종 평가

**실행 에이전트**: zen-architect (REVIEW 모드)

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/design_phase/zen-architect_correction_plan.md` (20KB)
  - 3개 Critical Fix 분석 및 해결 방안
  - 5개 Missing Feature별 구현 전략

**평가 결과**:
- 점수: 78/100
- 상태: ⚠️ WARNING
- 3개 필수 수정 사항 식별
- 5개 누락 항목 식별
- 즉시 Phase 5 (보정) 진행 권고

---

## 📂 Phase 5: 설계 보정 (병렬 4 에이전트)

**목표**: Phase 4에서 식별된 3개 Critical Fix + 5개 Missing Feature 구현

**실행 에이전트**:
- zen-architect (보정 계획 조율)
- database-architect (데이터베이스 수정)
- api-contract-designer (API 계약 수정)
- module-intent-architect (모듈 명세 강화)

**참고 문서**:

**1. Critical Fix 문서들**:
- `/home/ubuntu/veo_server/docs/reports/design_phase/zen-architect_correction_plan.md` (20KB)
  - JWT timeout: 15분 (OWASP 기준)
  - DB field: users.status (ENUM: ACTIVE, SUSPENDED, DELETED)
  - API path: /v1/ 통일

- `/home/ubuntu/veo_server/docs/reports/implementation_phase/database-architect_corrections_and_enhancements.md` (1,229줄)
  - **Critical Fix 1**: users.status 필드 통일
  - **Missing Item 1**: Credit 복구 (Compensating Transaction)
  - **Missing Item 2**: 환불 정책 (30일, 7% 수수료)
  - RefundRequests, Payments, Transactions 테이블 확장

- `/home/ubuntu/veo_server/docs/reports/design_phase/api-contract-designer_corrections_and_enhancements.md` (45KB)
  - **Critical Fix 2**: Access Token 15분, Refresh Token 7일
  - **Critical Fix 3**: API path /v1/ 통일
  - **Missing Item 4**: Session Management (Token Rotation, JWT Blacklist, Concurrent Sessions)
  - 전체 17개 엔드포인트 경로 통일

- `/home/ubuntu/veo_server/docs/reports/design_phase/module-intent-architect_enhancements.md` (53KB)
  - **Missing Item 3**: 비디오 파일 생명주기 (30일 보관, 7일 전 알림, Celery cleanup)
  - **Missing Item 5**: 외부 API 타임아웃 처리 (5초 초기, 10초 이후, 5분 최대)
  - Two-Phase Commit: RESERVE → API call → CONFIRM/RELEASE

**산출물 요약**:
- 3개 Critical Issue 모두 해결
- 5개 Missing Feature 모두 설계 보완
- 데이터베이스 스키마 최종 확정
- API 계약 최종 정의
- 모듈 명세 완성

---

## 📂 Phase 6: 구현 (병렬 3 에이전트) ← 현재 진행

**목표**: FastAPI 애플리케이션 코드 구현 (77개 파일)

**진행 상태**: 6/77 파일 완료 (토큰 96K/200K 사용)

**실행 에이전트**:
- modular-builder (코드 구현)
- test-coverage (테스트 케이스 작성)
- security-guardian (보안 검증)

### Phase 6-0: 기초 파일 완료 (6/77)

**완료된 파일**:
- `requirements.txt` - 모든 의존성
- `pyproject.toml` - 빌드 설정
- `.env.example` - 환경변수 템플릿
- `.gitignore` - Git 무시 패턴
- `app/core/config.py` - Pydantic Settings
- `app/__init__.py` - 모듈 export

**참고 문서**: 없음 (기초 설정)

### Phase 6-1: Critical Infrastructure (15개 파일) - 다음 단계

**목표**: 핵심 인프라 구축

**파일 목록**:
1. Core 계층 (7개): exceptions, logging, database, security, dependencies, error_handler, __init__
2. Utils 계층 (5개): constants, helpers, validators, converters, __init__
3. Module Init (3개): schemas/__init__, models/__init__, services/__init__, api/__init__

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/implementation_phase/modular-builder_detailed_implementation_guide.md` (9,000+줄)
  - 71개 파일의 상세 구현 가이드
  - 파일별 목적, 주요 클래스/함수, 코드 패턴
  - Tier별 구현 순서 및 의존성

### Phase 6-2: Core Models (9개 파일)

**파일**: User, Credit, Video, Payment, ApiModel, UserRole, AuditLog, SystemLog, __init__

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/implementation_phase/modular-builder_detailed_implementation_guide.md` (섹션: Phase 6-2)

### Phase 6-3: Pydantic Schemas (12개 파일)

**파일**: common, auth, user, credit, video, payment, admin, __init__ 등

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/implementation_phase/modular-builder_detailed_implementation_guide.md` (섹션: Phase 6-3)

### Phase 6-4: Service Layer (15개 파일)

**파일**: auth_service, user_service, credit_service, video_service, payment_service, admin_service, __init__ 등

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/implementation_phase/modular-builder_detailed_implementation_guide.md` (섹션: Phase 6-4)

### Phase 6-5: API Routers (6개 파일)

**파일**: auth, users, videos, credits, payments, admin

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/implementation_phase/modular-builder_detailed_implementation_guide.md` (섹션: Phase 6-5)

### Phase 6-6: External Integrations (5개 파일)

**파일**: base, veo, sora, stripe, factory

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/implementation_phase/modular-builder_detailed_implementation_guide.md` (섹션: Phase 6-6)

### Phase 6-7 ~ Phase 6-10: 나머지 파일들

**파일들**: Alembic migrations, Docker, Celery tasks, 테스트

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/implementation_phase/modular-builder_detailed_implementation_guide.md` (섹션: Phase 6-7 ~ 6-10)

---

## 🧪 Test Coverage (test-coverage 에이전트)

**상태**: 95+ 테스트 케이스 준비 완료, 코드 구현 대기

**참고 문서**:
- `/home/ubuntu/veo_server/tests/pytest.ini` (생성됨)
- `/home/ubuntu/veo_server/.coveragerc` (생성됨)
- `/home/ubuntu/veo_server/tests/conftest.py` (450+ 줄, 생성됨)
- `/home/ubuntu/veo_server/docs/TESTING.md` (500+ 줄, 생성됨)

**테스트 계획**:
- 60개 단위 테스트
- 30개 통합 테스트
- 5개 E2E 테스트

---

## 🔒 Security Validation (security-guardian 에이전트)

**상태**: OWASP Top 10 검증 준비 완료, 코드 검증 대기

**검증 항목**:
1. JWT 구현 (15분, 7일 TTL, HS256)
2. 비밀번호 해싱 (bcrypt, rounds: 12)
3. SQL Injection 방지 (SQLAlchemy ORM)
4. RBAC 구현 (USER, ADMIN)
5. 외부 API 보안 (API 키 관리)
6. 에러 처리 (스택 트레이스 노출 금지)
7. 입력값 검증 (Pydantic)
8. Rate Limiting
9. CORS/CSRF 정책
10. 데이터 암호화

---

## 📊 핵심 설계 결정 사항

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/contract_spec_author_implementation_guide.md` (섹션: Design Decisions)

**1. 아키텍처**: Modular Monolith (MSA 아님)
- 초기 단계, 단순한 배포, 디버깅 용이

**2. 데이터베이스**: PostgreSQL + 낙관적 잠금
- ACID 트랜잭션, 크레딧 원자성

**3. 인증**: JWT (HttpOnly Cookie)
- Stateless, 수평 확장 가능

**4. 크레딧 관리**: Two-Phase Commit
- RESERVE → API Call → CONFIRM/RELEASE

**5. 비디오 처리**: 비동기 폴링 (Celery)
- 5초 초기, 10초 이후, 5분 최대

---

## 🔐 데이터 모델 (최종)

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/implementation_phase/database-architect_corrections_and_enhancements.md` (섹션: Schema)

**9개 테이블**:
1. users (사용자, status: ACTIVE/SUSPENDED/DELETED)
2. credits (크레딧 잔액, version for optimistic locking)
3. credit_transactions (거래 내역, type: PURCHASE/USAGE/REFUND/RESTORATION)
4. videos (비디오 생성 기록, expires_at 30일)
5. video_jobs (외부 API 폴링 추적)
6. payments (Stripe 결제)
7. refunds (환불 요청, 30일 정책, 7% 수수료)
8. audit_logs (감사 로그, 모든 중요 작업 기록)
9. system_logs (시스템 로그, 30일 자동 삭제)

---

## 🔌 API 엔드포인트 (최종)

**참고 문서**:
- `/home/ubuntu/veo_server/docs/reports/design_phase/api-contract-designer_corrections_and_enhancements.md` (섹션: API Paths)

**17개 엔드포인트** (모두 /v1/ 경로):

**Auth (4개)**:
- POST /v1/auth/register
- POST /v1/auth/login
- POST /v1/auth/refresh
- POST /v1/auth/logout

**Users (4개)**:
- GET /v1/users/me
- PUT /v1/users/me
- GET /v1/users/ (ADMIN)
- POST /v1/users/{id}/suspend (ADMIN)

**Videos (3개)**:
- POST /v1/videos/
- GET /v1/videos/{id}
- GET /v1/videos/

**Credits (2개)**:
- GET /v1/credits/balance
- GET /v1/credits/history

**Payments (3개)**:
- POST /v1/payments/
- POST /v1/payments/refund
- POST /v1/payments/webhook/stripe

**Admin (5개+)**:
- GET /v1/admin/statistics
- GET /v1/admin/audit-logs
- GET /v1/admin/system-logs
- POST /v1/admin/refund/{id}/approve
- POST /v1/admin/export

---

## 🚀 다음 단계

### 즉시 실행 (Phase 6-1)

1. **modular-builder**: Phase 6-1 Critical Infrastructure 15개 파일 구현
   - 참고: `/home/ubuntu/veo_server/docs/reports/implementation_phase/modular-builder_detailed_implementation_guide.md`
   - 우선순위: Tier 1 → Tier 2 → Tier 3

2. **test-coverage**: Phase 6-1 완료 후 테스트 작성
   - 참고: `/home/ubuntu/veo_server/docs/TESTING.md`

3. **security-guardian**: Phase 6-1~2 완료 후 코드 검증
   - OWASP Top 10 체크리스트 활용

### 연속 실행 (Phase 6-2 ~ 6-10)

- Phase 6-2: 9개 Core Models
- Phase 6-3: 12개 Schemas
- Phase 6-4: 15개 Services
- Phase 6-5: 6개 API Routers
- Phase 6-6: 5개 Integrations
- Phase 6-7~10: 나머지 파일 (Database, Docker, Celery, Tests)

---

## 📁 주요 문서 위치 목록

### 설계 문서 (Phase 1-5)

| Phase | 문서명 | 경로 |
|-------|--------|------|
| 1 | Architecture Design | `/home/ubuntu/veo_server/docs/reports/design_phase/zen-architect_architecture_design.md` |
| 1 | Database Design | `/home/ubuntu/veo_server/docs/reports/design_phase/database-architect_db_design.md` |
| 1 | API Specification | `/home/ubuntu/veo_server/docs/reports/design_phase/api-contract-designer_api_spec.md` |
| 1 | Security Design | `/home/ubuntu/veo_server/docs/reports/design_phase/security-guardian_security_design.md` |
| 4 | Design Validation | `/home/ubuntu/veo_server/docs/reports/design_phase/final_design_validation_report.md` |
| 5 | Correction Plan | `/home/ubuntu/veo_server/docs/reports/design_phase/zen-architect_correction_plan.md` |
| 5 | DB Corrections | `/home/ubuntu/veo_server/docs/reports/implementation_phase/database-architect_corrections_and_enhancements.md` |
| 5 | API Corrections | `/home/ubuntu/veo_server/docs/reports/design_phase/api-contract-designer_corrections_and_enhancements.md` |
| 5 | Module Enhancements | `/home/ubuntu/veo_server/docs/reports/design_phase/module-intent-architect_enhancements.md` |

### 계약 & 구현 문서 (Phase 3)

| 문서명 | 경로 |
|--------|------|
| Contract Spec | `/home/ubuntu/veo_server/docs/reports/contract_spec_author_contract_spec.md` |
| Implementation Guide | `/home/ubuntu/veo_server/docs/reports/contract_spec_author_implementation_guide.md` |

### 구현 문서 (Phase 6)

| 문서명 | 경로 |
|--------|------|
| Detailed Implementation Guide (71파일) | `/home/ubuntu/veo_server/docs/reports/implementation_phase/modular-builder_detailed_implementation_guide.md` |
| Testing Guide | `/home/ubuntu/veo_server/docs/TESTING.md` |

### 테스트 설정 (Phase 6)

| 파일명 | 경로 |
|--------|------|
| pytest.ini | `/home/ubuntu/veo_server/pytest.ini` |
| .coveragerc | `/home/ubuntu/veo_server/.coveragerc` |
| conftest.py | `/home/ubuntu/veo_server/tests/conftest.py` |

---

## 📌 핵심 통계

**총 작업 기간**: Phase 1 ~ 6 (설계 ~ 구현)

**생성된 문서**: 18개 (총 16,000+ 줄)

**설계 완료도**: 100% (Phase 5 보정 완료)

**구현 완료도**: 6/77 파일 (7.8%)

**남은 구현**: 71개 파일
- Critical Infrastructure: 15개
- Core Models: 9개
- Schemas: 12개
- Services: 15개
- API Routers: 6개
- Integrations: 5개
- Database & Others: 9개

**예상 총 토큰 사용**: ~250K (200K 예산 내)

---

## 💾 아카이브 용도

이 문서는 프로젝트의 모든 작업 과정을 추적하고, 각 Phase별로 필요한 참고 문서를 빠르게 찾을 수 있도록 설계되었다.

**사용 방법**:
1. 특정 Phase 작업 시작 → 해당 섹션의 "참고 문서" 확인
2. 구현 진행 중 설계 내용 확인 필요 → 해당 Phase 문서 참조
3. 테스트/보안 검증 시 → Phase 6 섹션의 문서 참조

---

**마지막 업데이트**: 2025-12-07
**다음 실행**: Phase 6-1 (Critical Infrastructure 15개 파일)
