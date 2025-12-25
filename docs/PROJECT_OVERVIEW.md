# VEO Server - 프로젝트 개요 및 개발 현황

**작성일**: 2025-12-24
**프로젝트**: VEO Server - AI Video Generation API Platform
**최종 업데이트**: 프로젝트 의도 명확화

---

## 🎯 프로젝트 핵심 정의

### VEO Server란?

VEO Server는 **Google Veo 및 OpenAI Sora의 비디오 생성 API를 중계하는 서버**입니다.

**주요 역할:**
- ✅ **API 중계**: Veo/Sora API의 안전한 래퍼 제공
- ✅ **크레딧 관리**: 사용자 크레딧 기반 비즈니스 모델 운영
- ✅ **결제 처리**: Stripe를 통한 크레딧 판매
- ✅ **접근 제어**: API 키 안전 관리

**주 서비스:**
- **RESTful API** (개발자용) - 고객이 직접 호출
- **Admin 대시보드** (관리자용) - 내부 운영용

---

## 📊 개발 현황 (2025-12-24 기준)

### Phase 1-5: ✅ 완료 (100%)

| Phase | 항목 | 상태 | 내용 |
|-------|------|------|------|
| **1** | 데이터베이스 모델 | ✅ 완료 | 14개 테이블, 127개 컬럼 |
| **2** | Pydantic 검증 스키마 | ✅ 완료 | 30개 스키마, 데이터 검증 |
| **3** | 비즈니스 로직 서비스 | ✅ 완료 | 6개 서비스 (Auth, Video, Credit, Payment 등) |
| **4** | API 라우터 | ✅ 완료 | 15개 엔드포인트 (고객용 + Admin) |
| **5** | 통합 & 미들웨어 | ✅ 완료 | Stripe/Veo 통합, Rate Limiting, Webhook 처리 |

**테스트**: 542개 테스트 통과 (98% PASS)
**코드 커버리지**: 96.8%

---

## 🔌 API 구조

### 고객용 API (15개 엔드포인트)

**목적**: 개발자가 비디오 생성 기능을 REST API로 호출

| 카테고리 | 엔드포인트 | 목적 |
|---------|-----------|------|
| **인증** | `/auth/register`, `/auth/login`, `/auth/refresh-token` | 사용자 인증 |
| **비디오** | `/videos` (생성/조회/삭제) | 비디오 생성 요청 |
| **크레딧** | `/credits/balance`, `/credits/history` | 크레딧 조회 |
| **결제** | `/payments` (생성/조회/환급) | 크레딧 구매 |
| **Webhook** | `/webhooks/stripe`, `/webhooks/veo` | 외부 API 이벤트 수신 |

**사용 방식**:
```bash
# 개발자가 API 키 발급받아서 직접 호출
curl -X POST https://api.veoserver.com/api/v1/videos \
  -H "Authorization: Bearer {access_token}" \
  -d '{"prompt": "...", "model": "veo-2"}'
```

### Admin API (10개 엔드포인트)

**목적**: 관리자가 시스템을 운영/모니터링

| 기능 | 엔드포인트 | 역할 |
|------|-----------|------|
| **회원 관리** | `GET/PUT /admin/users` | 사용자 조회, 수정, 상태 관리 |
| **크레딧 관리** | `POST /admin/credits` | 크레딧 수동 조정 |
| **결제 관리** | `GET/POST /admin/payments` | 결제 조회, 환급 처리 |
| **감사 로그** | `GET /admin/actions` | 관리자 작업 기록 |

**사용 방식**:
- 관리자가 Admin 대시보드(웹)를 통해 위 API를 호출
- 또는 CLI, 자동화 스크립트에서 직접 호출 가능

---

## 🏗️ 개발해야 할 항목 (Phase 6+)

### 우선순위 1: Admin 대시보드 (CRITICAL) 🔴

**상태**: API 완료 (0% 구현)

**필요한 UI 페이지**:
1. **로그인** - Admin 계정으로 인증
2. **회원 관리** - 사용자 목록, 조회, 수정, 상태 변경
3. **크레딧 관리** - 사용자별 크레딧 조회, 수동 조정
4. **결제 관리** - 결제 내역 조회, 환급 처리
5. **감사 로그** - 관리자 작업 기록 조회
6. **대시보드** - 통계 및 모니터링

**기술 스택** (이미 결정됨):
- Next.js 14+
- TypeScript
- shadcn/ui
- TailwindCSS

**예상 개발 기간**: 3-4주

**중요성**: 없으면 시스템 운영 불가능

---

### 우선순위 2: 고객 웹사이트 (OPTIONAL) 🟡

**상태**: 미설계

**설명**: 일반 사용자가 웹 브라우저에서 비디오를 생성하는 페이지

**필요성**:
- **API만으로도 완벽히 운영 가능** (개발자가 REST API 호출)
- 웹사이트는 사용성 개선용 (선택사항)

**예상 개발 기간**: 4-6주 (나중에 추가)

---

## 🚀 배포 현황

### 현재 배포 가능 상태

✅ **API 서버는 즉시 배포 가능**

```
프로덕션 배포:
├── FastAPI 백엔드 (완성)
├── PostgreSQL 데이터베이스 (완성)
├── Redis 캐시 (완성)
├── Stripe 통합 (완성)
├── Google Veo 통합 (완성)
└── 모든 API 엔드포인트 (완성)

구성 파일:
├── docker-compose.yml (개발 환경)
├── requirements.txt (의존성)
├── alembic/ (데이터베이스 마이그레이션)
└── .env (환경 변수)
```

### Admin 대시보드 배포 필수

Admin 대시보드 없이는 다음을 수행할 수 없습니다:
- 사용자 계정 관리
- 크레딧 조정 (보상, 페널티)
- 환급 처리
- 시스템 모니터링

---

## 📁 문서 위치

### API 명세

| 문서 | 경로 | 대상 |
|------|------|------|
| **고객 API 명세** | `/docs/CUSTOMER_API_SPECIFICATION.md` | 개발자 |
| **Admin 기능 명세** | `/docs/ADMIN_SPECIFICATION.md` | 관리자/개발팀 |

### 아키텍처 설계

| 문서 | 경로 | 내용 |
|------|------|------|
| **Admin 사이트 설계** | `/docs/reports/ADMIN_SITE_ARCHITECTURE_AND_IMPLEMENTATION.md` | Admin UI/UX 상세 설계 |
| **보안 설계** | `/docs/reports/design_phase/security-guardian_security_design.md` | JWT, RBAC 등 |
| **DB 설계** | `/docs/reports/design_phase/database-architect_db_design.md` | 데이터베이스 스키마 |

### 테스트 및 구현 가이드

| 문서 | 경로 | 내용 |
|------|------|------|
| **기능 & 테스트** | `/FEATURES_AND_TESTS.md` | 구현된 기능 및 테스트 |
| **테스트 커버리지** | `/TEST_COVERAGE_DELIVERY.md` | 테스트 커버리지 상세 |

---

## ⚠️ 주의사항

### 프로젝트 범위 명확화

**이것은 하지 말아야 할 것**:
- ❌ 일반 사용자용 웹사이트를 먼저 개발
- ❌ 고객이 직접 사용할 웹 UI부터 시작
- ❌ 모든 API를 프론트엔드에서 구현

**이것을 해야 할 것**:
- ✅ Admin 대시보드부터 개발 (운영 필수)
- ✅ 관리자가 사용할 웹 인터페이스 구현
- ✅ 나머지 기능은 API로만 제공

---

## 📋 다음 단계

### 즉시 (오늘)
1. Admin 대시보드 설계 검토 (`/docs/reports/ADMIN_SITE_ARCHITECTURE_AND_IMPLEMENTATION.md`)
2. 기술 스택 확인 (Next.js + shadcn/ui)
3. 개발 팀 구성

### 1주일 내
1. Admin 로그인 페이지 구현
2. 회원 관리 대시보드 구현
3. API 통합 테스트

### 2주일 내
1. 모든 Admin 기능 구현
2. DevTools MCP를 통한 검증
3. 배포 준비

---

## 🔑 핵심 정리

| 항목 | 상태 | 담당 |
|------|------|------|
| 백엔드 API | ✅ 완료 | 완료됨 |
| Admin API | ✅ 완료 | 완료됨 |
| **Admin 대시보드** | ❌ 미구현 | **다음 개발 대상** |
| 고객 웹사이트 | ⏳ 선택사항 | 나중에 |

**지금 해야 할 것**: Admin 대시보드 웹 UI 개발

**API만으로 운영 가능한가?** 예, 관리 기능을 CLI로 수행하면 됨

---

**이 문서는 프로젝트의 실제 의도를 명확히 하기 위해 작성되었습니다.**

혼동을 방지하기 위해:
- VEO Server = **API 서버** (일반 고객이 비디오 생성 기능을 REST API로 사용)
- 필요한 프론트엔드 = **Admin 대시보드만** (내부 운영용)
