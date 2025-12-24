// components/credits/CreditTransactionTable.tsx
'use client';

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import type { CreditTransaction } from '@/lib/types/credit';
import { format } from 'date-fns';
import { ko } from 'date-fns/locale';

interface CreditTransactionTableProps {
  transactions: CreditTransaction[];
  isLoading?: boolean;
}

export function CreditTransactionTable({ transactions, isLoading }: CreditTransactionTableProps) {
  const reasonLabel = {
    purchase: '구매',
    usage: '사용',
    reward: '보상',
    penalty: '페널티',
    refund: '환불',
  };

  const reasonColor = {
    purchase: 'text-blue-600',
    usage: 'text-red-600',
    reward: 'text-green-600',
    penalty: 'text-orange-600',
    refund: 'text-purple-600',
  };

  if (isLoading) {
    return <div className="text-center py-8">로딩 중...</div>;
  }

  if (transactions.length === 0) {
    return <div className="text-center py-8 text-gray-600">거래 내역이 없습니다</div>;
  }

  return (
    <div className="border rounded-lg overflow-hidden">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>사용자</TableHead>
            <TableHead>유형</TableHead>
            <TableHead className="text-right">크레딧</TableHead>
            <TableHead className="text-right">수정 전</TableHead>
            <TableHead className="text-right">수정 후</TableHead>
            <TableHead>관리자</TableHead>
            <TableHead>시간</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {transactions.map((tx) => (
            <TableRow key={tx.id}>
              <TableCell>
                <div>
                  <p className="font-medium">{tx.userName}</p>
                  <p className="text-sm text-gray-600">{tx.userId}</p>
                </div>
              </TableCell>
              <TableCell>
                <span className={reasonColor[tx.reason]}>
                  {reasonLabel[tx.reason]}
                </span>
              </TableCell>
              <TableCell className="text-right">
                <span className={tx.amount >= 0 ? 'text-green-600' : 'text-red-600'}>
                  {tx.amount >= 0 ? '+' : ''}{tx.amount.toLocaleString()}
                </span>
              </TableCell>
              <TableCell className="text-right">{tx.balanceBefore.toLocaleString()}</TableCell>
              <TableCell className="text-right font-medium">{tx.balanceAfter.toLocaleString()}</TableCell>
              <TableCell>{tx.adminName}</TableCell>
              <TableCell className="text-sm text-gray-600">
                {format(new Date(tx.createdAt), 'yyyy-MM-dd HH:mm', { locale: ko })}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
