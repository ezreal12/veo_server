// __tests__/components/payments/PaymentTable.test.tsx
import { render, screen } from '@testing-library/react';
import { PaymentTable } from '@/components/payments/PaymentTable';
import type { Payment } from '@/lib/types/payment';

const mockPayments: Payment[] = [
  {
    id: 'pay_001',
    userId: 'user_001',
    userName: '홍길동',
    amount: 9.99,
    credits: 1000,
    paymentMethod: {
      type: 'card',
      last4: '4242',
    },
    stripePaymentId: 'stripe_123',
    stripeCustomerId: 'cus_123',
    status: 'completed',
    createdAt: '2025-01-20T10:30:00Z',
  },
  {
    id: 'pay_002',
    userId: 'user_002',
    userName: '김철수',
    amount: 19.99,
    credits: 2000,
    paymentMethod: {
      type: 'card',
      last4: '1234',
    },
    stripePaymentId: 'stripe_456',
    stripeCustomerId: 'cus_456',
    status: 'pending',
    createdAt: '2025-01-21T15:45:00Z',
  },
];

describe('PaymentTable', () => {
  it('should render payment table with data', () => {
    render(
      <PaymentTable payments={mockPayments} isLoading={false} />
    );

    expect(screen.getByText('홍길동')).toBeInTheDocument();
    expect(screen.getByText('$9.99')).toBeInTheDocument();
    expect(screen.getByText('1,000')).toBeInTheDocument();
    expect(screen.getByText('card (4242)')).toBeInTheDocument();
  });

  it('should show loading state', () => {
    render(
      <PaymentTable payments={[]} isLoading={true} />
    );

    expect(screen.getByText('로딩 중...')).toBeInTheDocument();
  });

  it('should show empty state', () => {
    render(
      <PaymentTable payments={[]} isLoading={false} />
    );

    expect(screen.getByText('결제 내역이 없습니다')).toBeInTheDocument();
  });

  it('should show refund button for completed payments', () => {
    const handleRefund = jest.fn();
    render(
      <PaymentTable
        payments={mockPayments}
        isLoading={false}
        onRefundClick={handleRefund}
      />
    );

    expect(screen.getByText('환불')).toBeInTheDocument();
  });

  it('should not show refund button for pending payments', () => {
    const pendingPayment = mockPayments.filter(p => p.status === 'pending');
    const handleRefund = jest.fn();

    render(
      <PaymentTable
        payments={pendingPayment}
        isLoading={false}
        onRefundClick={handleRefund}
      />
    );

    expect(screen.queryByText('환불')).not.toBeInTheDocument();
  });
});
