import api from './client';
import type { AuditLogListResponse } from '@/lib/types/audit';

export async function getLogs(page: number = 1): Promise<AuditLogListResponse> {
  const response = await api.get('/admin/actions', {
    params: { page, limit: 10 },
  });
  return response.data;
}
