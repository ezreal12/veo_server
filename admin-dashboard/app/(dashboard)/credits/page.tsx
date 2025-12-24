// app/(dashboard)/credits/page.tsx
'use client';

import { useState, useEffect } from 'react';
import { PageContainer } from '@/components/common/PageContainer';
import { CreditTransactionTable } from '@/components/credits/CreditTransactionTable';
import { CreditAdjustmentForm } from '@/components/credits/CreditAdjustmentForm';
import { getCredits } from '@/lib/api/credits';
import type { CreditListResponse } from '@/lib/types/credit';
import { handleApiError } from '@/lib/utils/errorHandler';

export default function CreditsPage() {
  const [credits, setCredits] = useState<CreditListResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);
  const pageSize = 20;

  const fetchCredits = async (page: number) => {
    setIsLoading(true);
    try {
      const response = await getCredits(page);
      setCredits(response);
    } catch (error) {
      handleApiError(error);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchCredits(currentPage);
  }, [currentPage]);

  const totalPages = credits ? Math.ceil(credits.total / pageSize) : 0;

  return (
    <PageContainer
      title="크레딧 관리"
      description="사용자 크레딧을 조회하고 수동으로 조정할 수 있습니다."
    >
      <div className="space-y-6">
        {/* 크레딧 수동 조정 폼 */}
        <CreditAdjustmentForm onSuccess={() => fetchCredits(currentPage)} />

        {/* 거래 내역 테이블 */}
        <div>
          <h3 className="text-lg font-bold mb-4">거래 내역</h3>
          <CreditTransactionTable
            transactions={credits?.data || []}
            isLoading={isLoading}
          />
        </div>

        {/* 페이지네이션 */}
        {credits && totalPages > 1 && (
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
