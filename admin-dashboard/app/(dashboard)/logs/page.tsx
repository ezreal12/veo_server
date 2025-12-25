// app/(dashboard)/logs/page.tsx
'use client';

import { useState, useEffect } from 'react';
import { PageContainer } from '@/components/common/PageContainer';
import { AuditLogTable } from '@/components/logs/AuditLogTable';
import { AuditLogFilters } from '@/components/logs/AuditLogFilters';
import { getLogs } from '@/lib/api/logs';
import type { AuditLogListResponse } from '@/lib/types/audit';
import { handleApiError } from '@/lib/utils/errorHandler';

export default function LogsPage() {
  const [logs, setLogs] = useState<AuditLogListResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);
  const pageSize = 10;

  const fetchLogs = async (page: number) => {
    setIsLoading(true);
    try {
      const response = await getLogs(page);
      setLogs(response);
    } catch (error) {
      handleApiError(error);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs(currentPage);
  }, [currentPage]);

  const handleFilterChange = () => {
    setCurrentPage(1);
    fetchLogs(1);
  };

  const totalPages = logs ? Math.ceil(logs.total / pageSize) : 0;

  return (
    <PageContainer
      title="감사 로그"
      description="관리자의 모든 작업을 기록하고 추적합니다."
    >
      <div className="space-y-6">
        {/* 필터 */}
        <AuditLogFilters onFilterChange={handleFilterChange} />

        {/* 로그 테이블 */}
        <AuditLogTable logs={logs?.data || []} isLoading={isLoading} />

        {/* 페이지네이션 */}
        {logs && totalPages > 1 && (
          <div className="flex justify-center gap-2">
            <button
              onClick={() => setCurrentPage((p) => Math.max(p - 1, 1))}
              disabled={currentPage === 1}
              className="px-4 py-2 border rounded hover:bg-gray-100 disabled:opacity-50"
            >
              이전
            </button>
            <div className="flex items-center gap-2">
              <span className="text-sm">
                페이지 {currentPage} / {totalPages}
              </span>
            </div>
            <button
              onClick={() => setCurrentPage((p) => Math.min(p + 1, totalPages))}
              disabled={currentPage === totalPages}
              className="px-4 py-2 border rounded hover:bg-gray-100 disabled:opacity-50"
            >
              다음
            </button>
          </div>
        )}
      </div>
    </PageContainer>
  );
}
