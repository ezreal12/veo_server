# Admin 대시보드 설계 스펙 (Design Specification)

**작성일**: 2025-12-24
**버전**: 1.0 (Design Complete)
**상태**: ✅ 설계 검증 완료
**다음 단계**: 구현 시작

---

## 📋 목차

1. [프로젝트 개요](#프로젝트-개요)
2. [기술 스택 & 프로젝트 구조](#기술-스택--프로젝트-구조)
3. [설계 철학 & 의사결정](#설계-철학--의사결정)
4. [섹션 1: 전체 페이지 구조 & 라우팅](#섹션-1-전체-페이지-구조--라우팅)
5. [섹션 2: 회원 관리 페이지 상세 설계](#섹션-2-회원-관리-페이지-상세-설계)
6. [섹션 3: 추가 관리 페이지 상세 설계](#섹션-3-추가-관리-페이지-상세-설계)
7. [컴포넌트 재사용 패턴](#컴포넌트-재사용-패턴)
8. [API 통합 가이드](#api-통합-가이드)
9. [개발 체크리스트](#개발-체크리스트)
10. [DevTools MCP 검증 방법](#devtools-mcp-검증-방법)

---

## 프로젝트 개요

### VEO Admin Dashboard란?

VEO Server의 관리자용 웹 대시보드로, 다음을 담당합니다:

- 👥 **사용자 관리**: 회원 조회, 수정, 상태 관리
- 💰 **크레딧 관리**: 크레딧 조회, 수동 조정, 보상/페널티 처리
- 💳 **결제 관리**: 결제 내역 조회, 환급 처리
- 📋 **감사 로그**: 관리자 작업 기록 추적
- 📊 **대시보드**: KPI 모니터링, 통계 시각화

### 개발 목표

✅ 관리자가 시스템을 효율적으로 운영할 수 있도록 하는 직관적인 웹 인터페이스 제공

### 개발 기간

**예상**: 3-4주 (6 Phase)

### 성공 기준

- ✅ 모든 Admin API 엔드포인트가 UI에서 실행 가능
- ✅ 데이터 입력/출력 오류 없음
- ✅ DevTools MCP 검증 통과
- ✅ 응답 시간 < 2초 (API 제외)

---

## 기술 스택 & 프로젝트 구조

### 기술 스택

| 항목 | 선택사항 |
|------|---------|
| **프레임워크** | Next.js 14+ |
| **언어** | TypeScript |
| **스타일링** | TailwindCSS |
| **UI 컴포넌트** | shadcn/ui |
| **상태 관리** | Zustand (또는 Context API) |
| **HTTP 클라이언트** | axios + SWR (또는 React Query) |
| **폼 관리** | React Hook Form |
| **테스트** | Jest + React Testing Library |
| **배포** | Vercel (또는 Docker) |

### 프로젝트 폴더 구조

```
admin-dashboard/
├── app/                           # Next.js App Router
│   ├── (auth)/                    # 인증 관련 라우트 (레이아웃 분리)
│   │   ├── login/page.tsx         # 로그인 페이지
│   │   └── logout/page.tsx        # 로그아웃
│   │
│   ├── (dashboard)/               # 인증된 사용자만 접근
│   │   ├── layout.tsx             # 메인 레이아웃 (네비게이션, 사이드바)
│   │   ├── dashboard/page.tsx     # 대시보드
│   │   ├── users/page.tsx         # 회원 관리 - List
│   │   ├── users/[id]/page.tsx    # 회원 관리 - Detail
│   │   ├── credits/page.tsx       # 크레딧 관리
│   │   ├── payments/page.tsx      # 결제 관리
│   │   └── logs/page.tsx          # 감사 로그
│   │
│   ├── api/                       # 백엔드 API (선택사항: 프록시/미들웨어)
│   │   ├── auth/route.ts
│   │   └── [...]
│   │
│   ├── layout.tsx                 # 루트 레이아웃
│   ├── page.tsx                   # 리다이렉트 페이지
│   └── globals.css                # 전역 스타일
│
├── components/                    # 재사용 가능한 컴포넌트
│   ├── ui/                        # shadcn/ui 컴포넌트들
│   ├── layout/                    # 레이아웃 컴포넌트
│   │   ├── Header.tsx
│   │   ├── Navigation.tsx
│   │   └── Sidebar.tsx
│   ├── forms/                     # 폼 컴포넌트
│   │   ├── UserForm.tsx
│   │   ├── CreditForm.tsx
│   │   └── SearchBar.tsx
│   ├── tables/                    # 테이블 컴포넌트
│   │   ├── UserTable.tsx
│   │   ├── PaymentTable.tsx
│   │   └── AuditLogTable.tsx
│   ├── modals/                    # 모달 컴포넌트
│   │   ├── UserEditModal.tsx
│   │   ├── CreditAdjustModal.tsx
│   │   └── RefundModal.tsx
│   ├── cards/                     # 카드 컴포넌트
│   │   ├── MetricCard.tsx
│   │   ├── UserCard.tsx
│   │   └── CreditCard.tsx
│   └── common/                    # 공통 컴포넌트
│       ├── Pagination.tsx
│       ├── FilterButton.tsx
│       ├── SortButton.tsx
│       └── LoadingSpinner.tsx
│
├── lib/                           # 유틸리티 함수
│   ├── api/                       # API 호출 함수
│   │   ├── auth.ts
│   │   ├── users.ts
│   │   ├── credits.ts
│   │   ├── payments.ts
│   │   └── logs.ts
│   ├── hooks/                     # 커스텀 훅
│   │   ├── useAuth.ts
│   │   ├── useApi.ts
│   │   ├── useForm.ts
│   │   └── useDebounce.ts
│   ├── types/                     # TypeScript 타입 정의
│   │   ├── user.ts
│   │   ├── credit.ts
│   │   ├── payment.ts
│   │   └── audit.ts
│   ├── utils/                     # 유틸리티 함수
│   │   ├── formatting.ts          # 날짜, 숫자 포맷팅
│   │   ├── validation.ts          # 폼 유효성 검사
│   │   └── constants.ts           # 상수 정의
│   └── store/                     # 상태 관리 (Zustand)
│       ├── authStore.ts
│       ├── userStore.ts
│       └── notificationStore.ts
│
├── public/                        # 정적 파일
│   ├── images/
│   ├── icons/
│   └── logo.svg
│
├── styles/                        # 글로벌 스타일
│   ├── globals.css
│   ├── variables.css
│   └── animations.css
│
├── .env.local                     # 환경 변수 (로컬)
├── .env.production                # 환경 변수 (프로덕션)
├── next.config.js
├── tsconfig.json
├── tailwind.config.js
├── jest.config.js
├── package.json
└── README.md
```

### 환경 변수 설정

```env
# .env.local
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_API_VERSION=v1
API_SECRET_KEY=your_secret_key
JWT_SECRET=your_jwt_secret
NEXT_PUBLIC_APP_NAME=VEO Admin Dashboard
```

---

## 설계 철학 & 의사결정

### 1️⃣ UI 철학: User Experience First 🎨

**선택 이유**:
- 관리자는 빠르고 효율적인 인터페이스가 필요
- 기능이 복잡할수록 UX가 더 중요함
- 관리 작업은 반복적이므로 학습 곡선 최소화 필요

**구현 원칙**:
- ✅ 한눈에 이해 가능한 레이아웃
- ✅ 불필요한 클릭 최소화 (3번 이상 클릭 시 구조 재검토)
- ✅ 명확한 피드백 (로딩, 성공, 에러)
- ✅ 일관된 디자인 언어 (모든 페이지 동일한 스타일)

### 2️⃣ 네비게이션: Top Tab Navigation 🎯

**선택 이유**:
- Admin 기능이 5가지로 명확하게 분리됨
- 각 탭이 독립적인 업무 영역
- 모바일/반응형에서도 접근 용이

**구현**:
```
┌─────────────────────────────────────────┐
│ VEO Admin │ [Dashboard] [Users] [Credits] │
│           │ [Payments]  [Logs]            │
└─────────────────────────────────────────┘
```

### 3️⃣ 회원 관리: 2단계 구조 (List → Detail) 📊

**선택 이유**:
- List에서 빠른 스캔 + Detail에서 깊은 정보 제공
- 대량 데이터 처리에 최적화
- 사용자별 상세 작업이 많음 (크레딧, 상태, 메모 등)

**구현**:
```
List (/users) → 클릭 → Detail (/users/:id) → 모달로 수정
```

### 4️⃣ 수정 폼: Modal Dialog 💬

**선택 이유**:
- 간단한 수정 작업에 최적
- 문맥 유지 (List 또는 Detail 페이지 배경 유지)
- 저장 후 자동으로 데이터 갱신

**구현**:
```
Detail 페이지 → [수정] 버튼 → 모달 오픈 → 저장 → 모달 닫기 + 페이지 갱신
```

---

## 섹션 1: 전체 페이지 구조 & 라우팅

### 📍 라우팅 맵

```
/
├── /login                          # 로그인 페이지
│   └── POST /api/auth/login        # 로그인 API
│
└── /dashboard (인증 필수)
    ├── /dashboard                   # 대시보드 (/)
    │   └── GET /admin/dashboard    # KPI 데이터
    │
    ├── /users                       # 회원 관리
    │   ├── [/users] (List)
    │   │   └── GET /admin/users    # 사용자 목록
    │   │
    │   └── [/users/:id] (Detail)
    │       ├── GET /admin/users/:id        # 상세 정보
    │       ├── PUT /admin/users/:id        # 사용자 수정 (모달)
    │       └── DELETE /admin/users/:id     # 사용자 삭제
    │
    ├── /credits                     # 크레딧 관리
    │   ├── GET /admin/credits       # 크레딧 조회
    │   └── POST /admin/credits      # 크레딧 조정
    │
    ├── /payments                    # 결제 관리
    │   ├── GET /admin/payments      # 결제 목록
    │   ├── GET /admin/payments/:id  # 결제 상세
    │   └── POST /admin/payments/:id/refund  # 환급 처리
    │
    └── /logs                        # 감사 로그
        └── GET /admin/actions       # 감사 로그 조회
```

### 🔐 인증 & 권한 보호

```typescript
// 모든 /dashboard 라우트에 대해 인증 체크
if (!isAuthenticated) {
  redirect('/login');
}

// 역할 기반 접근 제어 (Role-Based Access Control)
if (user.role !== 'admin') {
  // 403 Forbidden
}
```

### 📊 레이아웃 구조

```
┌─────────────────────────────────────────────────────┐
│ VEO Admin                  [프로필▼] [로그아웃]      │
├─────────────────────────────────────────────────────┤
│                                                      │
│ [Dashboard] [Users] [Credits] [Payments] [Logs]     │
│                                                      │
│ ┌────────────────────────────────────────────────┐ │
│ │                                                │ │
│ │           (Page Content)                       │ │
│ │                                                │ │
│ └────────────────────────────────────────────────┘ │
│                                                      │
│ Footer: © 2025 VEO Server. Admin Dashboard v1.0   │
│                                                      │
└─────────────────────────────────────────────────────┘
```

---

## 섹션 2: 회원 관리 페이지 상세 설계

### 📊 List 페이지 (`/admin/users`)

#### 페이지 목표
- 모든 사용자를 검색/필터/정렬해서 조회
- 빠른 상세 정보 접근
- 대량 관리 작업 미리보기

#### 레이아웃

```
┌─────────────────────────────────────────────────────┐
│ 📋 회원 관리                                         │
├─────────────────────────────────────────────────────┤
│ [검색] [필터▼] [정렬▼]        [+ 새 사용자] [내보내기]│
│                                                      │
│ ┌──────────────────────────────────────────────────┐│
│ │ ID  │ 이름    │ 이메일          │ 상태  │ 크레딧│││
│ ├──────────────────────────────────────────────────┤│
│ │ 001 │ 홍길동  │ hong@example.com│ 활성 │ 950  ││ │
│ │ ... │ ...     │ ...             │ ...  │ ...  ││ │
│ └──────────────────────────────────────────────────┘│
│                                                      │
│ ◀ [1] [2] [3] ▶   (전체 352명 / 페이지당 10명)    │
│                                                      │
└─────────────────────────────────────────────────────┘
```

#### 핵심 컴포넌트

| 컴포넌트 | 기능 |
|---------|------|
| **SearchBar** | 이메일/이름 실시간 검색 (0.5초 디바운싱) |
| **FilterButton** | 상태(활성/비활성/정지) & 역할 필터 |
| **SortButton** | 가입일, 크레딧, 마지막 로그인 정렬 |
| **UserTable** | 10개 행/페이지 표시 + 행 클릭 → Detail |
| **Pagination** | 페이지 네비게이션 |

#### 데이터 구조

```typescript
interface UserListItem {
  id: string;
  name: string;
  email: string;
  status: 'active' | 'inactive' | 'suspended';
  credits: number;
  role: 'user' | 'admin';
  createdAt: string;
  lastLoginAt: string;
}

interface UserListResponse {
  data: UserListItem[];
  total: number;
  page: number;
  limit: number;
}
```

---

### 📄 Detail 페이지 (`/admin/users/:id`)

#### 페이지 목표
- 사용자의 모든 정보 한눈에 파악
- 빠른 편집 (모달)
- 활동 이력 조회

#### 레이아웃

```
┌─────────────────────────────────────────────────────┐
│ ◀ 회원 관리                                          │
├─────────────────────────────────────────────────────┤
│                                                      │
│ 👤 홍길동 (ID: usr_001)   [수정] [삭제] [상태▼]     │
│                                                      │
│ ┌─ 기본 정보 ──────────────────────────────────────┐ │
│ │ 📧 이메일: hong@example.com (인증됨 ✓)         │ │
│ │ 👤 역할: 사용자 | 🔐 상태: 활성 (2시간 전)     │ │
│ │ 📅 가입: 2025-01-15 | 📝 메모: VIP 고객       │ │
│ └──────────────────────────────────────────────────┘ │
│                                                      │
│ ┌─ 크레딧 현황 ────────────────────────────────────┐ │
│ │ 💰 현재: 950 | 이번달 사용: 250 | 총 구매: 1200│ │
│ │ [입금] [조정] [사용 내역 ▶]                     │ │
│ └──────────────────────────────────────────────────┘ │
│                                                      │
│ ┌─ 최근 활동 ──────────────────────────────────────┐ │
│ │ 📊 이번달: 25개 비디오 | 💳 50,000원 (5회)    │ │
│ │ 🎬 마지막 비디오: 2시간 전                      │ │
│ │ 💸 마지막 결제: 1일 전                          │ │
│ └──────────────────────────────────────────────────┘ │
│                                                      │
│ ┌─ 감사 로그 (최근 3개) ──────────────────────────┐ │
│ │ [2025-12-24 10:30] 상태 변경: 활성 → 비활성   │ │
│ └──────────────────────────────────────────────────┘ │
│                                                      │
└─────────────────────────────────────────────────────┘
```

#### 데이터 구조

```typescript
interface UserDetail {
  // 기본 정보
  id: string;
  name: string;
  email: string;
  phone: string;
  emailVerified: boolean;
  role: 'user' | 'admin';
  status: 'active' | 'inactive' | 'suspended';
  notes: string;
  createdAt: string;
  lastLoginAt: string;

  // 크레딧
  credits: {
    current: number;
    monthlyUsed: number;
    totalEarned: number;
  };

  // 활동
  activity: {
    videosThisMonth: number;
    paymentsThisMonth: number;
    paymentCountThisMonth: number;
    lastVideoAt: string;
    lastPaymentAt: string;
  };

  // 감사 로그 (최근 3개)
  recentLogs: Array<{
    timestamp: string;
    action: string;
    changedBy: string;
  }>;
}
```

---

### ✏️ 수정 모달

#### 트리거
Detail 페이지의 [수정] 버튼

#### 구조

```
┌──────────────────────────────────────────┐
│ 👤 사용자 정보 수정                    ✕  │
├──────────────────────────────────────────┤
│                                          │
│ 📧 이메일 * [hong@example.com        ]  │
│ 👤 이름 *   [홍길동                  ]  │
│ 📱 전화     [010-1234-5678          ]  │
│ 👥 역할     [사용자 ▼]                 │
│ 🔐 상태     [활성 ▼]                   │
│ 💬 메모     [VIP 고객...              ]│
│                                          │
│  [취소]                      [저장]      │
│                                          │
└──────────────────────────────────────────┘
```

#### 유효성 검사

```typescript
// 클라이언트 측 검증
- email: 유효한 형식 + 중복 확인
- name: 2-50자
- phone: 선택사항, 유효한 형식
- role/status: enum 검증
```

---

## 섹션 3: 추가 관리 페이지 상세 설계

### 💰 크레딧 관리 페이지 (`/admin/credits`)

#### 기능
- 사용자별 크레딧 조회
- 크레딧 수동 조정 (보상/페널티)
- 크레딧 사용 이력 추적

#### 핵심 컴포넌트
- SearchBar (사용자 검색)
- FilterButton (크레딧 범위 필터)
- SortButton (정렬)
- [+ 조정 추가] 버튼 → 모달

#### 조정 모달

```
┌──────────────────────────────────────────┐
│ 💰 크레딧 조정                          ✕  │
├──────────────────────────────────────────┤
│                                          │
│ 👤 사용자 * [홍길동 (950)          ▼] │
│ 💱 금액 *   [+100                    ] │
│ 📝 사유 *   [이벤트 보상 / 기타...  ▼] │
│ 📄 메모     [신년 이벤트...          ] │
│                                          │
│  [취소]                [조정 처리]       │
│                                          │
└──────────────────────────────────────────┘
```

#### 데이터 구조

```typescript
interface CreditTransaction {
  id: string;
  userId: string;
  userName: string;
  amount: number;
  reason: 'purchase' | 'usage' | 'reward' | 'penalty' | 'refund';
  notes: string;
  balanceBefore: number;
  balanceAfter: number;
  adminId: string;
  createdAt: string;
}
```

---

### 💳 결제 관리 페이지 (`/admin/payments`)

#### 기능
- 결제 내역 조회
- 환급 요청 처리
- 결제 통계

#### 상태 표시

```
✅ 완료       (파란색)   - Stripe 결제 완료
⏳ 진행중     (노란색)   - Webhook 대기
⚠️ 환급요청   (주황색)   - 사용자 환급 요청
❌ 환급됨     (회색)     - 환급 처리 완료
🔴 실패       (빨간색)   - 결제 실패
```

#### 결제 상세 모달

```
┌──────────────────────────────────────────┐
│ 💳 결제 상세 정보                        ✕  │
├──────────────────────────────────────────┤
│                                          │
│ ID: PAY001                               │
│ 👤 사용자: 홍길동                        │
│ 💱 금액: 50,000원 → 500 크레딧         │
│ 📅 결제일: 2025-12-24 14:30            │
│ 📊 Stripe: ch_123456... | 카드 ****4242│
│                                          │
│ ┌─ 환급 섹션 ──────────────────────────┐ │
│ │ 상태: 환급요청 대기중                  │ │
│ │ [✓ 승인]  [✕ 거절]                   │ │
│ │ 메모: 실수로 중복 결제...             │ │
│ └──────────────────────────────────────┘ │
│                                          │
└──────────────────────────────────────────┘
```

#### 데이터 구조

```typescript
interface Payment {
  id: string;
  userId: string;
  amount: number;
  credits: number;
  status: 'completed' | 'pending' | 'failed' | 'refund_requested' | 'refunded';
  stripePaymentId: string;
  refundRequest?: {
    requestedAt: string;
    reason: string;
    status: 'pending' | 'approved' | 'rejected';
  };
  createdAt: string;
}
```

---

### 📋 감사 로그 페이지 (`/admin/logs`)

#### 기능
- 모든 관리자 작업 기록 조회
- 컴플라이언스 감시

#### 작업 유형

```
👤 사용자 관리    (생성, 수정, 삭제, 상태 변경)
💰 크레딧 관리    (입금, 차감, 조정)
💳 결제 관리      (환급 승인, 거절)
🔐 권한 관리      (역할 변경, 권한 수정)
```

#### 감사 로그 상세

```
┌──────────────────────────────────────────┐
│ 📋 작업 상세 정보                        ✕  │
├──────────────────────────────────────────┤
│                                          │
│ 작업: 사용자 상태 변경                   │
│ 시간: 2025-12-24 14:30:15               │
│ 관리자: 김관리 (admin_001)               │
│ 대상: 홍길동 (usr_001)                  │
│                                          │
│ 변경: 활성 → 비활성 (사유: 장기 미사용)  │
│ IP: 203.0.113.45                        │
│                                          │
└──────────────────────────────────────────┘
```

#### 데이터 구조

```typescript
interface AuditLog {
  id: string;
  adminId: string;
  adminName: string;
  action: 'create' | 'update' | 'delete' | 'approve' | 'reject';
  resourceType: 'user' | 'credit' | 'payment' | 'admin';
  resourceId: string;
  changes: Array<{
    field: string;
    oldValue: any;
    newValue: any;
  }>;
  reason: string;
  ipAddress: string;
  createdAt: string;
}
```

---

### 📊 대시보드 페이지 (`/admin/dashboard`)

#### 기능
- KPI 모니터링
- 매출 추이 시각화
- 사용자 활동 요약
- 최근 거래 조회

#### 레이아웃

```
┌─────────────────────────────────────────────────────┐
│ 📊 대시보드              [기간: 이번달 ▼]          │
├─────────────────────────────────────────────────────┤
│                                                      │
│ ┌─ KPI ────────────────────────────────────────────┐ │
│ │ 👥 총 사용자: 1,250명 (↑ 5%)                     │ │
│ │ 💰 월 매출: 2.5M원 (↑ 12%)                       │ │
│ │ 🎬 비디오: 1,845개 (↑ 8%)                        │ │
│ └──────────────────────────────────────────────────┘ │
│                                                      │
│ ┌─ 매출 추이 (차트) ─────────────────────────────────┐ │
│ │ [월별 선 그래프: 1월-12월]                       │ │
│ └──────────────────────────────────────────────────┘ │
│                                                      │
│ ┌─ 사용자 활동 ──────────────────────────────────────┐ │
│ │ 🔥 가장 활동적: 홍길동 (25 비디오)              │ │
│ │ 💤 장기 미접속: 김영희 (60일)                    │ │
│ │ 🆕 신규: 박철수 (2025-12-20)                    │ │
│ └──────────────────────────────────────────────────┘ │
│                                                      │
│ ┌─ 최근 거래 (최근 5개) ────────────────────────────┐ │
│ │ [결제] 홍길동 - 50,000원 (2시간 전)             │ │
│ │ [환급] 김영희 - 30,000원 (4시간 전)             │ │
│ └──────────────────────────────────────────────────┘ │
│                                                      │
└─────────────────────────────────────────────────────┘
```

#### 데이터 구조

```typescript
interface DashboardMetrics {
  period: 'today' | 'week' | 'month' | 'year';

  kpi: {
    totalUsers: number;
    monthlyRevenue: number;
    videosGenerated: number;
  };

  trends: {
    userGrowth: number;      // % (전월대비)
    revenueGrowth: number;   // % (전월대비)
    videoGrowth: number;     // % (전월대비)
  };

  chartData: {
    monthlyRevenue: Array<{ month: string; revenue: number }>;
    topUsers: Array<{ name: string; videos: number }>;
  };

  recentActivities: Array<{
    type: 'payment' | 'refund' | 'credit_adjust';
    user: string;
    amount: number;
    timestamp: string;
  }>;
}
```

---

## 컴포넌트 재사용 패턴

### 1. 폼 컴포넌트

```typescript
// lib/components/forms/UserForm.tsx
interface UserFormProps {
  user?: UserDetail;
  isModal?: boolean;
  onSubmit: (data: UserFormData) => Promise<void>;
  onCancel?: () => void;
}

export function UserForm({ user, isModal, onSubmit, onCancel }: UserFormProps) {
  // React Hook Form 사용
  // 유효성 검사
  // 모달/페이지 모두 사용 가능
}
```

### 2. 테이블 컴포넌트

```typescript
// lib/components/tables/UserTable.tsx
interface UserTableProps {
  users: UserListItem[];
  isLoading?: boolean;
  onRowClick: (user: UserListItem) => void;
  onEdit: (user: UserListItem) => void;
}

export function UserTable({ users, isLoading, onRowClick, onEdit }: UserTableProps) {
  // shadcn/ui Table 래핑
  // 정렬, 필터링 지원
}
```

### 3. 모달 컴포넌트

```typescript
// lib/components/modals/UserEditModal.tsx
interface UserEditModalProps {
  isOpen: boolean;
  user: UserDetail;
  onClose: () => void;
  onSave: (data: UserFormData) => Promise<void>;
}

export function UserEditModal({ isOpen, user, onClose, onSave }: UserEditModalProps) {
  // UserForm 컴포넌트 재사용
  // onSave 핸들러로 API 호출
}
```

### 4. 공통 UI 패턴

```typescript
// 페이지 레이아웃 (모든 관리 페이지)
<PageContainer title="회원 관리">
  <PageHeader>
    <SearchBar ... />
    <FilterButton ... />
    <SortButton ... />
    <ActionButton label="새 항목 추가" onClick={...} />
  </PageHeader>

  <PageContent>
    <DataTable ... />
    <Pagination ... />
  </PageContent>
</PageContainer>
```

---

## API 통합 가이드

### 1. API 호출 함수 구조

```typescript
// lib/api/users.ts
import axios from 'axios';

const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_BASE_URL,
  headers: {
    'Authorization': `Bearer ${getAuthToken()}`,
  },
});

// List
export async function getUsers(page: number, filters: UserFilters) {
  return api.get(`/admin/users`, { params: { page, ...filters } });
}

// Detail
export async function getUser(id: string) {
  return api.get(`/admin/users/${id}`);
}

// Update
export async function updateUser(id: string, data: UserFormData) {
  return api.put(`/admin/users/${id}`, data);
}

// Delete
export async function deleteUser(id: string) {
  return api.delete(`/admin/users/${id}`);
}
```

### 2. 커스텀 훅으로 데이터 페칭

```typescript
// lib/hooks/useUsers.ts
import useSWR from 'swr';

export function useUsers(page: number, filters: UserFilters) {
  const { data, error, isLoading, mutate } = useSWR(
    [`/admin/users`, page, filters],
    () => getUsers(page, filters),
    { revalidateOnFocus: false }
  );

  return {
    users: data?.data || [],
    total: data?.total || 0,
    isLoading,
    error,
    mutate, // 수동 갱신용
  };
}

export function useUser(id: string) {
  const { data, error, isLoading, mutate } = useSWR(
    id ? `/admin/users/${id}` : null,
    () => getUser(id)
  );

  return {
    user: data?.data,
    isLoading,
    error,
    mutate,
  };
}
```

### 3. 에러 처리

```typescript
// 일관된 에러 처리
try {
  await updateUser(id, formData);
  // 성공
  toast.success('사용자 정보가 저장되었습니다');
  mutate(); // 데이터 갱신
  onClose(); // 모달 닫기
} catch (error) {
  if (error.response?.status === 404) {
    toast.error('사용자를 찾을 수 없습니다');
  } else if (error.response?.status === 400) {
    toast.error('입력값이 유효하지 않습니다');
  } else {
    toast.error('오류가 발생했습니다. 다시 시도해주세요');
  }
}
```

---

## 개발 체크리스트

### Phase 1: 프로젝트 초기화 & 기본 구조 (3-5일)

- [ ] Next.js 프로젝트 생성
- [ ] shadcn/ui, TailwindCSS 설정
- [ ] TypeScript 타입 정의 (types/ 폴더)
- [ ] API 호출 함수 기본 구조 (lib/api/)
- [ ] 커스텀 훅 (useAuth, useApi)
- [ ] 라우팅 구조 구성 (app/ 폴더)
- [ ] 레이아웃 컴포넌트 (Header, Navigation)
- [ ] 환경 변수 설정 (.env.local)

### Phase 2: 인증 & 기본 기능 (5-7일)

- [ ] 로그인 페이지 구현
- [ ] JWT 토큰 저장/관리
- [ ] 인증 미들웨어 (AuthGuard)
- [ ] 로그아웃 기능
- [ ] 토큰 갱신 (refresh token)
- [ ] 에러 페이지 (404, 500)
- [ ] 로딩 스피너 컴포넌트

### Phase 3: 회원 관리 (5-7일)

- [ ] 회원 List 페이지
  - [ ] 테이블 구현
  - [ ] 검색 기능
  - [ ] 필터/정렬
  - [ ] 페이지네이션
- [ ] 회원 Detail 페이지
- [ ] 수정 모달
- [ ] 삭제 기능
- [ ] API 통합 테스트

### Phase 4: 크레딧 & 결제 관리 (4-5일)

- [ ] 크레딧 관리 페이지
  - [ ] 크레딧 List
  - [ ] 크레딧 조정 모달
- [ ] 결제 관리 페이지
  - [ ] 결제 List
  - [ ] 결제 상세 모달
  - [ ] 환급 처리 기능
- [ ] API 통합

### Phase 5: 감사 로그 & 대시보드 (3-4일)

- [ ] 감사 로그 페이지
- [ ] 대시보드 페이지
  - [ ] KPI 카드
  - [ ] 차트 (Chart.js 또는 Recharts)
  - [ ] 사용자 활동 요약
  - [ ] 최근 거래
- [ ] API 통합

### Phase 6: 테스트 & 배포 (3-4일)

- [ ] 단위 테스트 (Jest)
- [ ] 통합 테스트 (React Testing Library)
- [ ] DevTools MCP 검증 (전체 워크플로우)
- [ ] 성능 최적화
- [ ] 배포 준비
- [ ] 프로덕션 배포

---

## DevTools MCP 검증 방법

### 🔴 필수: 모든 기능은 DevTools MCP로 검증 필수

프론트엔드 개발 완료 후 반드시 Chrome DevTools MCP를 사용하여 다음을 검증합니다:

### Phase 1️⃣: UI 상호작용 준비

```
1. new_page() → Admin Dashboard 접속
2. take_screenshot() → 초기 상태 캡처
3. get_page_content() → HTML 구조 확인
4. locate_element("button[name='edit']") → 상호작용할 요소 식별
```

### Phase 2️⃣: UI 상호작용 실행

```
1. 검색 입력 → type_text()
2. 필터 클릭 → click()
3. 테이블 행 클릭 → click_at_coordinates()
4. 모달 열기 → click() [수정 버튼]
5. 폼 입력 → type_text() [모든 필드]
6. 저장 → click() [저장 버튼]
```

### Phase 3️⃣: 실시간 검증

```
✅ Visual Verification
   - take_screenshot() 후 UI 변화 확인
   - 데이터가 올바르게 표시되는지 확인

✅ No JavaScript Errors
   - list_console_messages() → 콘솔 에러 없음

✅ API Calls Correct
   - 올바른 API 엔드포인트 호출
   - 응답 상태 코드 200

✅ Data Rendering
   - 폼 필드에 올바른 값 표시
   - 테이블에 데이터 표시

✅ User Flow Complete
   - 모든 의도된 작업 완료
   - 페이지 상태 변화 확인

✅ Edge Cases Tested
   - 빈 검색 결과
   - 잘못된 입력값
   - 오류 상태

✅ Repeated 2-3 Times
   - 일관된 동작 확인
   - 간헐적 오류 없음
```

### Phase 4️⃣: 에러 처리 & 디버깅

```
❌ 타임아웃 오류
   → 타임아웃값을 5초 이상으로 증대

❌ 요소 미찾음
   → locate_element() 재확인
   → xpath/CSS 선택자 검증

❌ JavaScript 에러
   → list_console_messages() 확인
   → 근본 원인 파악 후 수정

❌ API 오류 (상태 코드 != 200)
   → 백엔드 API 확인
   → 요청 페이로드 검증
```

### Phase 5️⃣: JavaScript 실행 (최후 수단)

```typescript
// evaluate_script() → DOM 직접 조작
const result = await evaluate_script(`
  document.querySelector('button[name="edit"]').click();
  return document.body.innerHTML;
`);
```

### 검증 체크리스트 (7항목 모두 통과 필수)

```
1. ✅ Visual Verification: 스크린샷 확인
2. ✅ No JavaScript Errors: list_console_messages() 에러 없음
3. ✅ API Calls Correct: 올바른 API 호출 & 상태 200
4. ✅ Data Rendering: 올바른 데이터 표시
5. ✅ User Flow Complete: 모든 작업 완료
6. ✅ Edge Cases Tested: 예외 상황 테스트
7. ✅ Repeated 2-3 Times: 일관된 동작

→ 모두 통과 = "작업 완료" 선언 가능
```

---

## 마무리

이 설계 스펙은 Admin Dashboard의 완전한 시각적, 기술적, 기능적 요구사항을 정의합니다.

### 다음 단계

1. ✅ **설계 검증 완료** (현재 상태)
2. 🔄 **구현 시작** (Phase 1부터 Phase 6까지)
3. 📋 **DevTools MCP 검증** (각 Phase별)
4. 🚀 **배포**

### 질문이 있을 때

설계 중 불명확한 부분이 있으면 이 문서를 참조하거나, 추가 설명이 필요하면 피드백을 요청하세요.

---

**설계 완료일**: 2025-12-24
**검증 상태**: ✅ 사용자 승인 완료
**다음 계획**: Implementation Planning & Phase 1 시작

