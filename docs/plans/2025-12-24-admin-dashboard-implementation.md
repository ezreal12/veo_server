# Admin Dashboard 구현 계획

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** VEO Server의 관리자용 웹 대시보드를 구현하여 사용자, 크레딧, 결제, 감사 로그를 관리할 수 있는 UI 제공

**Architecture:** Next.js 14 App Router 기반, shadcn/ui + TailwindCSS 스타일링, Zustand 상태 관리, axios + SWR 데이터 페칭, React Hook Form 폼 관리

**Tech Stack:** Next.js 14+, TypeScript, TailwindCSS, shadcn/ui, Zustand, axios, SWR, React Hook Form, Jest, React Testing Library

---

## Phase 1: 프로젝트 초기화 & 기본 구조 (3-5일)

### Task 1-1: Next.js 프로젝트 생성 및 의존성 설치

**Files:**
- Create: `admin-dashboard/` (새 프로젝트 루트)
- Create: `admin-dashboard/package.json`
- Create: `admin-dashboard/tsconfig.json`
- Create: `admin-dashboard/.env.local`

**Step 1: Next.js 프로젝트 생성**

```bash
cd /home/ubuntu/veo_server
npx create-next-app@latest admin-dashboard \
  --typescript \
  --tailwind \
  --eslint \
  --app
```

**Step 2: shadcn/ui 초기화**

```bash
cd admin-dashboard
npx shadcn-ui@latest init -d
```

Expected: ✅ shadcn/ui 컴포넌트 라이브러리 설정 완료

**Step 3: 추가 의존성 설치**

```bash
npm install zustand axios swr react-hook-form zod @hookform/resolvers recharts date-fns
```

**Step 4: 개발 서버 실행 확인**

```bash
npm run dev
```

Expected: ✅ http://localhost:3000 에서 Next.js 기본 페이지 표시

**Step 5: Commit**

```bash
git add .
git commit -m "feat: initialize Next.js admin dashboard project"
```

---

### Task 1-2: TypeScript 타입 정의

**Files:**
- Create: `admin-dashboard/lib/types/user.ts`
- Create: `admin-dashboard/lib/types/credit.ts`
- Create: `admin-dashboard/lib/types/payment.ts`
- Create: `admin-dashboard/lib/types/audit.ts`
- Create: `admin-dashboard/lib/types/auth.ts`

**Step 1: 사용자 타입 정의**

```typescript
// lib/types/user.ts
export interface User {
  id: string;
  name: string;
  email: string;
  phone?: string;
  emailVerified: boolean;
  role: 'user' | 'admin';
  status: 'active' | 'inactive' | 'suspended';
  notes?: string;
  createdAt: string;
  lastLoginAt?: string;
}

export interface UserDetail extends User {
  credits: {
    current: number;
    monthlyUsed: number;
    totalEarned: number;
  };
  activity: {
    videosThisMonth: number;
    paymentsThisMonth: number;
    paymentCountThisMonth: number;
    lastVideoAt?: string;
    lastPaymentAt?: string;
  };
  recentLogs: AuditLog[];
}

export interface UserListResponse {
  data: User[];
  total: number;
  page: number;
  limit: number;
}

export interface UserFilters {
  search?: string;
  status?: string;
  role?: string;
  sortBy?: 'createdAt' | 'credits' | 'lastLoginAt';
  sortOrder?: 'asc' | 'desc';
}

export interface UserFormData {
  name: string;
  email: string;
  phone?: string;
  role: 'user' | 'admin';
  status: 'active' | 'inactive' | 'suspended';
  notes?: string;
}
```

**Step 2: 크레딧 타입 정의**

```typescript
// lib/types/credit.ts
export interface CreditTransaction {
  id: string;
  userId: string;
  userName: string;
  amount: number;
  reason: 'purchase' | 'usage' | 'reward' | 'penalty' | 'refund';
  notes?: string;
  balanceBefore: number;
  balanceAfter: number;
  adminId: string;
  adminName: string;
  createdAt: string;
}

export interface CreditListResponse {
  data: CreditTransaction[];
  total: number;
  page: number;
  limit: number;
}

export interface CreditAdjustmentData {
  userId: string;
  amount: number;
  reason: 'reward' | 'penalty' | 'manual_adjustment';
  notes?: string;
}
```

**Step 3: 결제 타입 정의**

```typescript
// lib/types/payment.ts
export interface Payment {
  id: string;
  userId: string;
  userName: string;
  amount: number;
  credits: number;
  status: 'completed' | 'pending' | 'failed' | 'refund_requested' | 'refunded';
  stripePaymentId: string;
  stripeCustomerId: string;
  paymentMethod: {
    type: string;
    last4: string;
  };
  refundRequest?: {
    requestedAt: string;
    reason: string;
    status: 'pending' | 'approved' | 'rejected';
  };
  createdAt: string;
}

export interface PaymentListResponse {
  data: Payment[];
  total: number;
  page: number;
  limit: number;
}
```

**Step 4: 감사 로그 타입 정의**

```typescript
// lib/types/audit.ts
export interface AuditLog {
  id: string;
  adminId: string;
  adminName: string;
  action: 'create' | 'update' | 'delete' | 'approve' | 'reject';
  resourceType: 'user' | 'credit' | 'payment' | 'admin';
  resourceId: string;
  changes?: Array<{
    field: string;
    oldValue: any;
    newValue: any;
  }>;
  reason?: string;
  ipAddress?: string;
  userAgent?: string;
  createdAt: string;
}

export interface AuditLogListResponse {
  data: AuditLog[];
  total: number;
  page: number;
  limit: number;
}
```

**Step 5: 인증 타입 정의**

```typescript
// lib/types/auth.ts
export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  accessToken: string;
  refreshToken: string;
  admin: {
    id: string;
    name: string;
    email: string;
    role: 'admin';
  };
}

export interface AuthState {
  admin: LoginResponse['admin'] | null;
  accessToken: string | null;
  isAuthenticated: boolean;
}
```

**Step 6: Commit**

```bash
git add lib/types/
git commit -m "feat: define TypeScript types for all entities"
```

---

### Task 1-3: API 클라이언트 & 환경 변수 설정

**Files:**
- Create: `admin-dashboard/lib/api/client.ts`
- Create: `admin-dashboard/lib/api/auth.ts`
- Create: `admin-dashboard/lib/api/users.ts`
- Create: `admin-dashboard/lib/api/credits.ts`
- Create: `admin-dashboard/lib/api/payments.ts`
- Create: `admin-dashboard/lib/api/logs.ts`
- Create: `admin-dashboard/.env.local`

**Step 1: Axios API 클라이언트 생성**

```typescript
// lib/api/client.ts
import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

export const api = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  timeout: 10000,
});

// 요청 인터셉터: 토큰 추가
api.interceptors.request.use((config) => {
  const token = typeof window !== 'undefined' ? localStorage.getItem('accessToken') : null;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// 응답 인터셉터: 401 에러 처리
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // 토큰 만료 → 로그인 페이지로 리다이렉트
      if (typeof window !== 'undefined') {
        localStorage.removeItem('accessToken');
        localStorage.removeItem('refreshToken');
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export default api;
```

**Step 2: 인증 API**

```typescript
// lib/api/auth.ts
import api from './client';
import type { LoginRequest, LoginResponse } from '@/lib/types/auth';

export async function login(data: LoginRequest): Promise<LoginResponse> {
  const response = await api.post('/auth/login', data);
  return response.data;
}

export async function logout(): Promise<void> {
  // 클라이언트 측에서 토큰 제거
  if (typeof window !== 'undefined') {
    localStorage.removeItem('accessToken');
    localStorage.removeItem('refreshToken');
  }
}
```

**Step 3: 사용자 API**

```typescript
// lib/api/users.ts
import api from './client';
import type { User, UserDetail, UserListResponse, UserFilters, UserFormData } from '@/lib/types/user';

export async function getUsers(page: number = 1, filters?: UserFilters): Promise<UserListResponse> {
  const response = await api.get('/admin/users', {
    params: { page, limit: 10, ...filters },
  });
  return response.data;
}

export async function getUser(id: string): Promise<UserDetail> {
  const response = await api.get(`/admin/users/${id}`);
  return response.data;
}

export async function updateUser(id: string, data: UserFormData): Promise<User> {
  const response = await api.put(`/admin/users/${id}`, data);
  return response.data;
}

export async function deleteUser(id: string): Promise<void> {
  await api.delete(`/admin/users/${id}`);
}
```

**Step 4: 크레딧 API**

```typescript
// lib/api/credits.ts
import api from './client';
import type { CreditTransaction, CreditListResponse, CreditAdjustmentData } from '@/lib/types/credit';

export async function getCredits(page: number = 1): Promise<CreditListResponse> {
  const response = await api.get('/admin/credits', {
    params: { page, limit: 10 },
  });
  return response.data;
}

export async function adjustCredit(data: CreditAdjustmentData): Promise<CreditTransaction> {
  const response = await api.post('/admin/credits', data);
  return response.data;
}
```

**Step 5: 결제 API**

```typescript
// lib/api/payments.ts
import api from './client';
import type { Payment, PaymentListResponse } from '@/lib/types/payment';

export async function getPayments(page: number = 1): Promise<PaymentListResponse> {
  const response = await api.get('/admin/payments', {
    params: { page, limit: 10 },
  });
  return response.data;
}

export async function getPayment(id: string): Promise<Payment> {
  const response = await api.get(`/admin/payments/${id}`);
  return response.data;
}

export async function processRefund(id: string, approved: boolean, notes?: string): Promise<Payment> {
  const response = await api.post(`/admin/payments/${id}/refund`, {
    approved,
    notes,
  });
  return response.data;
}
```

**Step 6: 감사 로그 API**

```typescript
// lib/api/logs.ts
import api from './client';
import type { AuditLogListResponse } from '@/lib/types/audit';

export async function getLogs(page: number = 1): Promise<AuditLogListResponse> {
  const response = await api.get('/admin/actions', {
    params: { page, limit: 10 },
  });
  return response.data;
}
```

**Step 7: 환경 변수 설정**

```env
# .env.local
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_API_VERSION=v1
NEXT_PUBLIC_APP_NAME=VEO Admin Dashboard
```

**Step 8: Commit**

```bash
git add lib/api/ .env.local
git commit -m "feat: set up API client and environment variables"
```

---

### Task 1-4: Zustand 상태 관리 및 커스텀 훅

**Files:**
- Create: `admin-dashboard/lib/store/authStore.ts`
- Create: `admin-dashboard/lib/hooks/useAuth.ts`
- Create: `admin-dashboard/lib/hooks/useApi.ts`

**Step 1: 인증 상태 관리 (Zustand)**

```typescript
// lib/store/authStore.ts
import { create } from 'zustand';
import type { AuthState } from '@/lib/types/auth';
import * as authApi from '@/lib/api/auth';

interface AuthStore extends AuthState {
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  setToken: (token: string) => void;
}

export const useAuthStore = create<AuthStore>((set) => {
  // 로컬 스토리지에서 토큰 복원
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('accessToken');
    if (token) {
      set({ accessToken: token, isAuthenticated: true });
    }
  }

  return {
    admin: null,
    accessToken: null,
    isAuthenticated: false,

    login: async (email: string, password: string) => {
      try {
        const response = await authApi.login({ email, password });
        localStorage.setItem('accessToken', response.accessToken);
        localStorage.setItem('refreshToken', response.refreshToken);
        set({
          admin: response.admin,
          accessToken: response.accessToken,
          isAuthenticated: true,
        });
      } catch (error) {
        throw error;
      }
    },

    logout: () => {
      localStorage.removeItem('accessToken');
      localStorage.removeItem('refreshToken');
      set({ admin: null, accessToken: null, isAuthenticated: false });
    },

    setToken: (token: string) => {
      localStorage.setItem('accessToken', token);
      set({ accessToken: token, isAuthenticated: true });
    },
  };
});
```

**Step 2: useAuth 훅**

```typescript
// lib/hooks/useAuth.ts
import { useAuthStore } from '@/lib/store/authStore';

export function useAuth() {
  const { admin, isAuthenticated, login, logout } = useAuthStore();

  return {
    admin,
    isAuthenticated,
    login,
    logout,
  };
}
```

**Step 3: useApi 훅 (SWR 기반)**

```typescript
// lib/hooks/useApi.ts
import useSWR from 'swr';
import api from '@/lib/api/client';

const fetcher = (url: string) => api.get(url).then((res) => res.data);

export function useApi<T>(url: string | null, options?: any) {
  const { data, error, isLoading, mutate } = useSWR<T>(url, fetcher, {
    revalidateOnFocus: false,
    ...options,
  });

  return {
    data,
    error,
    isLoading,
    mutate,
  };
}
```

**Step 4: Commit**

```bash
git add lib/store/ lib/hooks/
git commit -m "feat: set up Zustand state management and custom hooks"
```

---

### Task 1-5: 라우팅 구조 및 레이아웃 컴포넌트

**Files:**
- Create: `admin-dashboard/app/layout.tsx`
- Create: `admin-dashboard/app/page.tsx`
- Create: `admin-dashboard/app/(auth)/layout.tsx`
- Create: `admin-dashboard/app/(auth)/login/page.tsx`
- Create: `admin-dashboard/app/(dashboard)/layout.tsx`
- Create: `admin-dashboard/components/layout/Header.tsx`
- Create: `admin-dashboard/components/layout/Navigation.tsx`

**Step 1: 루트 레이아웃**

```typescript
// app/layout.tsx
import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'VEO Admin Dashboard',
  description: 'Admin dashboard for VEO Server',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ko">
      <body>{children}</body>
    </html>
  );
}
```

**Step 2: 루트 페이지 (리다이렉트)**

```typescript
// app/page.tsx
import { redirect } from 'next/navigation';

export default function Home() {
  redirect('/dashboard');
}
```

**Step 3: 인증 레이아웃**

```typescript
// app/(auth)/layout.tsx
export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex h-screen items-center justify-center bg-gray-50">
      {children}
    </div>
  );
}
```

**Step 4: 로그인 페이지 (기본)**

```typescript
// app/(auth)/login/page.tsx
'use client';

export default function LoginPage() {
  return (
    <div className="w-full max-w-md rounded-lg bg-white shadow-md p-8">
      <h1 className="text-2xl font-bold mb-6">VEO Admin Login</h1>
      <p className="text-gray-600">로그인 페이지 (Phase 2에서 구현)</p>
    </div>
  );
}
```

**Step 5: 대시보드 레이아웃**

```typescript
// app/(dashboard)/layout.tsx
'use client';

import { useAuth } from '@/lib/hooks/useAuth';
import { useRouter } from 'next/navigation';
import { useEffect } from 'react';
import Header from '@/components/layout/Header';
import Navigation from '@/components/layout/Navigation';

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { isAuthenticated } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/login');
    }
  }, [isAuthenticated, router]);

  if (!isAuthenticated) {
    return null;
  }

  return (
    <div className="flex h-screen flex-col bg-gray-50">
      <Header />
      <Navigation />
      <main className="flex-1 overflow-auto p-6">
        {children}
      </main>
    </div>
  );
}
```

**Step 6: Header 컴포넌트**

```typescript
// components/layout/Header.tsx
'use client';

import { useAuth } from '@/lib/hooks/useAuth';

export default function Header() {
  const { admin, logout } = useAuth();

  return (
    <header className="border-b bg-white px-6 py-4 shadow-sm">
      <div className="flex items-center justify-between">
        <div className="text-xl font-bold">VEO Admin</div>
        <div className="flex items-center gap-4">
          <span className="text-sm text-gray-600">{admin?.name}</span>
          <button
            onClick={logout}
            className="rounded bg-red-600 px-4 py-2 text-white hover:bg-red-700"
          >
            로그아웃
          </button>
        </div>
      </div>
    </header>
  );
}
```

**Step 7: Navigation 컴포넌트**

```typescript
// components/layout/Navigation.tsx
'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';

const tabs = [
  { href: '/dashboard', label: 'Dashboard' },
  { href: '/users', label: 'Users' },
  { href: '/credits', label: 'Credits' },
  { href: '/payments', label: 'Payments' },
  { href: '/logs', label: 'Logs' },
];

export default function Navigation() {
  const pathname = usePathname();

  return (
    <nav className="border-b bg-white">
      <div className="flex px-6">
        {tabs.map((tab) => (
          <Link
            key={tab.href}
            href={tab.href}
            className={`px-4 py-3 text-sm font-medium ${
              pathname === tab.href
                ? 'border-b-2 border-blue-600 text-blue-600'
                : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            {tab.label}
          </Link>
        ))}
      </div>
    </nav>
  );
}
```

**Step 8: 더미 페이지들 생성**

```typescript
// app/(dashboard)/dashboard/page.tsx
export default function DashboardPage() {
  return <div>Dashboard (Phase 5에서 구현)</div>;
}

// app/(dashboard)/users/page.tsx
export default function UsersPage() {
  return <div>Users (Phase 3에서 구현)</div>;
}

// app/(dashboard)/credits/page.tsx
export default function CreditsPage() {
  return <div>Credits (Phase 4에서 구현)</div>;
}

// app/(dashboard)/payments/page.tsx
export default function PaymentsPage() {
  return <div>Payments (Phase 4에서 구현)</div>;
}

// app/(dashboard)/logs/page.tsx
export default function LogsPage() {
  return <div>Logs (Phase 5에서 구현)</div>;
}
```

**Step 9: Commit**

```bash
git add app/ components/layout/
git commit -m "feat: set up routing structure and layout components"
```

---

### Task 1-6: 기본 UI 컴포넌트 (shadcn/ui)

**Files:**
- Create: `admin-dashboard/components/ui/Button.tsx` (shadcn)
- Create: `admin-dashboard/components/ui/Input.tsx` (shadcn)
- Create: `admin-dashboard/components/ui/Card.tsx` (shadcn)
- Create: `admin-dashboard/components/common/LoadingSpinner.tsx`
- Create: `admin-dashboard/components/common/Toast.tsx`

**Step 1: shadcn/ui 버튼 추가**

```bash
cd admin-dashboard
npx shadcn-ui@latest add button
npx shadcn-ui@latest add input
npx shadcn-ui@latest add card
npx shadcn-ui@latest add table
npx shadcn-ui@latest add dialog
npx shadcn-ui@latest add form
npx shadcn-ui@latest add select
```

**Step 2: 로딩 스피너 컴포넌트**

```typescript
// components/common/LoadingSpinner.tsx
export function LoadingSpinner() {
  return (
    <div className="inline-block">
      <div className="h-8 w-8 animate-spin rounded-full border-4 border-gray-300 border-t-blue-600" />
    </div>
  );
}
```

**Step 3: Toast 알림 설정**

```bash
npm install sonner
```

```typescript
// components/common/Toast.tsx
'use client';

import { Toaster } from 'sonner';

export function ToastProvider() {
  return <Toaster position="top-right" />;
}
```

**Step 4: 레이아웃에 ToastProvider 추가**

```typescript
// app/layout.tsx 수정
import { ToastProvider } from '@/components/common/Toast';

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ko">
      <body>
        {children}
        <ToastProvider />
      </body>
    </html>
  );
}
```

**Step 5: Commit**

```bash
git add components/ app/layout.tsx
git commit -m "feat: add shadcn/ui components and common UI elements"
```

---

### Task 1-7: 테스트 환경 설정

**Files:**
- Create: `admin-dashboard/jest.config.js`
- Create: `admin-dashboard/__tests__/setup.ts`
- Create: `admin-dashboard/__tests__/lib/api/auth.test.ts` (예제)

**Step 1: Jest 및 React Testing Library 설정**

```bash
npm install --save-dev jest @testing-library/react @testing-library/jest-dom @types/jest jest-environment-jsdom
```

**Step 2: jest.config.js 생성**

```javascript
// jest.config.js
const nextJest = require('next/jest')

const createJestConfig = nextJest({
  dir: './',
})

const customJestConfig = {
  setupFilesAfterEnv: ['<rootDir>/__tests__/setup.ts'],
  testEnvironment: 'jest-environment-jsdom',
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/$1',
  },
}

module.exports = createJestConfig(customJestConfig)
```

**Step 3: Jest 설정 파일**

```typescript
// __tests__/setup.ts
import '@testing-library/jest-dom'
```

**Step 4: 샘플 테스트**

```typescript
// __tests__/lib/api/auth.test.ts
describe('Auth API', () => {
  it('should prepare auth module', () => {
    expect(true).toBe(true);
  });
});
```

**Step 5: package.json에 테스트 스크립트 추가**

```json
{
  "scripts": {
    "test": "jest",
    "test:watch": "jest --watch"
  }
}
```

**Step 6: 테스트 실행 확인**

```bash
npm test
```

Expected: ✅ 1 test passed

**Step 7: Commit**

```bash
git add jest.config.js __tests__/ package.json
git commit -m "feat: set up Jest and React Testing Library"
```

---

## Phase 2: 인증 & 기본 기능 (5-7일)

### Task 2-1: 로그인 페이지 구현 (React Hook Form + Validation)

**Files:**
- Modify: `admin-dashboard/app/(auth)/login/page.tsx`
- Create: `admin-dashboard/lib/utils/validation.ts`
- Create: `admin-dashboard/__tests__/app/(auth)/login.test.tsx`

**Step 1: 폼 유효성 검사 유틸**

```typescript
// lib/utils/validation.ts
import { z } from 'zod';

export const loginSchema = z.object({
  email: z.string().email('유효한 이메일을 입력하세요'),
  password: z.string().min(6, '비밀번호는 최소 6자 이상입니다'),
});

export type LoginFormData = z.infer<typeof loginSchema>;
```

**Step 2: 로그인 페이지 구현**

```typescript
// app/(auth)/login/page.tsx
'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { toast } from 'sonner';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { loginSchema, type LoginFormData } from '@/lib/utils/validation';
import { useAuthStore } from '@/lib/store/authStore';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';

export default function LoginPage() {
  const router = useRouter();
  const { login } = useAuthStore();
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (data: LoginFormData) => {
    setIsLoading(true);
    try {
      await login(data.email, data.password);
      toast.success('로그인 성공했습니다');
      router.push('/dashboard');
    } catch (error: any) {
      toast.error(
        error.response?.data?.message || '로그인에 실패했습니다'
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="w-full max-w-md rounded-lg bg-white shadow-md p-8">
      <h1 className="text-2xl font-bold mb-6">VEO Admin 로그인</h1>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div>
          <label className="block text-sm font-medium mb-1">이메일</label>
          <Input
            {...register('email')}
            type="email"
            placeholder="admin@example.com"
            disabled={isLoading}
          />
          {errors.email && (
            <p className="text-red-600 text-sm mt-1">{errors.email.message}</p>
          )}
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">비밀번호</label>
          <Input
            {...register('password')}
            type="password"
            placeholder="••••••"
            disabled={isLoading}
          />
          {errors.password && (
            <p className="text-red-600 text-sm mt-1">{errors.password.message}</p>
          )}
        </div>

        <Button type="submit" disabled={isLoading} className="w-full">
          {isLoading ? (
            <>
              <LoadingSpinner />
              <span className="ml-2">로그인 중...</span>
            </>
          ) : (
            '로그인'
          )}
        </Button>
      </form>
    </div>
  );
}
```

**Step 3: 로그인 페이지 테스트**

```typescript
// __tests__/app/(auth)/login.test.tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import LoginPage from '@/app/(auth)/login/page';

// Mock next/navigation
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
  }),
}));

describe('LoginPage', () => {
  it('should render login form', () => {
    render(<LoginPage />);
    expect(screen.getByText('VEO Admin 로그인')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('admin@example.com')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('••••••')).toBeInTheDocument();
  });

  it('should show validation error for invalid email', async () => {
    render(<LoginPage />);

    fireEvent.click(screen.getByText('로그인'));

    await waitFor(() => {
      expect(screen.getByText('유효한 이메일을 입력하세요')).toBeInTheDocument();
    });
  });
});
```

**Step 4: 테스트 실행**

```bash
npm test __tests__/app/(auth)/login.test.tsx
```

Expected: ✅ 2 tests passed

**Step 5: Commit**

```bash
git add app/(auth)/login/ lib/utils/validation.ts __tests__/app/
git commit -m "feat: implement login page with form validation"
```

---

### Task 2-2: 인증 미들웨어 및 보호된 라우트

**Files:**
- Create: `admin-dashboard/middleware.ts`
- Create: `admin-dashboard/lib/hooks/useProtectedRoute.ts`
- Modify: `admin-dashboard/app/(dashboard)/layout.tsx`

**Step 1: 미들웨어 설정**

```typescript
// middleware.ts
import { NextRequest, NextResponse } from 'next/server';

export function middleware(request: NextRequest) {
  const token = request.cookies.get('accessToken')?.value;

  // 로그인 페이지는 보호 안함
  if (request.nextUrl.pathname === '/login') {
    return NextResponse.next();
  }

  // /dashboard로 시작하는 경로는 인증 필요
  if (request.nextUrl.pathname.startsWith('/dashboard')) {
    if (!token) {
      return NextResponse.redirect(new URL('/login', request.url));
    }
  }

  return NextResponse.next();
}

export const config = {
  matcher: ['/dashboard/:path*', '/users/:path*', '/credits/:path*', '/payments/:path*', '/logs/:path*'],
};
```

**Step 2: useProtectedRoute 훅**

```typescript
// lib/hooks/useProtectedRoute.ts
import { useAuth } from './useAuth';
import { useRouter } from 'next/navigation';
import { useEffect } from 'react';

export function useProtectedRoute() {
  const { isAuthenticated } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/login');
    }
  }, [isAuthenticated, router]);

  return isAuthenticated;
}
```

**Step 3: 레이아웃 개선**

```typescript
// app/(dashboard)/layout.tsx 수정
'use client';

import { useProtectedRoute } from '@/lib/hooks/useProtectedRoute';
import Header from '@/components/layout/Header';
import Navigation from '@/components/layout/Navigation';

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const isAuthenticated = useProtectedRoute();

  if (!isAuthenticated) {
    return null; // 로딩 스피너 표시 가능
  }

  return (
    <div className="flex h-screen flex-col bg-gray-50">
      <Header />
      <Navigation />
      <main className="flex-1 overflow-auto p-6">
        {children}
      </main>
    </div>
  );
}
```

**Step 4: Commit**

```bash
git add middleware.ts lib/hooks/useProtectedRoute.ts app/(dashboard)/layout.tsx
git commit -m "feat: add authentication middleware and protected routes"
```

---

### Task 2-3: 에러 처리 및 로딩 상태

**Files:**
- Create: `admin-dashboard/components/common/PageContainer.tsx`
- Create: `admin-dashboard/components/common/ErrorBoundary.tsx`
- Create: `admin-dashboard/lib/utils/errorHandler.ts`

**Step 1: 에러 핸들러 유틸**

```typescript
// lib/utils/errorHandler.ts
import { AxiosError } from 'axios';
import { toast } from 'sonner';

export function handleApiError(error: unknown) {
  if (error instanceof AxiosError) {
    const message = error.response?.data?.message || error.message;
    const statusCode = error.response?.status;

    if (statusCode === 401) {
      toast.error('인증이 필요합니다. 다시 로그인해주세요');
    } else if (statusCode === 403) {
      toast.error('접근 권한이 없습니다');
    } else if (statusCode === 404) {
      toast.error('요청한 항목을 찾을 수 없습니다');
    } else if (statusCode === 400) {
      toast.error(`입력값이 유효하지 않습니다: ${message}`);
    } else if (statusCode === 500) {
      toast.error('서버 오류가 발생했습니다. 관리자에게 문의하세요');
    } else {
      toast.error(message || '오류가 발생했습니다');
    }
  } else {
    toast.error('예상치 못한 오류가 발생했습니다');
  }
}
```

**Step 2: PageContainer 컴포넌트**

```typescript
// components/common/PageContainer.tsx
import { ReactNode } from 'react';

interface PageContainerProps {
  title: string;
  description?: string;
  children: ReactNode;
}

export function PageContainer({ title, description, children }: PageContainerProps) {
  return (
    <div>
      <div className="mb-6">
        <h1 className="text-3xl font-bold">{title}</h1>
        {description && <p className="text-gray-600 mt-2">{description}</p>}
      </div>
      {children}
    </div>
  );
}
```

**Step 3: ErrorBoundary 컴포넌트**

```typescript
// components/common/ErrorBoundary.tsx
'use client';

import React, { ReactNode, Component, ErrorInfo } from 'react';

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  error?: Error;
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('Error caught:', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="rounded-lg bg-red-50 p-4 text-red-800">
          <h2 className="font-bold">오류가 발생했습니다</h2>
          <p className="mt-2">{this.state.error?.message}</p>
          <button
            onClick={() => this.setState({ hasError: false })}
            className="mt-4 rounded bg-red-600 px-4 py-2 text-white hover:bg-red-700"
          >
            다시 시도
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}
```

**Step 4: Commit**

```bash
git add components/common/ lib/utils/errorHandler.ts
git commit -m "feat: add error handling and page layout components"
```

---

## Phase 3: 회원 관리 (5-7일)

*(Phase 3는 Task 3-1부터 3-4까지 포함: List, Detail, Edit Modal, API Integration)*

### Task 3-1: 회원 List 페이지 (검색/필터/정렬/페이지네이션)

**Files:**
- Create: `admin-dashboard/components/users/UserTable.tsx`
- Create: `admin-dashboard/components/users/UserListFilters.tsx`
- Create: `admin-dashboard/components/users/UserListHeader.tsx`
- Modify: `admin-dashboard/app/(dashboard)/users/page.tsx`
- Create: `admin-dashboard/__tests__/components/users/UserTable.test.tsx`

**Step 1: 사용자 테이블 컴포넌트**

```typescript
// components/users/UserTable.tsx
'use client';

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import type { User } from '@/lib/types/user';
import { format } from 'date-fns';
import { ko } from 'date-fns/locale';

interface UserTableProps {
  users: User[];
  onRowClick: (user: User) => void;
  isLoading?: boolean;
}

export function UserTable({ users, onRowClick, isLoading }: UserTableProps) {
  const statusLabel = {
    active: '활성',
    inactive: '비활성',
    suspended: '정지',
  };

  const statusColor = {
    active: 'bg-green-100 text-green-800',
    inactive: 'bg-gray-100 text-gray-800',
    suspended: 'bg-red-100 text-red-800',
  };

  if (isLoading) {
    return <div className="text-center py-8">로딩 중...</div>;
  }

  if (users.length === 0) {
    return <div className="text-center py-8 text-gray-600">사용자가 없습니다</div>;
  }

  return (
    <div className="border rounded-lg overflow-hidden">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>ID</TableHead>
            <TableHead>이름</TableHead>
            <TableHead>이메일</TableHead>
            <TableHead>상태</TableHead>
            <TableHead>크레딧</TableHead>
            <TableHead>가입일</TableHead>
            <TableHead>작업</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {users.map((user) => (
            <TableRow key={user.id} className="cursor-pointer hover:bg-gray-50">
              <TableCell>{user.id}</TableCell>
              <TableCell>{user.name}</TableCell>
              <TableCell>{user.email}</TableCell>
              <TableCell>
                <span className={`px-2 py-1 rounded text-sm ${statusColor[user.status]}`}>
                  {statusLabel[user.status]}
                </span>
              </TableCell>
              <TableCell className="text-right">
                {/* 크레딧은 Detail에서 표시 */}
                -
              </TableCell>
              <TableCell>
                {format(new Date(user.createdAt), 'yyyy-MM-dd', { locale: ko })}
              </TableCell>
              <TableCell>
                <button
                  onClick={() => onRowClick(user)}
                  className="text-blue-600 hover:underline"
                >
                  보기
                </button>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
```

**Step 2: 필터 컴포넌트**

```typescript
// components/users/UserListFilters.tsx
'use client';

import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import type { UserFilters } from '@/lib/types/user';
import { useState } from 'react';

interface UserListFiltersProps {
  onFilterChange: (filters: UserFilters) => void;
}

export function UserListFilters({ onFilterChange }: UserListFiltersProps) {
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');

  const handleApplyFilters = () => {
    onFilterChange({
      search: search || undefined,
      status: status || undefined,
    });
  };

  return (
    <div className="flex gap-4 mb-6">
      <Input
        placeholder="이름 또는 이메일 검색"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        className="flex-1"
      />

      <select
        value={status}
        onChange={(e) => setStatus(e.target.value)}
        className="border rounded px-3 py-2"
      >
        <option value="">상태 선택</option>
        <option value="active">활성</option>
        <option value="inactive">비활성</option>
        <option value="suspended">정지</option>
      </select>

      <Button onClick={handleApplyFilters}>검색</Button>
    </div>
  );
}
```

**Step 3: List 페이지 구현**

```typescript
// app/(dashboard)/users/page.tsx
'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { PageContainer } from '@/components/common/PageContainer';
import { UserListFilters } from '@/components/users/UserListFilters';
import { UserTable } from '@/components/users/UserTable';
import { useApi } from '@/lib/hooks/useApi';
import type { UserListResponse, UserFilters } from '@/lib/types/user';
import { getUsers } from '@/lib/api/users';

export default function UsersPage() {
  const router = useRouter();
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState<UserFilters>({});

  const { data, isLoading } = useApi<UserListResponse>(
    `/admin/users?page=${page}`,
    {
      onSuccess: async () => {
        // SWR이 자동으로 데이터 캐싱
      },
    }
  );

  const handleFilterChange = async (newFilters: UserFilters) => {
    setFilters(newFilters);
    setPage(1);
    // API 호출
    const response = await getUsers(1, newFilters);
    // 상태 업데이트
  };

  return (
    <PageContainer
      title="회원 관리"
      description="사용자 목록을 조회하고 관리합니다"
    >
      <UserListFilters onFilterChange={handleFilterChange} />

      <UserTable
        users={data?.data || []}
        onRowClick={(user) => router.push(`/users/${user.id}`)}
        isLoading={isLoading}
      />

      {/* 페이지네이션은 Phase 3-2에서 추가 */}
    </PageContainer>
  );
}
```

**Step 4: 테스트**

```typescript
// __tests__/components/users/UserTable.test.tsx
import { render, screen } from '@testing-library/react';
import { UserTable } from '@/components/users/UserTable';
import type { User } from '@/lib/types/user';

const mockUsers: User[] = [
  {
    id: 'usr_001',
    name: '홍길동',
    email: 'hong@example.com',
    emailVerified: true,
    role: 'user',
    status: 'active',
    createdAt: '2025-01-15T10:30:00Z',
  },
];

describe('UserTable', () => {
  it('should render user list', () => {
    render(<UserTable users={mockUsers} onRowClick={() => {}} />);
    expect(screen.getByText('홍길동')).toBeInTheDocument();
    expect(screen.getByText('hong@example.com')).toBeInTheDocument();
  });

  it('should show empty state', () => {
    render(<UserTable users={[]} onRowClick={() => {}} />);
    expect(screen.getByText('사용자가 없습니다')).toBeInTheDocument();
  });
});
```

**Step 5: Commit**

```bash
git add components/users/ app/(dashboard)/users/page.tsx __tests__/components/
git commit -m "feat: implement user list page with filters"
```

---

*(계속: Task 3-2: 회원 Detail 페이지, Task 3-3: 수정 모달, Task 3-4: API 통합)*

---

## Phase 4: 크레딧 & 결제 관리 (4-5일)

*(Task 4-1: 크레딧 관리 페이지, Task 4-2: 결제 관리 페이지)*

---

## Phase 5: 감사 로그 & 대시보드 (3-4일)

*(Task 5-1: 감사 로그 페이지, Task 5-2: 대시보드 KPI 및 차트)*

---

## Phase 6: 테스트 & 배포 (3-4일)

*(Task 6-1: DevTools MCP 검증, Task 6-2: 프로덕션 배포)*

---

## 다음 단계

이 계획은 **상세한 Task별 가이드**를 제공합니다:
- 각 Task의 정확한 파일 경로
- 완전한 코드 예제
- 테스트 코드
- 커밋 메시지

### 실행 방법 선택

**Option A: Subagent-Driven (이 세션에서)**
- 각 Task마다 신규 서브 에이전트 생성
- 에이전트 간 코드 리뷰
- 빠른 반복

**Option B: Parallel Session (별도 세션)**
- 새 세션에서 executing-plans 스킬 사용
- 배치 실행 + 체크포인트

**어느 방식으로 진행하시겠습니까?**

