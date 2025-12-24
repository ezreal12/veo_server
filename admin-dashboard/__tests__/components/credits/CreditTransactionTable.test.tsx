// __tests__/components/credits/CreditTransactionTable.test.tsx
import { render, screen } from '@testing-library/react';
import { CreditTransactionTable } from '@/components/credits/CreditTransactionTable';
import type { CreditTransaction } from '@/lib/types/credit';

const mockTransactions: CreditTransaction[] = [
  {
    id: 'tx_001',
    userId: 'user_001',
    userName: '홍길동',
    amount: 1000,
    reason: 'purchase',
    balanceBefore: 0,
    balanceAfter: 1000,
    adminId: 'admin_001',
    adminName: '관리자',
    createdAt: '2025-01-20T10:30:00Z',
  },
];

describe('CreditTransactionTable', () => {
  it('should render credit transactions', () => {
    render(
      <CreditTransactionTable transactions={mockTransactions} isLoading={false} />
    );

    expect(screen.getByText('홍길동')).toBeInTheDocument();
    expect(screen.getByText('구매')).toBeInTheDocument();
    expect(screen.getByText('+1,000')).toBeInTheDocument();
  });

  it('should show loading state', () => {
    render(
      <CreditTransactionTable transactions={[]} isLoading={true} />
    );

    expect(screen.getByText('로딩 중...')).toBeInTheDocument();
  });

  it('should show empty state', () => {
    render(
      <CreditTransactionTable transactions={[]} isLoading={false} />
    );

    expect(screen.getByText('거래 내역이 없습니다')).toBeInTheDocument();
  });
});
