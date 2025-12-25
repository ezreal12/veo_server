# Admin 대시보드 개발 계획

**작성일**: 2025-12-24
**프로젝트**: VEO Server - Admin Dashboard Frontend
**우선순위**: 🔴 CRITICAL (시스템 운영 필수)
**개발 기간**: 3-4주 (2-3명 팀)

---

## 📋 Executive Summary

### 개발 대상

**VEO Server Admin 대시보드** - 관리자가 시스템을 운영하기 위한 웹 대시보드

### 개발 범위

✅ 관리자 기능만 구현 (일반 사용자 웹사이트 아님)

| 기능 | API | 프론트엔드 |
|------|-----|----------|
| 회원 관리 | ✅ 완성 | ❌ 미구현 |
| 크레딧 관리 | ✅ 완성 | ❌ 미구현 |
| 결제 관리 | ✅ 완성 | ❌ 미구현 |
| 감사 로그 | ✅ 완성 | ❌ 미구현 |
| 대시보드 | ✅ 완성 | ❌ 미구현 |

### 사용자

- **대상**: VEO Server 관리자 (내부 스태프)
- **접근**: HTTPS + Admin JWT 토큰 인증
- **사용 기기**: 데스크톱 / 노트북 (모바일 지원 선택사항)

---

## 🏗️ 기술 스택

### 필수 기술 스택 (이미 결정됨)

| 항목 | 기술 | 버전 | 이유 |
|------|------|------|------|
| **프레임워크** | Next.js | 14+ | App Router, Server Components |
| **언어** | TypeScript | 5+ | 타입 안전성 |
| **스타일링** | TailwindCSS | 3+ | 유틸리티 기반 CSS |
| **UI 컴포넌트** | shadcn/ui | 최신 | 재사용 가능한 React 컴포넌트 |
| **상태관리** | Context API + Zustand | - | 간단한 전역 상태 |
| **HTTP 클라이언트** | axios | 1.6+ | 인터셉터, 에러 처리 |
| **테스트** | Jest + React Testing Library | - | 컴포넌트 테스트 |
| **E2E 테스트** | Cypress 또는 Playwright | - | 통합 테스트 |

### 개발 환경 설정

```bash
# 프로젝트 초기화
npx create-next-app@latest --typescript --tailwind

# 필수 라이브러리 설치
npm install @hookform/resolvers axios zustand zod

# shadcn/ui 설치
npx shadcn-ui@latest add button input form table dialog
```

---

## 📄 필수 문서

### 참고해야 할 설계 문서

1. **`/docs/ADMIN_SPECIFICATION.md`** ⭐ **필수**
   - Admin 기능 상세 명세
   - API 엔드포인트 정의
   - 권한 및 보안 정책

2. **`/docs/reports/ADMIN_SITE_ARCHITECTURE_AND_IMPLEMENTATION.md`** ⭐ **필수**
   - Admin UI/UX 설계
   - 각 페이지별 상세 설계
   - 화면 와이어프레임

3. **`/docs/CUSTOMER_API_SPECIFICATION.md`** (참고)
   - 고객 API 스펙 이해 (Admin API와 구분)

---

## 🎯 개발 단계별 계획

### Phase 1: 프로젝트 초기화 및 기본 구조 (3-5일)

#### 1.1 프로젝트 생성
```bash
# Next.js 프로젝트 생성
npx create-next-app@latest admin-dashboard \
  --typescript \
  --tailwind \
  --eslint
cd admin-dashboard

# 필수 라이브러리 설치
npm install axios zustand @hookform/resolvers react-hook-form zod
npm install -D jest @testing-library/react @testing-library/jest-dom
```

#### 1.2 폴더 구조 생성
```
admin-dashboard/
├── src/
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx
│   │   ├── login/
│   │   ├── dashboard/
│   │   ├── users/
│   │   ├── credits/
│   │   ├── payments/
│   │   └── logs/
│   ├── components/
│   │   ├── layout/
│   │   │   ├── Header.tsx
│   │   │   ├── Sidebar.tsx
│   │   │   └── Footer.tsx
│   │   ├── forms/
│   │   │   ├── LoginForm.tsx
│   │   │   ├── UserEditForm.tsx
│   │   │   ├── CreditAdjustForm.tsx
│   │   │   └── RefundForm.tsx
│   │   ├── tables/
│   │   │   ├── UsersTable.tsx
│   │   │   ├── PaymentsTable.tsx
│   │   │   └── LogsTable.tsx
│   │   └── common/
│   │       ├── LoadingSpinner.tsx
│   │       ├── ErrorAlert.tsx
│   │       └── ConfirmDialog.tsx
│   ├── services/
│   │   ├── api.ts (HTTP 클라이언트)
│   │   ├── admin.ts (Admin API 호출)
│   │   └── auth.ts (인증 관련)
│   ├── hooks/
│   │   ├── useAuth.ts
│   │   ├── useApi.ts
│   │   └── usePagination.ts
│   ├── store/
│   │   └── authStore.ts (Zustand)
│   ├── types/
│   │   └── index.ts
│   └── utils/
│       ├── helpers.ts
│       └── formatters.ts
├── tests/
│   ├── unit/
│   └── e2e/
└── .env.local (환경 변수)
```

#### 1.3 환경 변수 설정
```bash
# .env.local
NEXT_PUBLIC_API_URL=http://localhost:8001/api/v1
NEXT_PUBLIC_APP_NAME=VEO Server Admin
```

#### 1.4 기본 레이아웃 구현
- App Router 설정
- 기본 Header/Sidebar/Footer 컴포넌트
- Tailwind 테마 커스터마이징

**산출물**:
- ✅ 프로젝트 구조 완성
- ✅ 기본 레이아웃 컴포넌트
- ✅ TypeScript 설정 완료

---

### Phase 2: 인증 및 기본 기능 (5-7일)

#### 2.1 로그인 페이지 개발
```typescript
// pages/login.tsx
- 이메일/비밀번호 입력
- Admin JWT 토큰 획득 (POST /auth/login)
- 토큰 localStorage 저장
- 토큰 유효성 검증
- 로그인 실패 시 에러 메시지 표시
```

#### 2.2 인증 상태 관리
```typescript
// store/authStore.ts (Zustand)
- useAuth() 훅 제공
- 토큰 저장/로드
- 로그아웃 기능
- 토큰 갱신 로직
```

#### 2.3 API 클라이언트 설정
```typescript
// services/api.ts
- axios 초기화 (baseURL, 타임아웃)
- 요청 인터셉터 (Bearer 토큰 추가)
- 응답 인터셉터 (에러 처리, 401 시 로그아웃)
- HTTP 에러 코드별 처리

// services/admin.ts
- GET /admin/users (목록, 필터, 검색)
- GET /admin/users/{id} (상세)
- PATCH /admin/users/{id} (수정)
- DELETE /admin/users/{id} (삭제)
- POST /admin/credits (크레딧 조정)
- GET /admin/payments (결제 내역)
- POST /admin/payments/{id}/refund (환급)
- GET /admin/actions (감사 로그)
```

#### 2.4 보호된 라우트 구현
```typescript
// 미인증 사용자는 /login으로 리디렉션
// Admin이 아니면 접근 불가
// 토큰 만료 시 자동 로그아웃
```

**산출물**:
- ✅ 로그인 페이지
- ✅ 인증 상태 관리
- ✅ API 클라이언트
- ✅ 보호된 라우트

---

### Phase 3: 회원 관리 기능 (5-7일)

#### 3.1 회원 목록 페이지
```typescript
// pages/users.tsx
- 사용자 목록 테이블 (페이지네이션 포함)
- 검색 기능 (이메일, 사용자명)
- 필터링 (역할, 상태)
- 정렬 (생성일, 마지막 로그인)
- 각 행에서 "상세 보기" 링크
```

**UI**:
- shadcn/ui Table 컴포넌트
- Pagination 컴포넌트
- Filter/Search 폼

#### 3.2 회원 상세 페이지
```typescript
// pages/users/[id].tsx
- 사용자 기본 정보
- 크레딧 정보 (잔액, 사용량, 적립액)
- 비디오 생성 통계 (모델별, 성공률)
- 결제 통계 (횟수, 총액)
- 최근 활동 로그
- 수정 버튼 → 수정 모달
```

**UI**:
- 탭 컴포넌트 (기본정보, 통계, 활동)
- 수정 폼 (역할, 상태 변경)
- 삭제 버튼 (확인 대화상자)

#### 3.3 회원 수정 기능
```typescript
// 수정 가능한 항목:
- 역할 (user → admin → premium)
- 상태 (active → suspended → deleted)
- 이메일 인증 여부
- 관리자 노트 추가
```

**UI**:
- 모달 폼 (react-hook-form + zod)
- 롤백 버튼 (수정 취소)
- 저장 완료 메시지

**산출물**:
- ✅ 회원 목록 페이지 (검색, 필터, 정렬)
- ✅ 회원 상세 페이지 (통계 포함)
- ✅ 회원 수정 기능 (역할, 상태 변경)

---

### Phase 4: 크레딧 & 결제 관리 (4-5일)

#### 4.1 크레딧 관리 페이지
```typescript
// pages/credits.tsx
- 사용자별 크레딧 조회
- 크레딧 수동 조정 폼
  - 사용자 검색/선택
  - 조정 금액 입력
  - 조정 사유 (보상, 페널티, 기타)
  - 조정 버튼
- 조정 이력 테이블
```

**UI**:
- 폼 (사용자 선택, 금액, 사유)
- 이력 테이블
- 확인 대화상자

#### 4.2 결제 관리 페이지
```typescript
// pages/payments.tsx
- 결제 내역 테이블
  - 사용자명
  - 결제액
  - 상태 (completed, failed, refunded)
  - 결제 날짜
  - 액션 (환급 요청)
- 필터링 (상태별)
- 상세 조회
```

**UI**:
- 결제 테이블
- 환급 모달
  - 환급 사유 입력
  - 확인 버튼

#### 4.3 결제 상세 및 환급
```typescript
// GET /payments/{id} → 상세 정보 표시
// POST /payments/{id}/refund → 환급 처리
```

**산출물**:
- ✅ 크레딧 관리 페이지 (수동 조정)
- ✅ 결제 관리 페이지 (목록, 환급)
- ✅ 환급 처리 기능

---

### Phase 5: 감사 로그 & 대시보드 (3-4일)

#### 5.1 감사 로그 페이지
```typescript
// pages/logs.tsx
- 관리자 작업 기록 테이블
  - 관리자명
  - 작업 (사용자 수정, 크레딧 조정, 환급 승인)
  - 대상 (사용자 ID, 금액)
  - 작업 날짜/시간
- 필터링 (작업 유형별)
- 검색 (관리자명, 대상 ID)
- 상세 보기
```

#### 5.2 대시보드 페이지
```typescript
// pages/dashboard.tsx
- 핵심 지표 (오늘 신규 사용자, 매출, 비디오 생성 수)
- 차트 (일일 사용자 추세, 매출 추세)
- 최근 거래 (최근 10개 결제, 크레딧 조정)
- 시스템 상태 (API 상태, DB 상태)
```

**UI**:
- 카드 컴포넌트 (지표 표시)
- 차트 (recharts 또는 chart.js)
- 최근 항목 테이블

**산출물**:
- ✅ 감사 로그 페이지
- ✅ 대시보드 페이지
- ✅ 실시간 모니터링 정보

---

### Phase 6: 테스트 & 배포 (3-4일)

#### 6.1 단위 테스트
```bash
# 주요 컴포넌트 테스트
- LoginForm 테스트
- UserTable 테스트
- CreditAdjustForm 테스트
- 훅 테스트 (useAuth, usePagination)
```

#### 6.2 E2E 테스트 (Cypress)
```bash
# 주요 사용자 시나리오
- 로그인 → 사용자 목록 조회 → 상세 보기 → 수정
- 로그인 → 크레딧 조정 → 확인
- 로그인 → 결제 조회 → 환급 요청
```

#### 6.3 DevTools MCP 검증
```bash
# Chrome DevTools MCP를 통한 실제 브라우저 테스트
- 모든 기능이 실제 브라우저에서 정상 동작하는지 확인
- API 호출이 올바르게 이루어지는지 확인
- 에러 처리가 제대로 작동하는지 확인
- UI가 반응형으로 표시되는지 확인
```

#### 6.4 배포
```bash
# 빌드
npm run build

# 프로덕션 배포
npm run start
# 또는 Vercel 배포
```

**산출물**:
- ✅ 단위 테스트 (커버리지 80%+)
- ✅ E2E 테스트
- ✅ DevTools MCP 검증 완료
- ✅ 배포 준비 완료

---

## 📊 예상 일정

| Phase | 내용 | 예상 기간 | 팀 규모 |
|-------|------|----------|--------|
| 1 | 초기화 & 구조 | 3-5일 | 1명 |
| 2 | 인증 & 기본 기능 | 5-7일 | 1명 |
| 3 | 회원 관리 | 5-7일 | 1-2명 |
| 4 | 크레딧 & 결제 | 4-5일 | 1-2명 |
| 5 | 감사 로그 & 대시보드 | 3-4일 | 1명 |
| 6 | 테스트 & 배포 | 3-4일 | 1-2명 |
| **총계** | | **3-4주** | **2-3명** |

---

## 🛠️ 개발 중 주의사항

### 1. API 호출 규칙
```typescript
// ✅ 올바른 방식: API 문서 확인
const response = await api.get('/admin/users', {
  params: { page: 1, page_size: 20 }
});

// ❌ 잘못된 방식: 잘못된 경로
const response = await api.get('/users'); // /admin/users가 아님
```

### 2. 에러 처리
```typescript
// ✅ 모든 API 호출에 try-catch
try {
  const data = await api.get('/admin/users');
} catch (error) {
  if (error.response?.status === 401) {
    // 토큰 만료 → 로그아웃
  } else if (error.response?.status === 403) {
    // 권한 부족
  } else {
    // 일반 에러
  }
}
```

### 3. DevTools MCP 검증
```typescript
// 프론트엔드 개발 완료 후 필수 검증
// devtools-mcp-testing 스킬 사용
// - UI 상호작용 테스트
// - API 호출 검증
// - 에러 처리 확인
// - 스크린샷 캡처 (증거)
```

### 4. 타입 안전성
```typescript
// ✅ 모든 API 응답에 타입 정의
interface AdminUser {
  id: string;
  email: string;
  role: 'user' | 'admin' | 'premium';
  status: 'active' | 'suspended' | 'deleted';
  current_credits: number;
  // ...
}

// API 호출 시 제네릭 사용
const users = await api.get<AdminUser[]>('/admin/users');
```

---

## ✅ 완료 기준

Admin 대시보드는 다음 조건을 만족할 때 **완료**로 간주합니다:

1. ✅ **모든 Admin API 기능이 UI에서 호출 가능**
   - 회원 관리 (조회, 수정, 삭제)
   - 크레딧 조정
   - 결제 관리 & 환급
   - 감사 로그 조회

2. ✅ **DevTools MCP 검증 완료**
   - 모든 기능이 브라우저에서 정상 동작
   - API 호출이 올바르게 이루어짐
   - 에러 처리가 제대로 작동
   - 스크린샷 증거 포함

3. ✅ **테스트 완료**
   - 단위 테스트 (커버리지 80%+)
   - E2E 테스트 (주요 시나리오)
   - 수동 테스트 (모든 브라우저)

4. ✅ **배포 가능한 상태**
   - 빌드 성공
   - 프로덕션 환경 설정
   - 성능 최적화 완료

---

## 📚 참고 자료

### 필수 읽기
- `/docs/ADMIN_SPECIFICATION.md` - Admin API 명세
- `/docs/reports/ADMIN_SITE_ARCHITECTURE_AND_IMPLEMENTATION.md` - UI/UX 설계

### 백엔드 연동
- 백엔드 URL: `http://localhost:8001`
- API 기본 경로: `/api/v1`
- JWT 토큰 헤더: `Authorization: Bearer {token}`

### shadcn/ui 컴포넌트
```bash
# 필요한 컴포넌트 추가
npx shadcn-ui@latest add button
npx shadcn-ui@latest add input
npx shadcn-ui@latest add form
npx shadcn-ui@latest add table
npx shadcn-ui@latest add dialog
npx shadcn-ui@latest add select
npx shadcn-ui@latest add pagination
npx shadcn-ui@latest add card
```

---

## 🚨 중요 주의사항

### 이것은 Admin 대시보드이다
- ❌ 일반 사용자 웹사이트 아님
- ❌ 고객이 비디오를 생성하는 페이지 아님
- ❌ 결제 결제 페이지 (Stripe 연동) 아님

### Admin만 접근 가능
- JWT 토큰으로 인증
- role = 'admin'인 사용자만 접근
- 404 또는 401 응답

---

**이 계획에 따라 개발하면 3-4주 내에 Admin 대시보드를 완성할 수 있습니다.**

**문제 발생 시 참고 자료를 먼저 확인하세요.**
