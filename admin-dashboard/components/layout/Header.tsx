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
