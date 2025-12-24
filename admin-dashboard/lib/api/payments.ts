import api from './client';
import type { Payment, PaymentListResponse } from '@/lib/types/payment';

export async function getPayments(page: number = 1): Promise<PaymentListResponse> {
  const response = await api.get('/admin/payments', {
    params: { page, limit: 10 },
  });
  return response.data;
}

export async function getPayment(id: string): Promise<Payment> {
  const response = await api.get(`/admin/payments/${id}`);
  return response.data;
}

export async function processRefund(id: string, approved: boolean, notes?: string): Promise<Payment> {
  const response = await api.post(`/admin/payments/${id}/refund`, {
    approved,
    notes,
  });
  return response.data;
}
