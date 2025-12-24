// lib/types/credit.ts
export interface CreditTransaction {
  id: string;
  userId: string;
  userName: string;
  amount: number;
  reason: 'purchase' | 'usage' | 'reward' | 'penalty' | 'refund';
  notes?: string;
  balanceBefore: number;
  balanceAfter: number;
  adminId: string;
  adminName: string;
  createdAt: string;
}

export interface CreditListResponse {
  data: CreditTransaction[];
  total: number;
  page: number;
  limit: number;
}

export interface CreditAdjustmentData {
  userId: string;
  amount: number;
  reason: 'purchase' | 'usage' | 'reward' | 'penalty' | 'refund';
  notes?: string;
}
