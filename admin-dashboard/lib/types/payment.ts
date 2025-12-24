// lib/types/payment.ts
export interface Payment {
  id: string;
  userId: string;
  userName: string;
  amount: number;
  credits: number;
  status: 'completed' | 'pending' | 'failed' | 'refund_requested' | 'refunded';
  stripePaymentId: string;
  stripeCustomerId: string;
  paymentMethod: {
    type: string;
    last4: string;
  };
  refundRequest?: {
    requestedAt: string;
    reason: string;
    status: 'pending' | 'approved' | 'rejected';
  };
  createdAt: string;
}

export interface PaymentListResponse {
  data: Payment[];
  total: number;
  page: number;
  limit: number;
}
