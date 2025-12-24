// components/payments/PaymentTable.tsx
'use client';

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import type { Payment } from '@/lib/types/payment';
import { format } from 'date-fns';
import { ko } from 'date-fns/locale';
import { Button } from '@/components/ui/button';

interface PaymentTableProps {
  payments: Payment[];
  isLoading?: boolean;
  onRefundClick?: (payment: Payment) => void;
}

export function PaymentTable({ payments, isLoading, onRefundClick }: PaymentTableProps) {
  const statusLabel = {
    pending: '대기',
    completed: '완료',
    failed: '실패',
    refund_requested: '환불 요청',
    refunded: '환불',
  };

  const statusColor = {
    pending: 'bg-yellow-100 text-yellow-800',
    completed: 'bg-green-100 text-green-800',
    failed: 'bg-red-100 text-red-800',
    refund_requested: 'bg-orange-100 text-orange-800',
    refunded: 'bg-purple-100 text-purple-800',
  };

  if (isLoading) {
    return <div className="text-center py-8">로딩 중...</div>;
  }

  if (payments.length === 0) {
    return <div className="text-center py-8 text-gray-600">결제 내역이 없습니다</div>;
  }

  return (
    <div className="border rounded-lg overflow-hidden">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>ID</TableHead>
            <TableHead>사용자</TableHead>
            <TableHead className="text-right">금액</TableHead>
            <TableHead>크레딧</TableHead>
            <TableHead>결제 수단</TableHead>
            <TableHead>상태</TableHead>
            <TableHead>날짜</TableHead>
            <TableHead>작업</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {payments.map((payment) => (
            <TableRow key={payment.id}>
              <TableCell className="text-sm font-mono">{payment.id.slice(0, 8)}...</TableCell>
              <TableCell>
                <div>
                  <p className="font-medium">{payment.userName}</p>
                  <p className="text-sm text-gray-600">{payment.userId}</p>
                </div>
              </TableCell>
              <TableCell className="text-right">
                ${payment.amount.toFixed(2)}
              </TableCell>
              <TableCell>{payment.credits.toLocaleString()}</TableCell>
              <TableCell>
                {payment.paymentMethod.type} ({payment.paymentMethod.last4})
              </TableCell>
              <TableCell>
                <span className={`inline-block rounded px-2 py-1 text-sm ${statusColor[payment.status]}`}>
                  {statusLabel[payment.status]}
                </span>
              </TableCell>
              <TableCell className="text-sm text-gray-600">
                {format(new Date(payment.createdAt), 'yyyy-MM-dd HH:mm', { locale: ko })}
              </TableCell>
              <TableCell>
                {payment.status === 'completed' && onRefundClick && (
                  <Button
                    onClick={() => onRefundClick(payment)}
                    className="text-sm px-2 py-1 border border-gray-300 bg-white text-gray-700 hover:bg-gray-50"
                  >
                    환불
                  </Button>
                )}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
