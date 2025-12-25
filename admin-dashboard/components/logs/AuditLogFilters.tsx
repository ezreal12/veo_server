// components/logs/AuditLogFilters.tsx
'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

interface AuditLogFiltersProps {
  onFilterChange: (filters: { admin?: string; action?: string; resourceType?: string }) => void;
}

export function AuditLogFilters({ onFilterChange }: AuditLogFiltersProps) {
  const [admin, setAdmin] = useState('');
  const [action, setAction] = useState('');
  const [resourceType, setResourceType] = useState('');

  const handleApplyFilters = () => {
    onFilterChange({
      admin: admin || undefined,
      action: action || undefined,
      resourceType: resourceType || undefined,
    });
  };

  const handleReset = () => {
    setAdmin('');
    setAction('');
    setResourceType('');
    onFilterChange({});
  };

  return (
    <div className="mb-6 space-y-4 rounded-lg border bg-white p-4">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div>
          <label className="block text-sm font-medium mb-1">관리자 ID</label>
          <Input
            placeholder="관리자 ID..."
            value={admin}
            onChange={(e) => setAdmin(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') handleApplyFilters();
            }}
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">작업</label>
          <select
            value={action}
            onChange={(e) => setAction(e.target.value)}
            className="w-full px-3 py-2 border rounded-md text-sm"
          >
            <option value="">모두</option>
            <option value="create">생성</option>
            <option value="update">수정</option>
            <option value="delete">삭제</option>
            <option value="approve">승인</option>
            <option value="reject">거부</option>
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">대상 타입</label>
          <select
            value={resourceType}
            onChange={(e) => setResourceType(e.target.value)}
            className="w-full px-3 py-2 border rounded-md text-sm"
          >
            <option value="">모두</option>
            <option value="user">사용자</option>
            <option value="payment">결제</option>
            <option value="credit">크레딧</option>
            <option value="admin">관리자</option>
          </select>
        </div>
      </div>
      <div className="flex gap-2">
        <Button onClick={handleApplyFilters} className="bg-blue-600 hover:bg-blue-700">
          필터 적용
        </Button>
        <Button onClick={handleReset} className="border border-gray-300 text-gray-700 hover:bg-gray-100 bg-white">
          초기화
        </Button>
      </div>
    </div>
  );
}
