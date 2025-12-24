// app/(dashboard)/layout.tsx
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
