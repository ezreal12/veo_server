// app/(dashboard)/payments/page.tsx
'use client';

import { useState, useEffect } from 'react';
import { PageContainer } from '@/components/common/PageContainer';
import { PaymentTable } from '@/components/payments/PaymentTable';
import { RefundProcessForm } from '@/components/payments/RefundProcessForm';
import { getPayments } from '@/lib/api/payments';
import type { PaymentListResponse, Payment } from '@/lib/types/payment';
import { handleApiError } from '@/lib/utils/errorHandler';

export default function PaymentsPage() {
  const [payments, setPayments] = useState<PaymentListResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);
  const [selectedPayment, setSelectedPayment] = useState<Payment | null>(null);
  const [showRefundModal, setShowRefundModal] = useState(false);
  const pageSize = 10;

  const fetchPayments = async (page: number) => {
    setIsLoading(true);
    try {
      const response = await getPayments(page);
      setPayments(response);
    } catch (error) {
      handleApiError(error);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchPayments(currentPage);
  }, [currentPage]);

  const handleRefundClick = (payment: Payment) => {
    setSelectedPayment(payment);
    setShowRefundModal(true);
  };

  const handleRefundClose = () => {
    setSelectedPayment(null);
    setShowRefundModal(false);
  };

  const handleRefundSuccess = () => {
    fetchPayments(currentPage);
  };

  const totalPages = payments ? Math.ceil(payments.total / pageSize) : 0;

  return (
    <PageContainer
      title="결제 관리"
      description="사용자의 결제 내역을 조회하고 환불을 처리할 수 있습니다."
    >
      <div className="space-y-6">
        {/* 결제 내역 테이블 */}
        <PaymentTable
          payments={payments?.data || []}
          isLoading={isLoading}
          onRefundClick={handleRefundClick}
        />

        {/* 페이지네이션 */}
        {payments && totalPages > 1 && (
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

      {/* 환불 처리 모달 */}
      <RefundProcessForm
        payment={selectedPayment}
        isOpen={showRefundModal}
        onClose={handleRefundClose}
        onSuccess={handleRefundSuccess}
      />
    </PageContainer>
  );
}
