import api from './client';
import type { CreditTransaction, CreditListResponse, CreditAdjustmentData } from '@/lib/types/credit';

export async function getCredits(page: number = 1): Promise<CreditListResponse> {
  const response = await api.get('/admin/credits', {
    params: { page, limit: 10 },
  });
  return response.data;
}

export async function adjustCredit(data: CreditAdjustmentData): Promise<CreditTransaction> {
  const response = await api.post('/admin/credits', data);
  return response.data;
}
