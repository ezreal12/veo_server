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

  const handleFilterChange = () => {
    onFilterChange({
      search: search || undefined,
      status: status || undefined,
    });
  };

  const handleReset = () => {
    setSearch('');
    setStatus('');
    onFilterChange({});
  };

  return (
    <div className="mb-6 space-y-4 rounded-lg border bg-white p-4">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div>
          <label className="block text-sm font-medium mb-1">검색 (이름/이메일)</label>
          <Input
            placeholder="이름 또는 이메일..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') handleFilterChange();
            }}
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">상태</label>
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="w-full px-3 py-2 border rounded-md text-sm"
          >
            <option value="">모두</option>
            <option value="active">활성</option>
            <option value="inactive">비활성</option>
            <option value="suspended">정지</option>
          </select>
        </div>
      </div>
      <div className="flex gap-2">
        <Button onClick={handleFilterChange} className="bg-blue-600 hover:bg-blue-700">
          필터 적용
        </Button>
        <Button onClick={handleReset} className="bg-white text-gray-700 border border-gray-300 hover:bg-gray-50">
          초기화
        </Button>
      </div>
    </div>
  );
}
